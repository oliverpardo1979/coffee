"""Build Colombia's quarterly primary-balance program from the dated 2026-T4 estimates."""
import calendar
import csv
from dataclasses import asdict

import numpy as np

from estimar_capital_2026t4 import CARPETA, FUENTES, ROOT, guardar_json, leer_json
from resolver_balance_primario import PrimaryBalanceModel, ProgramaFiscal
from regla_fiscal_48 import (COEFICIENTES_ADOPTADOS_COLOMBIA, VELOCIDAD_RETORNO_IVA_COLOMBIA,
                            rho_pib_por_traslado_en_pesos)


def preparar(horizonte, *, velocidad_retorno_iva=VELOCIDAD_RETORNO_IVA_COLOMBIA, rebaja_iva_con_deuda_baja=False):
    cierre = leer_json(CARPETA / "estado_2026t4.json")
    estado = cierre["estado_inicial"]
    capital = leer_json(CARPETA / "estimacion_capital.json")
    escala = leer_json(CARPETA / "estimacion_escala_capital.json")
    preliminar = leer_json(CARPETA / "calibracion_parcial_regla_48.json")
    calibracion = leer_json(ROOT / "outputs/steady_state_g26_r31/solution.json")
    estacionario = calibracion["state"]
    pib = escala["pib_nominal_sa_antes_de_selectivo_billones"]
    actividad = escala["pib_real_sa_y_tendencia_billones_de_2015"]["2026-T4"]
    brecha_inicial = actividad["pib_real"] / actividad["tendencia_distribuida"]
    pib_referencia = estado["ipc_relativo"] * estado["y"] / brecha_inicial
    inversion = capital["inversion_cierre"]["inversion_gobierno"] * capital["deflactor_inversion_t3_heredado_en_t4"] / pib
    deficit = estacionario["dp"] / estacionario["GDP"]
    deficit_anual = -cierre["gnc_anual_proyeccion_carf_sin_ley"]["balance_primario_pct_pib_anual"] / 100
    # Map only the change in the escape margin onto the accounting primary balance.
    # Equation (48) separately responds to the debt stock.
    reduccion_margen = .020 - .008
    deficit_2027 = deficit_anual - reduccion_margen
    peso_recaudo = preliminar["referencia_anual_para_la_respuesta_trimestral_al_pib"]["recaudo_contemporaneo_sobre_pib_referencia"]
    coef = dict(rho_PIB=rho_pib_por_traslado_en_pesos(deficit_referencia_sobre_pib=deficit,
                                                      recaudo_contemporaneo_sobre_pib=peso_recaudo),
                rho_B=preliminar["rho_B_equivalente_directo_condicional"], rho_oil=0.)
    # Reconstruct the dated ceiling-policy experiment. The current application reuses its program and states.
    modelo = PrimaryBalanceModel(solution=calibracion, igualdad_balance=False, velocidad_retorno_iva=velocidad_retorno_iva,
                                 rebaja_iva_con_deuda_baja=rebaja_iva_con_deuda_baja, **coef)
    inversion_tendencia = modelo.steady_derived["pdF"] * estacionario["ig"] / estacionario["GDP"]

    # Both quarters have 92 days. Keep the T3 average daily volume and realized USD price.
    with (FUENTES / "observaciones.csv").open(encoding="utf-8", newline="") as f:
        produccion = {r["periodo"]: float(r["valor"]) for r in csv.DictReader(f)
                      if r["serie"] == "produccion_fiscalizada_crudo"}
    dias_t3 = [calendar.monthrange(2026, m)[1] for m in (7, 8, 9)]
    volumen = sum(d * produccion[f"2026-{m:02d}"] for m, d in zip((7, 8, 9), dias_t3)) / sum(dias_t3)
    dias_t4 = sum(calendar.monthrange(2026, m)[1] for m in (10, 11, 12))
    precios = leer_json(FUENTES / "series_estados_heredados.json")["canasta_venta_crudo_ecopetrol_usd_barril"]
    precio = precios["2026-T3"]["precio"]
    trm = cierre["posicion_y_costo_externos_estimados_2026t4"]["unidades_modelo"]["trm_cop_usd"]
    petroleo = volumen * dias_t4 * precio * trm / 1e12
    valor_modelo = petroleo * estado["y"] / pib
    dotacion_t4 = valor_modelo / (estado["Z"] * estacionario["oil"])

    # Hold opening shares in 2027. Close one fourth of each initial gap per quarter in 2028.
    t = np.arange(horizonte)
    avance = np.clip((t - 3) / 4, 0., 1.)
    dotacion = dotacion_t4 + avance * (1. - dotacion_t4)
    programa = ProgramaFiscal(
        inversion_programada=inversion + avance * (inversion_tendencia - inversion),
        deficit_tendencial=deficit_2027 + avance * (deficit - deficit_2027),
        pib_referencia=pib_referencia, deuda_pib_referencia_previa=estacionario["bt"] / estacionario["GDP"],
        factor_petroleo_previo=1. / modelo.ss["Z"], inflacion_referencia_bruta=estacionario["Pi"],
        dotacion_petrolera_relativa=dotacion,
        dotacion_petrolera_relativa_previa=np.r_[dotacion_t4, dotacion[:-1]],
    ).por_trimestre(horizonte)
    detalle = dict(
        corte="2026-11-30", primer_trimestre="2027-T1", estados_heredados=len(estado),
        inversion_2027_sobre_pib=inversion, inversion_tendencial_sobre_pib=inversion_tendencia,
        deficit_primario_tendencial_sobre_pib=deficit, deficit_primario_referencia_2027_sobre_pib=deficit_2027,
        deficit_primario_anual_2026_sobre_pib=deficit_anual, reduccion_margen_2027=reduccion_margen,
        pib_referencia_en_unidades_del_modelo=pib_referencia, brecha_pib_volumen_inicial=brecha_inicial-1.,
        crecimiento_real_anual=estacionario["G"]**4 - 1, inflacion_referencia_anual=estacionario["Pi"]**4 - 1,
        deuda_bruta_referencia_sobre_pib_trimestral=estacionario["bt"] / estacionario["GDP"],
        petroleo_2026t4=dict(barriles_diarios=volumen, dias=dias_t4, usd_por_barril=precio,
                            cop_por_usd=trm, valor_bruto_billones_cop=petroleo, valor_bruto_modelo=valor_modelo,
                            dotacion_en_divisa_sobre_tendencia=dotacion_t4,
                            fraccion_del_valor_bruto_para_gobierno=modelo.p["omega_oil"] * modelo.p["psi_oil"]),
        coeficientes={**COEFICIENTES_ADOPTADOS_COLOMBIA, **coef},
        recaudo_contemporaneo_sobre_pib=peso_recaudo,
        otros_parametros={k: estacionario[k] for k in ("tau_c", "tau_N_o", "tau_N_l", "tau_k", "tau_a",
                                                         "tau_D", "tl", "to", "cg", "Rstar", "beta", "Pistar")},
        tarifa_iva_heredada=estado["tau_vat"], tarifa_iva_referencia=estacionario["tau_vat"],
        velocidad_trimestral_retorno_iva=velocidad_retorno_iva, interes_externo_heredado=estado["Rf"] - 1,
        programa=[dict(trimestre=f"{2027+j//4}-T{1+j%4}", **{k: float(v[j]) for k, v in asdict(programa).items()})
                  for j in range(min(horizonte, 9))],
        desde_2029="Se repiten las referencias de 2029-T1. Inversión ejecutada, precios y balances son endógenos.",
    )
    return modelo, estado, programa, detalle


if __name__ == "__main__":
    _, _, _, detalle = preparar(9)
    guardar_json(CARPETA / "programa_fiscal_2027.json", detalle)
