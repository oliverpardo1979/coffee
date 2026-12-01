"""Perfect-foresight transition with an endogenous stationary continuation for the primary-balance model."""
from dataclasses import fields

import numpy as np
from scipy.optimize import least_squares

from coffee_primary_balance import ProgramaFiscal
from long_debt_path import PathFailure
from news_path import solve


HORIZONTES = (64, 96, 128, 192, 256, 384, 512, 768, 1024, 1536, 2048)
TOL_NEWTON = 3e-13
TOL_ECUACIONES = 1e-9
TOL_SENDA = 1e-8
TOL_ESTACIONARIA = 1e-10


def fijo_independiente(modelo, final, candidato):
    """Select the VAT and relative CPI reached on the path; neither was fixed in solving the transition."""
    indices = [modelo.index[k] for k in ("tau_vat", "ipc_relativo")]

    def ecuaciones(x):
        return np.r_[modelo.residual(x, x, x, program=final), x[indices] - candidato[indices]]

    inicio = candidato.copy()
    # Perturb five allocations before the independent stationary solve, in the solver's scaled units.
    inicio[[modelo.index[k] for k in ("k", "b", "yd", "y", "Z")]] += [.007, -.009, .004, -.005, .006]
    ajuste = least_squares(ecuaciones, inicio, jac="cs", ftol=1e-14, xtol=1e-14, gtol=1e-14)
    rango = int(np.linalg.matrix_rank(ajuste.jac))
    if not ajuste.success or rango != modelo.n or np.max(np.abs(ajuste.fun)) > TOL_ESTACIONARIA:
        raise ValueError("No se verificó el punto fijo seleccionado por la trayectoria")
    return ajuste.x, dict(rango_sistema_estacionario=int(np.linalg.matrix_rank(ajuste.jac[:-2])),
                          rango_con_iva_y_nivel_ipc=rango, evaluaciones=ajuste.nfev,
                          residuo_41_ecuaciones=float(np.max(np.abs(ajuste.fun[:-2]))))


def concavidad_local(modelo, estado, senda, fijo, programa):
    """Sufficient curvature checks along the path, including its stationary continuation."""
    actual = np.vstack((senda, fijo, fijo))
    previo = np.vstack((modelo.estado_inicial(estado), actual[:-1]))
    d, l = modelo.unpack(actual), modelo.unpack(previo)
    v = modelo.derive(d, l, oil_factor=np.r_[programa.dotacion_petrolera_relativa,
                                             np.repeat(programa.dotacion_petrolera_relativa[-1], 2)])
    p, s = modelo.p, modelo.s
    # h*(h-1)^2 has second derivative 6h-4. Convex adjustment costs and concave capital formation.
    minimos = {k: float(np.min(v[k])) for k in ("hi", "hn", "hm")}
    precios = {}
    for mercado, theta, ajuste, costo_sobre_precio in (
            ("bienes_domesticos", p["theta_d"], v["ad"], d["mc"]/d["pd"]),
            ("bienes_importados", p["theta_f"], v["af"], (1+s["tau_a"])*v["mcf"]/d["pf"]),
            ("salarios", p["theta_w"], v["aw"], d["v"]/d["w"])):
        # In log own-price deviations, net sales have this curvature at the symmetric allocation.
        # The adjustment cost has curvature proportional to a*(2a-1) in successive log-price differences.
        ingreso = float(np.max((1-theta)**2 - theta**2 * costo_sobre_precio))
        indice = float(np.min(ajuste))
        if ingreso >= 0 or indice <= .5:
            raise ValueError(f"La prueba de concavidad local de precios falla en {mercado}")
        precios[mercado] = dict(curvatura_maxima_ingreso_neto=ingreso, indice_rotemberg_minimo=indice)
    if min(minimos.values()) <= 2/3 or min(p[k] for k in (
            "sigma", "eta_o", "eta_l", "zeta_I", "zeta_N", "zeta_Md", "zeta_d", "zeta_f", "zeta_w")) <= 0:
        raise ValueError("Falló la comprobación de preferencias o de costos de ajuste")
    return dict(razones_minimas_inversion_empleo_insumos=minimos, precios_y_salarios=precios)


def comprobar_infinita(modelo, estado, programa, senda):
    final = ProgramaFiscal(**{f.name: getattr(programa, f.name)[-1] for f in fields(programa)})
    fijo, prueba = fijo_independiente(modelo, final, senda[-1])
    # The final exogenous program repeats forever. Check the original equations on both sides of the join.
    series, controles = modelo.verificar(estado, programa, senda, adelanto_terminal=fijo, tolerancia=TOL_ECUACIONES)
    ultimo = modelo.unpack(senda[-1])
    heredado = {k: ultimo[k] for k in modelo.estados_heredados}
    _, enlace = modelo.verificar(heredado, final, np.tile(fijo, (2, 1)), tolerancia=TOL_ECUACIONES)
    distancia = float(np.max(np.abs(senda[-16:] - fijo)))
    if distancia > TOL_SENDA or not controles["formacion_localmente_concava"]:
        raise ValueError("La trayectoria no se aproxima a la asignación estacionaria admisible")
    optimo = concavidad_local(modelo, estado, senda, fijo, programa)
    d, s, p = modelo.unpack(fijo), modelo.s, modelo.p
    # Bounded detrended positions yield zero discounted terminal wealth if these stationary factors are below one.
    descuentos = dict(hogar=s["beta"] * s["G"]**(1-p["sigma"]),
                      deuda_interna=d["Pi"]*s["G"]/d["R"], deuda_externa=s["Pistar"]*s["G"]/d["Rf"])
    if not all(0 < factor < 1 for factor in descuentos.values()):
        raise ValueError("Los factores de descuento no verifican transversalidad en la continuación")
    prueba.update(distancia_maxima_ultimos_16_al_fijo=distancia,
                  residuo_maximo_enlace_y_fijo=max(enlace["residuos_por_ecuacion"].values()),
                  identidades_enlace_y_fijo=enlace["identidades"], minimos_enlace_y_fijo=enlace["minimos"],
                  factores_descuento_patrimonio=descuentos, optimalidad_local=optimo)
    return fijo, series, controles, prueba


def resolver_largo_plazo(modelo, estado, programa, referencia_inicial, horizontes=HORIZONTES):
    """Extend the entire nonlinear system; success requires a stationary, feasible infinite extension."""
    horizontes = tuple(horizontes)
    if (len(horizontes) < 2 or any(not isinstance(h, (int, np.integer)) for h in horizontes) or horizontes[0] < 16
            or any(b <= a for a, b in zip(horizontes, horizontes[1:]))):
        raise ValueError("Se requieren al menos dos horizontes crecientes de 16 trimestres o más")
    programa = programa.por_trimestre(horizontes[-1])
    # An apparently stationary prefix can precede a dated change already anticipated by agents.
    inicio_programa_final = 1
    for campo in fields(programa):
        valores = getattr(programa, campo.name)
        distintos = np.flatnonzero(valores != valores[-1])
        if len(distintos):
            inicio_programa_final = max(inicio_programa_final, int(distintos[-1])+2)
    inicial, terminal = modelo.estado_inicial(estado), np.eye(modelo.n)
    registro, anterior = [], None
    for h in horizontes:
        prefijo = programa.hasta(h)
        if anterior is None:
            guess = np.tile(referencia_inicial, (h, 1))
        else:
            guess = np.vstack((anterior, np.repeat(anterior[-1:], h-len(anterior), axis=0)))
            if registro[-1]["residuo_si_se_repite_el_ultimo"] <= TOL_SENDA:
                # Require a fresh Newton solve rather than accepting flat padding within tolerance.
                guess *= .9999
        try:
            senda, pasos = solve(modelo, terminal, guess, inicial, program=prefijo, tol=TOL_NEWTON)
            iteraciones = len(pasos)-1
        except PathFailure:
            senda, _, control = modelo.resolver(estado, prefijo, h, aproximacion=guess, tolerancia=TOL_NEWTON)
            iteraciones = control["iteraciones_newton"]
        _, control = modelo.verificar(estado, prefijo, senda, tolerancia=TOL_ECUACIONES)
        if not control["formacion_localmente_concava"]:
            raise ValueError(f"La raíz de {h} trimestres está fuera de la rama cóncava de inversión privada")
        fila = dict(horizonte=h, iteraciones=iteraciones, residuo_41_ecuaciones=max(control["residuos_por_ecuacion"].values()),
                    residuo_si_se_repite_el_ultimo=control["residuo_estacionario_terminal"],
                    cambio_entre_ultimos_trimestres=control["cambio_terminal_coordenadas"],
                    deuda_final_pct_pib_anual_representativo=25*modelo.deuda_sobre_pib(modelo.unpack(senda[-1])))
        registro.append(fila)
        if anterior is not None:
            comun = float(np.max(np.abs(senda[:len(anterior)]-anterior)))
            finales = float(np.max(np.abs(senda[-1]-anterior[-1])))
            fila.update(diferencia_primeros_12=float(np.max(np.abs(senda[:12]-anterior[:12]))),
                        diferencia_todo_horizonte_comun=comun, diferencia_entre_extremos=finales)
            if (h >= inicio_programa_final and max(comun, finales) <= TOL_SENDA
                    and fila["residuo_si_se_repite_el_ultimo"] <= TOL_ESTACIONARIA
                    and fila["cambio_entre_ultimos_trimestres"] <= TOL_ESTACIONARIA):
                fijo, series, controles, prueba = comprobar_infinita(modelo, estado, prefijo, senda)
                return senda, fijo, series, controles, registro, prueba
        anterior = senda
    raise ValueError("Se agotaron los horizontes sin verificar la continuación de equilibrio")
