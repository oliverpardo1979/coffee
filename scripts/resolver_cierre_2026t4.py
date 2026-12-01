"""Run the dated Colombian state and report only paths that pass the numerical checks."""
import numpy as np

from programa_fiscal_2027 import CARPETA, guardar_json, preparar
from long_debt_path import PathFailure


VENTANA = 12
TOL_VENTANA = 1e-5
TOL_COLA = 1e-6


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
        if sol_anterior is not None:
            distancias = np.abs(x[:VENTANA]-sol_anterior[:VENTANA])
            t_max, j_max = np.unravel_index(np.argmax(distancias), distancias.shape)
            dif = float(distancias[t_max, j_max])
            cambios_2027 = {k: float(100*np.max(np.abs(series[k][:4]/series_anteriores[k][:4]-1)))
                            for k in ("pib", "consumo")}
            estable = dif <= TOL_VENTANA
            cola = control["residuo_estacionario_terminal"] <= TOL_COLA
            comparaciones.append(dict(horizontes=[len(sol_anterior),h], diferencia_maxima=dif,
                                      variable_diferencia_maxima=modelo.names[j_max],
                                      periodo_diferencia_maxima=f"{2027+t_max//4}-T{1+t_max%4}",
                                      diferencia_relativa_maxima_en_2027_pct=cambios_2027,
                                      estable_en_ventana=estable, cola_estacionaria=cola))
            if estable and cola and control["formacion_localmente_concava"]:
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
    horizontes = (64,128,256)
    modelo, estado, programa, detalle = preparar(512)
    verificar_petroleo(modelo, estado, programa, detalle)
    assert len(estado) == len(modelo.estados_heredados) == 28
    np.testing.assert_allclose(programa.inversion_programada[:4], detalle["inversion_2027_sobre_pib"])
    np.testing.assert_allclose(programa.deficit_tendencial[:4], .027)
    assert abs(estado["ipc_relativo"]*estado["y"]/programa.pib_referencia[0]-1-detalle["brecha_pib_volumen_inicial"]) < 1e-12
    # Re-anchor the level of the employer wage alone. A common rescaling of Q3 and Q4 preserves wage inflation.
    margen = modelo.p["theta_w"]/(modelo.p["theta_w"]-1)
    alternativo = estado | {"w": margen*estado["v"]}
    central = evaluar_caso(modelo, estado, programa, horizontes)
    sensibilidad = evaluar_caso(modelo, alternativo, programa, (128,256,512))
    resultado = dict(trimestres_a_comparar=VENTANA, tolerancia_entre_horizontes=TOL_VENTANA,
                     tolerancia_residuo_estacionario_terminal=TOL_COLA, prueba_cuatro_pagos_petroleros=True,
                     central=central, sensibilidad_margen_salarial=sensibilidad)
    guardar_json(CARPETA/"diagnostico_programa_fiscal_2027.json", resultado)
    print("Ventana central verificada:", central["ventana_verificada"])
    print("Ventana con margen salarial estacionario verificada:", sensibilidad["ventana_verificada"])
    return 0 if central["ventana_verificada"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
