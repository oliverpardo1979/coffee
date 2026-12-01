"""Long-run public investment with the Colombian debt anchor and a balanced government budget."""
from dataclasses import fields, replace

import numpy as np
from scipy.optimize import root

from diagnosticar_cierre_fiscal import comprobar_ancla
from long_debt_path import PathFailure
from programa_fiscal_2027 import CARPETA, ProgramaFiscal, guardar_json, preparar
from regla_fiscal_48 import COEFICIENTES_ADOPTADOS_COLOMBIA


def estacionario(modelo, final, inversion, aproximacion):
    """Fund the full investment program at trend nominal GDP and the reference gross debt ratio."""
    programa = replace(final, inversion_programada=inversion)
    nombres = modelo.residual(aproximacion, aproximacion, aproximacion, program=programa, details=True)[1]
    fila_inversion = nombres.index("primary_rule_investment")
    fila_iva = nombres.index("primary_rule_vat")
    fila_ipc = nombres.index("relative_CPI_level")

    def condiciones(x):
        d = modelo.unpack(x)
        r, _, _, v = modelo.residual(x, x, x, program=programa, details=True)
        deuda = (d["b"] + d["Z"] * d["bgf"]) / d["y"]
        r[fila_inversion] = (v["pdF"] * d["ig"] / d["y"] - inversion) / .03
        r[fila_iva] = deuda / programa.deuda_pib_referencia_previa - 1.
        r[fila_ipc] = d["ipc_relativo"] * d["y"] / programa.pib_referencia - 1.
        return r

    ajuste = root(condiciones, aproximacion, tol=1e-11)
    if not ajuste.success or np.max(np.abs(ajuste.fun)) > 1e-9:
        raise ValueError("El candidato estacionario no satisface las restricciones de deuda e inversión")

    x = ajuste.x
    d = modelo.unpack(x)
    heredados = {k: d[k] for k in modelo.estados_heredados}
    # Audit the two original policy equations with the compatible long-run VAT as rebate reference.
    tarifa_anterior = modelo.s["tau_vat"]
    try:
        modelo.s["tau_vat"] = d["tau_vat"]
        series, controles = modelo.verificar(heredados, programa, x[None, :])
    finally:
        modelo.s["tau_vat"] = tarifa_anterior
    if not controles["formacion_localmente_concava"] or controles["residuo_estacionario_terminal"] > 1e-9:
        raise ValueError("El punto fijo incumple el criterio de equilibrio estacionario")
    v = modelo.derive(d, d, oil_factor=programa.dotacion_petrolera_relativa)
    return x, dict(
        inversion_programada_pct_pib=100 * inversion,
        inversion_ejecutada_pct_pib=100 * series["inversion_publica_sobre_pib"][0],
        iva_efectivo_pct=100 * d["tau_vat"],
        deuda_bruta_pct_pib_anual=25 * (d["b"] + d["Z"] * d["bgf"]) / d["y"],
        balance_primario_pct_pib=100 * series["balance_primario_sobre_pib"][0],
        pib_deflactado_por_ipc=d["y"], produccion_domestica_no_petrolera=d["yd"],
        consumo_privado=v["c"], capital_publico_productivo=d["kg"],
        iva_recaudado_pct_pib=100 * series["recaudo_iva_sobre_pib"][0],
        ecuaciones_verificadas=len(controles["residuos_por_ecuacion"]),
        residuo_estacionario_maximo=controles["residuo_estacionario_terminal"],
        identidades=controles["identidades"],
        curvatura_formacion_capital=controles["curvatura_maxima_formacion_capital"])


def preparar_transicion(inversion, tarifa_referencia, horizonte, *, inversion_2027=None, mejora_balance_2027=0.,
                        rebaja_iva_con_deuda_baja=False):
    modelo, estado, programa, _ = preparar(horizonte, rebaja_iva_con_deuda_baja=rebaja_iva_con_deuda_baja)
    # Only the reference for VAT rebates changes. The inherited tariff comes from the measured state.
    modelo.s["tau_vat"] = tarifa_referencia
    apertura = programa.inversion_programada[0] if inversion_2027 is None else inversion_2027
    peso = np.clip((np.arange(horizonte) - 3) / 4, 0., 1.)
    # In (48) the coefficient on the reference deficit is 1 - rho_D. Holding gaps and lags
    # fixed, this raises the primary-balance target by the specified share of quarterly GDP.
    persistencia = COEFICIENTES_ADOPTADOS_COLOMBIA["rho_D"]
    perfil = np.asarray(mejora_balance_2027, dtype=float)
    if perfil.ndim == 0:
        perfil = np.full(4, perfil)
    if perfil.shape != (4,) or not np.isfinite(perfil).all():
        raise ValueError("El suplemento de 2027 requiere un escalar o cuatro valores trimestrales finitos")
    suplemento = perfil[np.minimum(np.arange(horizonte), 3)] * (1. - peso)
    programa = replace(programa, inversion_programada=apertura + peso * (inversion - apertura),
                       deficit_tendencial=programa.deficit_tendencial
                       - suplemento / (1. - persistencia))
    return modelo, estado, programa


def transicion(inversion, tarifa_referencia, estacionario_final, horizonte):
    modelo, estado, programa = preparar_transicion(inversion, tarifa_referencia, horizonte)
    registro = dict(horizonte_trimestres=horizonte, estados_2026t4=len(estado),
                    iva_heredado_pct=100 * estado["tau_vat"], iva_referencia_pct=100 * tarifa_referencia,
                    programa_inversion_pct_pib_2027_2028=(100 * programa.inversion_programada[:8]).tolist(),
                    supuesto_terminal="Repetición de la última asignación en unidades de tendencia.")
    try:
        senda, _, control = modelo.resolver(estado, programa, horizonte,
                                          aproximacion=np.tile(estacionario_final, (horizonte, 1)))
    except PathFailure as exc:
        registro.update(convergencia=False, diagnostico=str(exc),
                        residuo_maximo_directo=getattr(exc, "error_directo_cierre_completo", None),
                        enlace_entre_trimestres=getattr(exc, "enlace_entre_trimestres", None))
        return registro, None
    registro.update(convergencia=True, residuo_maximo=max(control["residuos_por_ecuacion"].values()),
                    residuo_estacionario_terminal=control["residuo_estacionario_terminal"],
                    formacion_localmente_concava=control["formacion_localmente_concava"])
    return registro, senda


def main():
    modelo, _, programa, _ = preparar(12)
    final = ProgramaFiscal(**{f.name: float(getattr(programa, f.name)[-1]) for f in fields(programa)})
    inicial = modelo.pack(modelo.ss | {"ipc_relativo": final.pib_referencia / modelo.ss["y"]})
    referencia, base = estacionario(modelo, final, final.inversion_programada, inicial)
    inversion = .026
    alternativo, bajo = estacionario(modelo, final, inversion, referencia)
    tarifa_anterior = modelo.s["tau_vat"]
    presupuesto = comprobar_ancla(modelo, replace(final, inversion_programada=inversion), tarifa_anterior)
    # With an initial tariff above the reference the rebate cannot cross it.
    cambios = {k: 100 * (bajo[k] / base[k] - 1.) for k in (
        "pib_deflactado_por_ipc", "produccion_domestica_no_petrolera", "consumo_privado", "capital_publico_productivo")}
    pruebas = {}
    for nombre, tarifa in (("referencia_iva_vigente", tarifa_anterior),
                           ("referencia_iva_recalculada", bajo["iva_efectivo_pct"] / 100)):
        prueba, senda = transicion(inversion, tarifa, alternativo, 64)
        pruebas[nombre] = [prueba]
        if senda is not None:
            larga, otra = transicion(inversion, tarifa, alternativo, 128)
            if otra is not None:
                larga["diferencia_maxima_primeros_12_coordenadas"] = float(np.max(np.abs(senda[:12] - otra[:12])))
            pruebas[nombre].append(larga)
    guardar_json(CARPETA / "sensibilidad_inversion_estacionaria.json", dict(
        base=base, sensibilidad=bajo, variacion_niveles_pct=cambios,
        presupuesto_a_deuda_y_tarifa_vigentes=presupuesto, transicion_desde_2026t4=pruebas))


if __name__ == "__main__":
    main()
