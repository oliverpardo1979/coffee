"""Perfect-foresight COFFEE with Colombia's quarterly primary-balance rule."""
from dataclasses import dataclass, fields

import numpy as np
from numpy.typing import ArrayLike

from coffee_long_debt import BatchCore
from long_debt_path import PathFailure
from news_path import solve
from regla_fiscal_48 import (VELOCIDAD_RETORNO_IVA_COLOMBIA, PresupuestoPrimarioTrimestral,
                            aplicar_ajuste_colombia, aplicar_meta_exacta, deficit_objetivo_colombia)


TOLERANCIA_ESTACIONARIA = 1e-6


def comprobar_extension(diferencia, tolerancia_ventana, controles, tolerancia_cola=TOLERANCIA_ESTACIONARIA):
    """Checks for an extension that repeats its final detrended allocation and fiscal program."""
    if not np.isfinite(tolerancia_cola) or tolerancia_cola <= 0:
        raise ValueError("La tolerancia para la continuación estacionaria debe ser positiva y finita")
    estable = diferencia <= tolerancia_ventana
    cola = controles["residuo_estacionario_terminal"] <= tolerancia_cola
    return dict(estable_en_ventana=bool(estable), cola_estacionaria=bool(cola),
                ventana_verificada=bool(estable and cola and controles["formacion_localmente_concava"]))


@dataclass(frozen=True)
class ProgramaFiscal:
    """Scalars apply to every quarter. Arrays have one value per quarter."""
    inversion_programada: ArrayLike       # planned public investment / current nominal GDP
    deficit_tendencial: ArrayLike         # primary deficit / nominal GDP, positive for a deficit
    pib_referencia: ArrayLike             # reference nominal GDP / (reference CPI * trend productivity)
    deuda_pib_referencia_previa: ArrayLike  # gross public debt / quarterly GDP at t-1
    factor_petroleo_previo: ArrayLike     # foreign real oil price / reference real COP oil price at t-1
    inflacion_referencia_bruta: ArrayLike  # reference CPI(t) / reference CPI(t-1)
    dotacion_petrolera_relativa: ArrayLike = 1.  # external oil income at t / its trend
    dotacion_petrolera_relativa_previa: ArrayLike = 1.  # same measure at t-1, including the opening quarter

    def por_trimestre(self, horizonte):
        valores = {}
        for campo in fields(self):
            dato = np.asarray(getattr(self, campo.name), dtype=float)
            if dato.ndim == 0:
                dato = np.full(horizonte, dato)
            if dato.shape != (horizonte,) or not np.all(np.isfinite(dato)):
                raise ValueError(f"{campo.name}: se requiere un valor finito por trimestre")
            if campo.name == "inversion_programada":
                if np.any(dato < 0):
                    raise ValueError("La inversión programada debe ser no negativa")
            elif campo.name != "deficit_tendencial" and np.any(dato <= 0):
                raise ValueError(f"{campo.name}: la referencia debe ser positiva")
            valores[campo.name] = dato
        if not np.allclose(valores["dotacion_petrolera_relativa"][:-1],
                           valores["dotacion_petrolera_relativa_previa"][1:], atol=1e-12, rtol=0.):
            raise ValueError("La dotación petrolera rezagada debe coincidir con la dotación del trimestre anterior")
        return ProgramaFiscal(**valores)

    def hasta(self, fin):
        """Take a prefix of a program already expanded by por_trimestre."""
        return ProgramaFiscal(**{f.name: getattr(self, f.name)[:fin] for f in fields(self)})


class PrimaryBalanceModel(BatchCore):
    # Zero public investment and either sign of the primary deficit are attainable.
    level_coordinates = ("bf", "u", "ig", "tau_vat", "deficit_primario")
    estados_heredados = (
        "k", "kg", "I", "md", "v", "w", "pd", "pf", "pid", "pif", "piw",
        "b", "bgf", "bf", "R", "Rf", "Z", "y", "y1", "y2", "y3", "oil1",
        "oil2", "oil3", "u", "tau_vat", "deficit_primario", "ipc_relativo",
    )

    def __init__(self, *, rho_PIB, rho_B, rho_oil, solution=None,
                 velocidad_retorno_iva=VELOCIDAD_RETORNO_IVA_COLOMBIA, rebaja_iva_con_deuda_baja=False,
                 igualdad_balance=True, permitir_rebaja_iva=False):
        super().__init__(solution=solution)
        self.coeficientes = dict(rho_PIB=rho_PIB, rho_B=rho_B, rho_oil=rho_oil)
        if not np.all(np.isfinite(list(self.coeficientes.values()))):
            raise ValueError("Se requieren los tres coeficientes de brecha de la regla fiscal")
        if not np.isfinite(velocidad_retorno_iva) or not 0 <= velocidad_retorno_iva <= 1:
            raise ValueError("La velocidad de retorno del IVA debe estar entre cero y uno.")
        self.velocidad_retorno_iva = velocidad_retorno_iva
        if not isinstance(rebaja_iva_con_deuda_baja, (bool, np.bool_)):
            raise ValueError("La opción de rebaja con deuda baja debe ser booleana")
        self.rebaja_iva_con_deuda_baja = rebaja_iva_con_deuda_baja
        if not isinstance(igualdad_balance, (bool, np.bool_)):
            raise ValueError("La opción de igualdad fiscal debe ser booleana")
        self.igualdad_balance = igualdad_balance
        if not isinstance(permitir_rebaja_iva, (bool, np.bool_)):
            raise ValueError("La opción de rebaja de IVA bajo igualdad fiscal debe ser booleana")
        self.permitir_rebaja_iva = permitir_rebaja_iva
        nuevos = dict(tau_vat=self.s["tau_vat"], deficit_primario=self.s["dp"]/self.s["GDP"],
                      ipc_relativo=1.)
        self.ss.update(nuevos)
        self.names = [*self.names, *nuevos]
        self.n = len(self.names)
        self.index = {name: j for j, name in enumerate(self.names)}
        self.base = np.r_[self.base, list(nuevos.values())]
        self.scales = np.r_[self.scales, np.ones(len(nuevos))]

    def estado_inicial(self, valores):
        faltan = set(self.estados_heredados) - valores.keys()
        sobran = valores.keys() - set(self.names)
        if faltan or sobran:
            raise ValueError(f"Estados iniciales faltantes {sorted(faltan)}, desconocidos {sorted(sobran)}")
        heredados = {key: valores[key] for key in self.estados_heredados}
        if not all(isinstance(v, (float, int, np.number)) and np.isreal(v) and np.isfinite(v)
                   for v in heredados.values()):
            raise ValueError("Los estados heredados deben ser escalares finitos")
        no_negativos = {"tau_vat", "b", "bgf", "oil1", "oil2", "oil3"}
        firmados = {"bf", "u", "deficit_primario"}
        for key, val in heredados.items():
            if key not in firmados and (val < 0 if key in no_negativos else val <= 0):
                raise ValueError(f"Estado inicial fuera de dominio: {key}")
        # Only entries actually read as lags are required; the others merely fill the array.
        return self.pack(self.ss | heredados)

    @staticmethod
    def deuda_sobre_pib(lag):
        return (lag["b"] + lag["Z"]*lag["bgf"]) / lag["y"]

    def piso_rebaja_iva(self, lag, programa):
        deuda_baja = self.deuda_sobre_pib(lag).real < programa.deuda_pib_referencia_previa
        return np.where(self.rebaja_iva_con_deuda_baja & deuda_baja, 0., self.s["tau_vat"])

    def meta(self, lag, d, programa):
        deuda = self.deuda_sobre_pib(lag)
        return deficit_objetivo_colombia(
            deficit_tendencial=programa.deficit_tendencial,
            deficit_previo=lag["deficit_primario"],
            pib_relativo=d["ipc_relativo"]*d["y"]/programa.pib_referencia,
            deuda_pib_previa_relativa=deuda/programa.deuda_pib_referencia_previa,
            precio_petroleo_cop_previo_relativo=lag["ipc_relativo"]*lag["Z"]*programa.factor_petroleo_previo,
            **self.coeficientes,
        )

    def fiscal_conditions(self, add, lag, d, v, program):
        """The instrument equations use this Newton iterate's prices, quantities and GDP."""
        if program is None:
            raise ValueError("Especifique el programa y las referencias trimestrales de la regla primaria")
        objetivo = self.meta(lag, d, program)
        inversion = v["pdF"]*d["ig"]/d["y"]
        base_iva = v["vat_base"]/d["y"]
        deficit = v["dp"]/d["y"]
        programada = program.inversion_programada
        heredada = lag["tau_vat"]
        if self.igualdad_balance:
            if self.permitir_rebaja_iva:
                # Historical experiment with a VAT cut once all planned investment is financed.
                inversion_sin_iva = objetivo - (deficit - inversion + d["tau_vat"]*base_iva)
                con_heredada = inversion_sin_iva + heredada*base_iva
                positiva = np.where(con_heredada.real > 0., con_heredada, 0.)
                ordinaria = np.where(positiva.real < programada, positiva, programada)
                sobrante = inversion_sin_iva - programada
                inversion_regla = ordinaria + np.where(sobrante.real > 0., sobrante, 0.)
                residual_instrumentos = inversion - inversion_regla
            else:
                # min(Ig/Y, delta_VAT * base/Y) = 0. Positive investment preserves inherited VAT.
                cambio_recaudo = (d["tau_vat"] - heredada) * base_iva
                residual_instrumentos = np.where(inversion.real < cambio_recaudo.real, inversion, cambio_recaudo)
            add("primary_rule_investment", residual_instrumentos, .03, "48_CO")
            add("primary_balance_equality", deficit-objetivo, .03, "48_CO")
        else:
            self.condiciones_techo_historico(add, lag, d, program, objetivo, inversion, base_iva, deficit)
        add("realized_primary_deficit", d["deficit_primario"]-deficit, .03, "46")
        add("relative_CPI_level", d["ipc_relativo"]-lag["ipc_relativo"]*d["Pi"]/program.inflacion_referencia_bruta)

    def condiciones_techo_historico(self, add, lag, d, program, objetivo, inversion, base_iva, deficit):
        programada = program.inversion_programada
        heredada = lag["tau_vat"]
        # Restore planned investment and value VAT at the inherited rate on the candidate base.
        brecha = deficit + programada - inversion + (d["tau_vat"]-heredada)*base_iva - objetivo
        # Active-set derivatives use real parts to preserve the complex-step Jacobian.
        recorte = np.where(brecha.real > 0, brecha, 0.)
        agota = recorte.real > programada
        inversion_regla = np.where(agota, 0., programada - recorte)
        base_positiva = base_iva.real > 0
        divisor = np.where(base_positiva, base_iva, 1.)
        incremento = np.where(agota & base_positiva, (brecha-programada)/divisor, 0.)
        margen = np.where((brecha.real < 0) & base_positiva, -brecha/divisor, 0.)
        distancia = heredada - self.piso_rebaja_iva(lag, program)
        gradual = self.velocidad_retorno_iva*np.where(distancia.real > 0, distancia, 0.)
        rebaja = np.where(gradual.real <= margen.real, gradual, margen)
        add("primary_rule_investment", inversion-inversion_regla, .03, "48_CO")
        add("primary_rule_vat", d["tau_vat"]-heredada-incremento+rebaja, .05, "48_CO")

    def resolver_por_enlace(self, estado_inicial, programa, horizonte, *, tolerancia=1e-10):
        """Extend a short solution with fixed initial states; weights of one recover the exact dated equations."""
        if not isinstance(horizonte,int) or horizonte < 1:
            raise ValueError("Se requiere un horizonte entero positivo")
        programa = programa.por_trimestre(horizonte)
        inicial, terminal = self.estado_inicial(estado_inicial), np.eye(self.n)
        senda, pasos = solve(self,terminal,np.zeros((1,self.n)),inicial,program=programa.hasta(1),tol=tolerancia)
        enlaces = []
        while len(senda) < horizonte:
            anterior = len(senda)
            h = min(2*anterior,horizonte)
            tramo = programa.hasta(h)
            tentativa = np.vstack((senda,np.repeat(senda[-1:],h-anterior,axis=0)))
            try:
                senda_directa,pasos = solve(self,terminal,tentativa,inicial,program=tramo,tol=tolerancia)
            except PathFailure:
                pass
            else:
                senda = senda_directa
                enlaces.append(dict(horizonte=h,pesos=[1.]))
                continue
            completado, proximo, paso = None, 0., .2
            etapas = []
            while True:
                try:
                    nueva, pasos = solve(self,terminal,tentativa,inicial,program=tramo,
                                         link=(anterior-1,proximo),tol=tolerancia)
                except PathFailure as exc:
                    paso /= 2
                    if completado is None or paso<1/1024:
                        exc.horizonte_resuelto = anterior
                        exc.horizonte_intentado = h
                        exc.peso_enlace_alcanzado = completado
                        raise
                else:
                    tentativa, completado = nueva, proximo
                    etapas.append(completado)
                    if completado == 1.:
                        break
                    paso = min(.3,1.45*paso)
                proximo = min(1.,completado+paso)
            senda = tentativa
            enlaces.append(dict(horizonte=h,pesos=etapas))
        return senda, pasos, enlaces

    def resolver(self, estado_inicial, programa, horizonte, *, aproximacion=None, tolerancia=1e-10):
        if not isinstance(horizonte, int) or horizonte < 2:
            raise ValueError("El horizonte debe ser de al menos dos trimestres")
        programa = programa.por_trimestre(horizonte)
        inicial = self.estado_inicial(estado_inicial)
        guess = np.zeros((horizonte, self.n)) if aproximacion is None else np.asarray(aproximacion)
        if guess.shape != (horizonte, self.n) or not np.isfinite(guess).all():
            raise ValueError("La aproximación debe contener un vector finito por trimestre")
        # Flat continuation in detrended variables lets the final VAT and price level be endogenous.
        terminal = np.eye(self.n)
        etapas, enlaces = [], []
        try:
            senda, pasos = solve(self, terminal, guess, inicial, program=programa, tol=tolerancia)
        except PathFailure as directo:
            # Move the numerical problem away from a known stationary solution in smaller steps.
            ref = ProgramaFiscal(
                np.maximum(programa.inversion_programada, self.s["ig"]*self.steady_derived["pdF"]/self.s["GDP"]),
                self.ss["deficit_primario"], self.s["GDP"],
                (self.s["b"]+self.ss["Z"]*self.s["bgf"])/self.s["GDP"], 1/self.ss["Z"], self.s["Pi"])
            avance, paso, senda = 0., .25, np.zeros_like(guess)
            while avance < 1.:
                siguiente = min(1., avance+paso)
                intermedio = ProgramaFiscal(**{
                    f.name: (1-siguiente)*getattr(ref, f.name) + siguiente*getattr(programa, f.name)
                    for f in fields(programa)})
                try:
                    senda, pasos = solve(self, terminal, senda, siguiente*inicial, program=intermedio, tol=tolerancia)
                except PathFailure as exc:
                    paso /= 2
                    if paso < 1/128:
                        try:
                            senda, pasos, enlaces = self.resolver_por_enlace(
                                estado_inicial,programa,horizonte,tolerancia=tolerancia)
                        except PathFailure as enlace:
                            cierre_enlace = dict(horizonte_resuelto=getattr(enlace,"horizonte_resuelto",0),
                                                 horizonte_intentado=getattr(enlace,"horizonte_intentado",1),
                                                 peso_alcanzado=getattr(enlace,"peso_enlace_alcanzado",None))
                        else:
                            break
                        mensaje = f"Sin convergencia al completar la continuación. Fracción alcanzada {avance:.4f}."
                        fallo = PathFailure(mensaje, exc.x, exc.logs, exc.residual)
                        fallo.enlace_entre_trimestres = cierre_enlace
                        fallo.fraccion_completada = avance
                        fallo.fraccion_intentada = siguiente
                        fallo.error_directo_cierre_completo = directo.logs[-1]["max_scaled_residual"]
                        raise fallo from exc
                    continue
                avance = siguiente
                etapas.append(avance)
                paso *= 1.5
        series, controles = self.verificar(estado_inicial, programa, senda)
        controles["iteraciones_newton"] = len(pasos)-1
        controles["etapas_continuacion"] = etapas
        controles["enlaces_entre_trimestres"] = enlaces
        return senda, series, controles

    def verificar(self, estado_inicial, programa, senda, *, tolerancia=1e-8, adelanto_terminal=None):
        """Audit both sides of the VAT account and the actual instruments in every quarter."""
        horizonte = len(senda)
        programa = programa.por_trimestre(horizonte)
        lags = np.vstack([self.estado_inicial(estado_inicial), senda[:-1]])
        ultimo_adelanto = senda[-1] if adelanto_terminal is None else np.asarray(adelanto_terminal)
        if ultimo_adelanto.shape != (self.n,) or not np.all(np.isfinite(ultimo_adelanto)):
            raise ValueError("El adelanto terminal debe tener una coordenada finita por variable")
        leads = np.vstack([senda[1:], ultimo_adelanto])
        residuo, nombres, _, v = self.residual(lags, senda, leads, details=True, program=programa)
        lag, d = self.unpack(lags), self.unpack(senda)
        s, p = self.s, self.p
        objetivo = self.meta(lag, d, programa)
        iva, pib = d["tau_vat"], d["y"]
        inversion = v["pdF"]*d["ig"]/pib

        # Rebuild household purchases, independently of the supply-side VAT base in (43).
        f = p["f"]
        ingreso_liquido = (1-s["tau_N_l"])*d["v"]*v["Nl"] + (s["tl"]+s["rem"])/f
        consumo = (1-f)*d["co"] + f*ingreso_liquido/(1+s["tau_c"])
        cd = p["omega_c"]*((1+iva)*d["pd"])**(-p["theta_c"])*consumo
        cf = (1-p["omega_c"])*((1+iva)*d["pf"])**(-p["theta_c"])*consumo
        base_hogares = d["pd"]*cd + d["pf"]*cf
        ajustes_d = (v["cn"]+v["cm"]+v["acd"]+v["cw"])/v["pdF"]
        usos_d = cd + v["Id"] + s["cg"] + d["ig"] + v["x"] + ajustes_d
        usos_f = cf + v["If"] + v["acf"]/v["pfF"]
        base_usos = d["pd"]*usos_d + d["pf"]*usos_f

        # Independently recover VAT booked by the government from total receipts.
        renta_laboral = d["v"]*((1-f)*s["tau_N_o"]*v["No"] + f*s["tau_N_l"]*v["Nl"])
        renta_firmas = s["tau_k"]*(v["ddb"] + (d["rk"]-p["delta"]*d["q"])*lag["k"]/s["G"])
        otros = (s["tau_c"]*consumo + renta_laboral + renta_firmas + s["tau_a"]*v["mcf"]*v["yf"]
                 + s["tau_D"]*v["D"] + v["recoil"] + s["to"])
        iva_en_presupuesto = (v["rec"]-otros)/pib

        sin_iva = (v["pdF"]*s["cg"] + s["tl"]-otros)/pib + programa.inversion_programada
        pisos_rebaja = self.piso_rebaja_iva(lag, programa)
        regla_inversion, regla_iva = [], []
        for t in range(horizonte):
            presupuesto = PresupuestoPrimarioTrimestral.para_colombia(
                meta_deficit=objetivo[t], deficit_programado_sin_recaudo_iva=sin_iva[t],
                inversion_programada=programa.inversion_programada[t], base_iva=base_usos[t]/pib[t])
            heredada = max(0., lag["tau_vat"][t])
            if self.igualdad_balance:
                instr = aplicar_meta_exacta(presupuesto, heredada, permitir_rebaja_iva=self.permitir_rebaja_iva)
            else:
                instr = aplicar_ajuste_colombia(presupuesto, anio=2027+t//4, trimestre=1+t%4,
                                                tarifa_iva_heredada=heredada, tarifa_iva_referencia=pisos_rebaja[t],
                                                velocidad_retorno_iva=self.velocidad_retorno_iva)
            regla_inversion.append(instr["inversion_ejecutada_sobre_pib"])
            regla_iva.append(instr["tarifa_iva_vigente"])

        cuentas = self.accounting(lags, senda, oil_factor=programa.dotacion_petrolera_relativa)
        errores = {
            "consumo_agregado": consumo-v["c"],
            "base_iva_ventas_y_usos_sobre_pib": (v["vat_base"]-base_usos)/pib,
            "iva_hogares_sobre_pib": iva*(base_hogares-consumo/(1+iva))/pib,
            "iva_presupuesto_y_compras_sobre_pib": iva_en_presupuesto-iva*base_usos/pib,
            "presupuesto_publico_sobre_pib": cuentas["government_budget"]/pib,
            "balanza_de_pagos_sobre_pib": cuentas["balance_of_payments"]/pib,
            "inversion_segun_regla_sobre_pib": inversion-regla_inversion,
            "tarifa_segun_regla": iva-regla_iva,
            "exceso_deficit_sobre_meta": np.maximum(0., v["dp"]/pib-objetivo),
        }
        if self.igualdad_balance:
            # Rebuild the fiscal outcome independently from the two GNC flows; check both signs.
            errores["balance_realizado_menos_meta"] = (v["rec"]-v["gp"])/pib + objetivo
            errores["complementariedad_sube_iva_inversion"] = np.minimum(inversion, np.maximum(iva-lag["tau_vat"], 0.))
        maximos = {nombre: float(np.max(np.abs(x))) for nombre, x in errores.items()}
        por_ecuacion = dict(zip(nombres, np.max(np.abs(residuo), axis=1).astype(float)))
        minimos = {key: float(np.min(x)) for key, x in {
            "consumo_con_acceso": d["co"], "consumo_sin_acceso": v["cl"],
            "compuesto_utilidad_con_acceso": v["H"], "compuesto_utilidad_sin_acceso": v["Hl"],
            "base_iva": base_usos, "pib": pib, "Q": d["q"],
            "inversion_privada": d["I"], "capital_publico": d["kg"], "producto_importado": v["yf"],
        }.items()}
        if not np.all(np.isfinite(list(maximos.values())+list(por_ecuacion.values())+list(minimos.values()))):
            raise ValueError("La verificación de la trayectoria produjo valores no finitos")
        if max(*maximos.values(), *por_ecuacion.values()) > tolerancia:
            raise ValueError(f"La trayectoria incumple una ecuación o una identidad: {maximos}")
        piso_tarifa = 0. if self.igualdad_balance else np.minimum(lag["tau_vat"], pisos_rebaja)
        if self.igualdad_balance and not self.permitir_rebaja_iva:
            piso_tarifa = lag["tau_vat"]
        if min(minimos.values()) <= 0 or min(inversion.min(), iva.min(), (iva-piso_tarifa).min()) < -tolerancia:
            raise ValueError("La trayectoria incumple el dominio de los agentes o el piso de los instrumentos")
        # On this branch the perspective of the investment technology is locally concave.
        curvatura = float(np.max(p["zeta_I"]*(2-3*v["hi"])))
        ultimo = ProgramaFiscal(**{f.name: getattr(programa, f.name)[-1] for f in fields(programa)})
        residuo_cola = self.residual(senda[-1], senda[-1], senda[-1], program=ultimo)
        controles = dict(residuos_por_ecuacion=por_ecuacion, identidades=maximos, minimos=minimos,
                         curvatura_maxima_formacion_capital=curvatura,
                         formacion_localmente_concava=curvatura <= 0,
                         cambio_terminal_coordenadas=float(np.max(np.abs(senda[-1]-senda[-2]))) if horizonte>1 else None,
                         residuo_estacionario_terminal=float(np.max(np.abs(residuo_cola))))
        series = dict(consumo=consumo, pib=pib, inversion_publica_sobre_pib=inversion,
                      inversion_programada_sobre_pib=programa.inversion_programada, tarifa_iva=iva,
                      base_iva_ventas_sobre_pib=v["vat_base"]/pib, base_iva_compras_sobre_pib=base_usos/pib,
                      iva_hogares_sobre_pib=iva*base_hogares/pib, recaudo_iva_sobre_pib=iva_en_presupuesto,
                      balance_primario_sobre_pib=-v["dp"]/pib, meta_balance_primario_sobre_pib=-objetivo,
                      balance_total_sobre_pib=-v["dt"]/pib)
        return series, controles

    def comparar_horizontes(self, estado, programa, horizonte, trimestres, tolerancia_horizonte,
                            tolerancia_cola=TOLERANCIA_ESTACIONARIA):
        """Use the same exogenous history in the reported window and extend the continuation."""
        if not 1 <= trimestres < horizonte or not np.isfinite(tolerancia_horizonte) or tolerancia_horizonte <= 0:
            raise ValueError("Revise la ventana de comparación y la tolerancia entre horizontes")
        completo = programa.por_trimestre(2*horizonte)
        corto, _, control_corto = self.resolver(estado, completo.hasta(horizonte), horizonte)
        guess = np.vstack([corto, np.repeat(corto[-1:], horizonte, axis=0)])
        largo, series, control_largo = self.resolver(estado, completo, 2*horizonte, aproximacion=guess)
        diferencia = float(np.max(np.abs(largo[:trimestres]-corto[:trimestres])))
        return {key: valor[:trimestres] for key, valor in series.items()}, dict(
            horizontes=[horizonte, 2*horizonte], trimestres_comparados=trimestres,
            diferencia_maxima_coordenadas=diferencia, tolerancia_horizonte=tolerancia_horizonte,
            tolerancia_residuo_estacionario_terminal=tolerancia_cola,
            **comprobar_extension(diferencia, tolerancia_horizonte, control_largo, tolerancia_cola),
            horizonte_corto=control_corto, horizonte_largo=control_largo)
