"""Reproduce controlled tests of the primary-balance transition. No Colombian forecast."""
import argparse
import json
from pathlib import Path

import numpy as np

from resolver_balance_primario import ejecutar
from coffee_dynamics import Model
from coffee_primary_balance import PrimaryBalanceModel, ProgramaFiscal
from long_debt_path import PathFailure


def verificar():
    # rho_oil is an explicit test value; it has not been estimated for Colombia.
    # Published historical controls for the deficit-ceiling experiment.
    coef = dict(rho_PIB=.1288, rho_B=.0575, rho_oil=.02, velocidad_retorno_iva=0., igualdad_balance=False)
    modelo = PrimaryBalanceModel(**coef)
    estado = {k: modelo.ss[k] for k in modelo.estados_heredados}
    h, ventana = 256, 12
    ancla = estado["deficit_primario"]
    iva_inicial = estado["tau_vat"]
    inversion_base = modelo.s["ig"]*modelo.steady_derived["pdF"]/modelo.s["GDP"]
    base_inicial = modelo.steady_derived["vat_base"]/modelo.s["GDP"]
    comun = dict(pib_referencia=modelo.s["GDP"], deuda_pib_referencia_previa=modelo.s["bt"]/modelo.s["GDP"],
                 factor_petroleo_previo=1/modelo.ss["Z"], inflacion_referencia_bruta=modelo.s["Pi"])

    # Recover the old stationary allocations at the exact zero-adjustment boundary.
    antigua = Model()
    cero = np.zeros(antigua.n)
    assert antigua.n == 38 and np.max(np.abs(antigua.residual(cero, cero, cero))) < 1e-10
    estacionario = ProgramaFiscal(inversion_base, ancla, **comun)
    senda, _, _ = modelo.resolver(estado, estacionario, 8)
    assert np.max(np.abs(senda)) < 1e-10
    incompatible = senda.copy()
    incompatible[0, modelo.index["co"]] += .01
    try:
        modelo.verificar(estado, estacionario, incompatible)
    except ValueError:
        pass
    else:
        raise AssertionError("Se aceptaron compras de los hogares incompatibles con la trayectoria")
    try:
        modelo.estado_inicial({k: v for k, v in estado.items() if k != "tau_vat"})
    except ValueError as exc:
        assert "tau_vat" in str(exc)
    else:
        raise AssertionError("Se sustituyó la tarifa inicial ausente")

    # Isolate the timing, sign and numeraire of each gap in (48).
    lag, actual = modelo.ss.copy(), modelo.ss.copy()
    lag.update(deficit_primario=ancla+.01, b=lag["b"]+.01*comun["deuda_pib_referencia_previa"],
               ipc_relativo=1.02)
    actual["ipc_relativo"] = 1.03
    esperado = ancla + .2*.01 - coef["rho_PIB"]*.03 - coef["rho_B"]*.01 - coef["rho_oil"]*.02
    np.testing.assert_allclose(modelo.meta(lag, actual, estacionario), esperado, atol=1e-14, rtol=0.)

    casos = {}
    for nombre, inversion_t1, cambio_referencia in (
        ("programa_completo", .023, 0.), ("recorte_parcial", .046, -.012), ("piso_e_iva", .046, -.04)
    ):
        plan = np.full(2*h, .046)
        plan[0] = inversion_t1
        referencia = np.full(2*h, ancla)
        referencia[0] += cambio_referencia
        programa = dict(inversion_programada=plan, deficit_tendencial=referencia, **comun)
        insumos = dict(estado_inicial=estado, coeficientes=coef, programa=programa,
                       horizonte_corto=h, trimestres_a_informar=ventana, tolerancia_horizonte=1e-5)
        resultado = ejecutar(insumos)
        primero = resultado["trimestres"][0]
        controles = resultado["verificacion"]
        control = controles["horizonte_largo"]
        assert controles["estable_en_ventana"] and control["formacion_localmente_concava"]
        ig = primero["inversion_publica_sobre_pib"]
        tarifa = primero["tarifa_iva"]
        balance, meta = primero["balance_primario_sobre_pib"], primero["meta_balance_primario_sobre_pib"]
        if nombre == "programa_completo":
            assert abs(ig-inversion_t1) < 1e-10 and balance > meta+1e-5
        elif nombre == "recorte_parcial":
            assert 0 < ig < inversion_t1 and abs(balance-meta) < 1e-10
        else:
            assert abs(ig) < 1e-10 and tarifa > iva_inicial and abs(balance-meta) < 1e-10
            assert abs(tarifa*base_inicial-primero["recaudo_iva_sobre_pib"]) > 1e-5
            assert abs(primero["consumo"]-modelo.s["c"]) > 1e-3
        if nombre != "piso_e_iva":
            np.testing.assert_allclose(tarifa, iva_inicial, atol=1e-10, rtol=0.)
        casos[nombre] = dict(
            cambio_transitorio_deficit_tendencial=cambio_referencia, primer_trimestre=primero,
            recaudo_con_base_sobre_pib_congelada=tarifa*base_inicial,
            max_residuo_ecuaciones=max(control["residuos_por_ecuacion"].values()),
            residuos_por_ecuacion=control["residuos_por_ecuacion"],
            identidades_horizonte_largo=control["identidades"], minimos=control["minimos"],
            curvatura_maxima_formacion_capital=control["curvatura_maxima_formacion_capital"],
            cambio_terminal=control["cambio_terminal_coordenadas"],
            residuo_estacionario_terminal=control["residuo_estacionario_terminal"],
            diferencia_entre_horizontes=controles["diferencia_maxima_coordenadas"])
    # A failed attempt is kept as numerical evidence without attributing an economic outcome to it.
    ref_estres = np.full(32, ancla)
    ref_estres[0] -= .055
    prueba_estres = dict(horizonte=32, cambio_transitorio_deficit_tendencial=-.055,
                         inversion_programada_sobre_pib=.046)
    try:
        _, _, control_estres = modelo.resolver(estado, ProgramaFiscal(.046, ref_estres, **comun), 32)
        prueba_estres.update(estado="convergencia", residuo=max(control_estres["residuos_por_ecuacion"].values()))
    except PathFailure as exc:
        prueba_estres.update(estado="sin_convergencia", detalle=str(exc))
    return dict(alcance="Pruebas de integración con estados estacionarios e insumos de ensayo.",
                calibracion="outputs/steady_state_g26_r31/solution.json",
                coeficientes_prueba=coef, persistencia_trimestral=.2, estados_iniciales=estado,
                programa_comun_desde_t2=dict(inversion_programada=.046, deficit_tendencial=ancla, **comun),
                base_iva_inicial_sobre_pib=base_inicial, consumo_inicial=modelo.s["c"],
                horizontes=[h, 2*h], trimestres_comparados=ventana, tolerancia_horizonte=1e-5,
                ecuaciones=modelo.n, casos=casos, prueba_adicional_de_estres=prueba_estres)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--salida", type=Path)
    args = parser.parse_args()
    texto = json.dumps(verificar(), indent=2, ensure_ascii=False, allow_nan=False)
    if args.salida:
        args.salida.write_text(texto+"\n", encoding="utf-8")
    else:
        print(texto)
