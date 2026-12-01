"""Run the dated Colombian state and report only paths that pass the numerical checks."""
import argparse
from dataclasses import fields

import numpy as np

from programa_fiscal_2027 import CARPETA, ProgramaFiscal, guardar_json, preparar
from coffee_primary_balance import TOLERANCIA_ESTACIONARIA, comprobar_extension
from diagnosticar_cierre_fiscal import intento_central
from long_debt_path import PathFailure
from regla_fiscal_48 import VELOCIDAD_RETORNO_IVA_COLOMBIA


VENTANA = 12
TOL_VENTANA = 1e-5
TOL_COLA = TOLERANCIA_ESTACIONARIA


def evaluar_caso(modelo, estado, programa, horizontes):
    ensayos, comparaciones = [], []
    sol_anterior = series_anteriores = candidato = None
    for h in horizontes:
        pr = programa.hasta(h)
        guess = None
        if sol_anterior is not None:
            extra = np.repeat(sol_anterior[-1:], h-len(sol_anterior), axis=0)
            guess = np.vstack((sol_anterior, extra))
        try:
            x, series, control = modelo.resolver(estado, pr, h, aproximacion=guess)
        except PathFailure as fallo:
            ensayos.append(dict(horizonte=h, converge=False,
                                residuo_maximo_cierre_completo_en_intento_directo=fallo.error_directo_cierre_completo,
                                fraccion_continuacion_alcanzada=fallo.fraccion_completada,
                                fraccion_continuacion_intentada=fallo.fraccion_intentada,
                                residuo_maximo_ultimo_problema_intermedio=float(abs(fallo.residual).max())))
            if modelo.velocidad_retorno_iva > 0:
                ensayos[-1]["enlace_entre_trimestres"] = fallo.enlace_entre_trimestres
            sol_anterior = series_anteriores = candidato = None
            continue
        cola_repetida = modelo.accounting(x[-1], x[-1], oil_factor=pr.dotacion_petrolera_relativa[-1])
        ensayos.append(dict(horizonte=h, converge=True,
                            residuo_maximo=max(control["residuos_por_ecuacion"].values()),
                            error_maximo_identidades=max(control["identidades"].values()),
                            curvatura_maxima_capital=control["curvatura_maxima_formacion_capital"],
                            residuo_estacionario_terminal=control["residuo_estacionario_terminal"],
                            presupuesto_si_se_repite_el_ultimo_trimestre_pct_pib=float(
                                100*cola_repetida["government_budget"]/cola_repetida["Y"])))
        if modelo.velocidad_retorno_iva > 0:
            ensayos[-1].update(
                tarifa_iva_terminal=float(series["tarifa_iva"][-1]),
                error_maximo_iva_presupuesto_y_compras_sobre_pib=control["identidades"]["iva_presupuesto_y_compras_sobre_pib"],
                prueba_fiscal_2027=[dict(periodo=f"2027-T{t+1}",
                    **{k:float(series[k][t]) for k in ("tarifa_iva", "inversion_programada_sobre_pib",
                       "inversion_publica_sobre_pib", "base_iva_compras_sobre_pib", "recaudo_iva_sobre_pib",
                       "balance_primario_sobre_pib", "meta_balance_primario_sobre_pib")}) for t in range(min(4,h))])
        if sol_anterior is not None:
            distancias = np.abs(x[:VENTANA]-sol_anterior[:VENTANA])
            t_max, j_max = np.unravel_index(np.argmax(distancias), distancias.shape)
            dif = float(distancias[t_max, j_max])
            cambios_2027 = {k: float(100*np.max(np.abs(series[k][:4]/series_anteriores[k][:4]-1)))
                            for k in ("pib", "consumo")}
            extension = comprobar_extension(dif, TOL_VENTANA, control, TOL_COLA)
            comparaciones.append(dict(horizontes=[len(sol_anterior),h], diferencia_maxima=dif,
                                      variable_diferencia_maxima=modelo.names[j_max],
                                      periodo_diferencia_maxima=f"{2027+t_max//4}-T{1+t_max%4}",
                                      diferencia_relativa_maxima_en_2027_pct=cambios_2027,
                                      estable_en_ventana=extension["estable_en_ventana"],
                                      cola_estacionaria=extension["cola_estacionaria"]))
            if extension["ventana_verificada"]:
                candidato = [dict(periodo=f"{2027+t//4}-T{1+t%4}", **{k:float(v[t]) for k,v in series.items()})
                             for t in range(VENTANA)]
            else:
                candidato = None
        sol_anterior, series_anteriores = x, series
    salida = dict(salario_firmas_heredado=estado["w"], salario_hogares_heredado=estado["v"],
                  ensayos=ensayos, comparaciones=comparaciones, ventana_verificada=candidato is not None)
    if candidato is not None:
        salida["trayectoria_condicional"] = candidato
    return salida


def verificar_petroleo(modelo, estado, programa, detalle):
    # Check four nominal lags independently of a 2027 solution, along an arbitrary positive price path.
    inflacion = np.array([1.013, 1.006, .997, 1.011, 1.005])
    centrales = np.zeros((5,modelo.n))
    anteriores = []
    lag = modelo.estado_inicial(estado)
    for t, pi in enumerate(inflacion):
        anteriores.append(lag)
        previo = modelo.unpack(lag)
        actual = modelo.ss | dict(Pi=pi)
        bruto_previo = previo["Z"] * modelo.s["oil"] * programa.dotacion_petrolera_relativa_previa[t]
        for j, anterior in enumerate([bruto_previo, previo["oil1"], previo["oil2"], previo["oil3"]], start=1):
            actual[f"oil{j}"] = anterior / (pi * modelo.s["G"])
        centrales[t] = modelo.pack(actual)
        lag = centrales[t]
    residuo, nombres, _, v = modelo.residual(np.array(anteriores), centrales, centrales,
                                              details=True, program=programa.hasta(5))
    assert np.max(np.abs(residuo[[nombres.index(f"oil_nominal_lag{j}") for j in (1,2,3,4)]])) < 1e-12
    montos = [estado["oil3"], estado["oil2"], estado["oil1"], detalle["petroleo_2026t4"]["valor_bruto_modelo"]]
    esperados = montos / np.cumprod(inflacion[:4]*modelo.s["G"])
    np.testing.assert_allclose(v["recoil"][:4], esperados*modelo.p["omega_oil"]*modelo.p["psi_oil"], atol=1e-13,rtol=0.)
    np.testing.assert_allclose(v["oil"], modelo.ss["Z"]*modelo.s["oil"]*programa.dotacion_petrolera_relativa[:5])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sin-retorno", action="store_true", help="Reproduce la política histórica de IVA solo al alza")
    args = parser.parse_args()
    horizontes = (64,128,256)
    horizontes_sensibilidad = (128,256,512) if args.sin_retorno else (128,256,512,1024)
    velocidad = 0. if args.sin_retorno else VELOCIDAD_RETORNO_IVA_COLOMBIA
    modelo, estado, programa, detalle = preparar(horizontes_sensibilidad[-1], velocidad_retorno_iva=velocidad)
    verificar_petroleo(modelo, estado, programa, detalle)
    assert len(estado) == len(modelo.estados_heredados) == 28
    np.testing.assert_allclose(programa.inversion_programada[:4], detalle["inversion_2027_sobre_pib"])
    np.testing.assert_allclose(programa.deficit_tendencial[:4], .027)
    assert abs(estado["ipc_relativo"]*estado["y"]/programa.pib_referencia[0]-1-detalle["brecha_pib_volumen_inicial"]) < 1e-12
    # Re-anchor the level of the employer wage alone. A common rescaling of Q3 and Q4 preserves wage inflation.
    margen = modelo.p["theta_w"]/(modelo.p["theta_w"]-1)
    alternativo = estado | {"w": margen*estado["v"]}
    central = evaluar_caso(modelo, estado, programa, horizontes)
    sensibilidad = evaluar_caso(modelo, alternativo, programa, horizontes_sensibilidad)
    resultado = dict(trimestres_a_comparar=VENTANA, tolerancia_entre_horizontes=TOL_VENTANA,
                     tolerancia_residuo_estacionario_terminal=TOL_COLA, prueba_cuatro_pagos_petroleros=True,
                     central=central, sensibilidad_margen_salarial=sensibilidad)
    archivo = "diagnostico_programa_fiscal_2027.json" if args.sin_retorno else "diagnostico_retorno_iva_2027.json"
    if not args.sin_retorno:
        final = ProgramaFiscal(**{f.name:float(getattr(programa,f.name)[-1]) for f in fields(programa)})
        estacionario = modelo.ss | {"ipc_relativo":final.pib_referencia/modelo.ss["y"]}
        x = modelo.pack(estacionario)
        residuo = float(np.max(np.abs(modelo.residual(x, x, x, program=final))))
        assert residuo < 1e-10
        resultado.update(velocidad_trimestral_retorno_iva=velocidad, tarifa_iva_heredada=estado["tau_vat"],
                         tarifa_iva_referencia=modelo.s["tau_vat"], residuo_maximo_estacionario_referencia=residuo,
                         intento_directo_central_detallado=intento_central(modelo, estado, programa))
        resultado["sensibilidad_velocidad_con_28_estados"] = []
        for alternativa in (velocidad/2, min(1., 2*velocidad)):
            m, e, p, _ = preparar(128, velocidad_retorno_iva=alternativa)
            caso = evaluar_caso(m, e, p, (128,))
            resultado["sensibilidad_velocidad_con_28_estados"].append(
                dict(velocidad_trimestral=alternativa, **caso["ensayos"][0]))
    guardar_json(CARPETA/archivo, resultado)
    print("Ventana central verificada:", central["ventana_verificada"])
    print("Ventana con margen salarial estacionario verificada:", sensibilidad["ventana_verificada"])
    return 0 if central["ventana_verificada"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
