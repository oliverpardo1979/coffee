"""Build end-2026 conditioning data from history and projections available in November."""
import json
import sys
from pathlib import Path

import numpy as np

from estimar_cierre_fiscal_2026t4 import CENTRAL, estimar as estimar_balance_iva
from estimar_capital_2026t4 import estimar as estimar_capital, guardar_resultados as guardar_capital
from estimar_escala_capital_2026t4 import escala_capital
from estimar_estados_heredados_2026t4 import estimar_heredados
from estimar_deuda_gnc_2026t4 import estimar as estimar_deuda, guardar_json
from estimar_posicion_externa_2026t4 import estimar as estimar_posicion_externa

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "replication"))
from base2026_history import GDP_GROWTH_2026, POLICY_PCT_2026Q4, load_history
from regla_fiscal_48 import (COEFICIENTES_ADOPTADOS_COLOMBIA, ELASTICIDAD_RECAUDO_NO_PETROLERO_PIB_COLOMBIA,
                              PISO_INVERSION_PUBLICA_COLOMBIA,
                              PRIMER_TRIMESTRE_IVA_COLOMBIA, REZAGO_IVA_COLOMBIA,
                              TOPE_IVA_COLOMBIA, TRASLADO_RECAUDO_CICLICO_A_META_PRIMARIA_COLOMBIA,
                              terminos_heredados)


def preparar_cierre(*, guardar_estimaciones=False):
    data = ROOT / "outputs"
    historial, pib_real, pib_nom_sa = load_history(data / "equilibrio_base2026")
    carf = json.loads((data / "financiamiento2027" / "insumos.json").read_text(encoding="utf-8"))
    observados = historial[historial["year"] == 2026]
    np.testing.assert_array_equal(observados["quarter"], [1, 2, 3])

    # Close the fiscal year in pesos before forming ratios to quarterly GDP.
    pib_anual = float(pib_nom_sa.sum())
    pib_t4 = float(pib_anual - observados["gdp_nom_original"].sum())
    primario_anual = -carf["deficit_primario_pct_2026"] / 100
    total_anual = -carf["deficit_total_pct_2026"] / 100
    total_hasta_t3 = observados["balance_gnc"].sum()
    interes_hasta_t3 = observados["interest_gnc"].sum()
    primario_hasta_t3 = total_hasta_t3 + interes_hasta_t3
    total_t4 = total_anual * pib_anual - total_hasta_t3
    primario_t4 = primario_anual * pib_anual - primario_hasta_t3
    interes_t4 = (primario_anual - total_anual) * pib_anual - interes_hasta_t3
    np.testing.assert_allclose(primario_t4 - interes_t4, total_t4, rtol=1e-12)
    np.testing.assert_allclose([100 * (total_hasta_t3 + total_t4) / pib_anual,
                                100 * (primario_hasta_t3 + primario_t4) / pib_anual],
                               [-carf["deficit_total_pct_2026"], -carf["deficit_primario_pct_2026"]])

    inflacion_anual = 7.1  # Banco de la República, IPoM October 2026, December projection.
    ipc_septiembre = 1 + observados["ipc_ytd_pct"][-1] / 100
    ipc_diciembre = 1 + inflacion_anual / 100
    factor_ipc_t4 = ipc_diciembre / ipc_septiembre
    tasa_t4 = (1 + POLICY_PCT_2026Q4 / 100) ** .25
    np.testing.assert_allclose(factor_ipc_t4 * ipc_septiembre, ipc_diciembre)
    np.testing.assert_allclose(100 * (tasa_t4**4 - 1), POLICY_PCT_2026Q4)
    np.testing.assert_allclose(pib_real[-4:].sum() / pib_real[:4].sum() - 1, GDP_GROWTH_2026)

    # Unit of each DANE GDP release: COP billions (miles de millones).
    periodos = [f"{int(r['year'])}-T{int(r['quarter'])}" for r in historial] + ["2026-T4"]
    historia_real = {p: float(y) for p, y in zip(periodos, pib_real, strict=True)}
    deficits_t4 = {"DT": -total_t4 / pib_t4, "DP": -primario_t4 / pib_t4}
    agregado_colombia = "DP"
    deficits_tendenciales = {"DT": .035, "DP": .007}  # Rounded paper values, section 3.
    terminos = {}
    for agregado in deficits_t4:
        constante, peso = terminos_heredados(deficits_tendenciales[agregado], deficits_t4[agregado])
        terminos[agregado] = {"constante": constante, "coeficiente_de_rho_D": peso}

    cierre = {
        "cierre": "2026-T4",
        "corte_de_revision": "2026-11-30",
        "primer_trimestre_a_resolver": "2027-T1",
        "escenario_base_desde_2027t1": {
            "pago_integro_de_la_deuda": True,
            "innovaciones_exogenas_nuevas": 0.0,
            "prima_de_riesgo_ecuacion": 53,
            "prima_de_riesgo_incluye_deuda_publica_interna": True,
        },
        "gnc_anual_proyeccion_carf_sin_ley": {
            "balance_total_pct_pib_anual": total_anual * 100,
            "balance_primario_pct_pib_anual": primario_anual * 100,
            "deuda_neta_cierre_pct_pib_anual": carf["deuda_neta_pct_2026"],
            "supuesto_del_carf": "El cierre central de 2026 incorpora un recorte adicional antes de diciembre.",
        },
        "gnc_trimestre_estimado_sin_desestacionalizar": {
            "pib_nominal_t4_miles_de_millones_cop": pib_t4,
            "pib_nominal_2026_miles_de_millones_cop": pib_anual,
            "balance_total_t4_miles_de_millones_cop": total_t4,
            "balance_primario_t4_miles_de_millones_cop": primario_t4,
            "intereses_t4_miles_de_millones_cop": interes_t4,
            "balance_total_pct_pib_t4": 100 * total_t4 / pib_t4,
            "balance_primario_pct_pib_t4": 100 * primario_t4 / pib_t4,
            "intereses_pct_pib_t4": 100 * interes_t4 / pib_t4,
        },
        "actividad_precios_politica": {
            "pib_real_sa_calendario_miles_de_millones_cop_de_2015": historia_real,
            "pib_real_t4_variacion_trimestral_pct": 100 * (pib_real[-1] / pib_real[-2] - 1),
            "pib_real_2026_crecimiento_anual_proyectado_pct": 100 * GDP_GROWTH_2026,
            "ipc_general_diciembre_variacion_anual_proyectada_pct": inflacion_anual,
            "ipc_general_t4_factor_trimestral_estimado": factor_ipc_t4,
            "tasa_politica_cierre_ea_pct_supuesto_octubre": POLICY_PCT_2026Q4,
            "tasa_politica_cierre_factor_trimestral": tasa_t4,
        },
        "deuda_bruta_gnc_octubre_observada_billones_cop": {
            "interna": 938.780, "externa_convertida_a_cop": 261.459,
            "total": carf["deuda_bruta_octubre"],
        },
        "insumos_regla_48": {
            "aplicacion_colombia": {
                "agregado": agregado_colombia,
                "coeficientes_adoptados": COEFICIENTES_ADOPTADOS_COLOMBIA.copy(),
                "elasticidad_recaudo_tributario_no_petrolero_al_pib": ELASTICIDAD_RECAUDO_NO_PETROLERO_PIB_COLOMBIA,
                "pesos_de_mejora_en_meta_primaria_por_peso_de_recaudo_ciclico":
                    TRASLADO_RECAUDO_CICLICO_A_META_PRIMARIA_COLOMBIA,
                "serie_balance_historico_pct_pib_trimestral": "balance_primario_pct_pib_trimestral",
                "deficit_previo_referencia_gnc_sin_desestacionalizar_sobre_pib_t4": deficits_t4[agregado_colombia],
                "instrumentos_de_ajuste": {
                    "orden": ["inversion_publica_aplazable", "tarifa_efectiva_iva"],
                    "faltante_que_persiste": "desvio_del_balance_primario_respecto_de_la_meta",
                    "criterio_para_proponer_el_alza": "cubrir el faltante del trimestre después de agotar la inversión, con la base de IVA del mismo trimestre",
                    "inversion_programada_sobre_pib_por_trimestre": None,
                    "piso_inversion_publica_sobre_pib_trimestral": PISO_INVERSION_PUBLICA_COLOMBIA,
                    "primer_trimestre_respuesta_iva": "{}-T{}".format(*PRIMER_TRIMESTRE_IVA_COLOMBIA),
                    "iva_sin_tope": TOPE_IVA_COLOMBIA is None,
                    "tarifa_iva_efectiva_maxima": TOPE_IVA_COLOMBIA,
                    "rezago_iva_trimestres": REZAGO_IVA_COLOMBIA,
                },
            },
            "deficit_t4_sobre_pib_t4_positivo_si_faltante_referencia_gnc": deficits_t4,
            "referencias_estacionarias_del_articulo_redondeadas": {
                **deficits_tendenciales, "deuda_sobre_PIB_anual": .575,
            },
            "terminos_afines_si_se_utilizan_referencias_GNC_sin_ajuste_estacional": terminos,
            "agregado_en_la_configuracion_general_de_los_autores": None,
            "instrumento_en_la_configuracion_general_de_los_autores": None,
            "coeficientes_de_los_autores": dict.fromkeys(["rho_D", "rho_PIB", "rho_B", "rho_oil"]),
            "precio_petroleo_en_pesos_t4_relativo_a_su_referencia_del_modelo": None,
        },
    }
    fiscal = estimar_balance_iva(cierre)
    deuda = estimar_deuda(cierre, fiscal)
    externa = estimar_posicion_externa(deuda)
    primario, iva = fiscal["balance_primario"], fiscal["iva"]
    regla = cierre["insumos_regla_48"]
    aplicacion = regla["aplicacion_colombia"]
    aplicacion["deficit_primario_heredado_ec48_sobre_pib_t4"] = primario["deficit_heredado_ec48"]
    aplicacion["medicion_balance_heredado"] = {
        "cobertura": "GNC, balance primario antes de intereses",
        "estado": "Estimación con ventana adoptada por el usuario",
        "muestra_estacional": CENTRAL,
        "balance_ajustado_sobre_pib_t4": primario["balance_ajustado_sobre_pib_t4"],
        "cierre_anual_carf_sin_ley_sobre_pib_anual": primario["saldo_anual_carf_sobre_pib"],
        "archivo": "estimacion_balance_iva.json",
    }
    instrumentos = aplicacion["instrumentos_de_ajuste"]
    instrumentos["tarifa_iva_efectiva_heredada_de_2026t4"] = iva["tarifa_inicial_acordada_2027t1"]
    instrumentos["estimaciones_tarifa_inicial"] = {
        "estado": "El usuario fijó 5,71 % sobre la base anual de la ecuación 43. Se deducen únicamente pagos extraordinarios identificados en el ingreso utilizado.",
        "cuatro_trimestres_2026": iva["tarifa_equivalente_cuatro_trimestres"],
        "solo_t4_desestacionalizado": iva["sensibilidad_tarifa"]["t4_con_recaudo_ajustado"],
        "deduccion_conciliada_miles_de_millones_cop": iva["pagos_extraordinarios_conciliados_deducidos"],
        "unidad": "fracción de las ventas antes de IVA de la ecuación 43",
        "archivo": "estimacion_balance_iva.json",
    }
    regla["deuda_bruta_sobre_pib_trimestral_original_sin_selectivo"] = deuda["razones_para_coffee"]["sobre_pib_trimestral_del_modelo"]["total"]
    cierre["deuda_y_activos_gnc_estimados_2026t4"] = {
        "condicion": "Deuda neta del escenario CARF sin ley. Activos proyectados por componente, deuda externa por moneda y deuda interna por diferencia.",
        "saldos_billones_cop": deuda["saldos_diciembre_estimados_billones_cop"],
        "porcentajes_pib_anual": deuda["porcentajes_pib_anual"], "razones_para_coffee": deuda["razones_para_coffee"],
        "archivo": "estimacion_deuda_gnc.json",
    }
    cierre["posicion_y_costo_externos_estimados_2026t4"] = {
        "cobertura_bf": externa["cobertura"],
        "decisiones": externa["decisiones"],
        "lectura": "Saldos estimados con información al 30 de noviembre. La cobertura y la tasa de pago se adoptaron para la primera corrida.",
        "neto_privado_aproximado_millones_usd": externa["diciembre_estimado"]["neto"],
        "unidades_modelo": externa["unidades_modelo"],
        "tasa_externa_pct_anual_simple": externa["costo_externo"]["tasa_externa_pct_anual_simple"],
        "interes_adoptado_pago_2027t1_pct": externa["costo_externo"]["interes_pct_2027t1"],
        "rf_bruto_trimestral_heredado_para_pagos_2027t1": externa["costo_externo"]["factor_rf_heredado"],
        "r_estrella_bruto_trimestral_cierre": externa["costo_externo"]["factor_r_estrella_trimestral"],
        "archivo": "estimacion_posicion_externa.json",
    }
    capital, trayectoria_capital = estimar_capital(cierre)
    escala = escala_capital(cierre, capital, float(pib_nom_sa[-1]) / 1000)
    cierre["capital_estimado_2026t4"] = {
        "unidad": capital["unidad"], "saldos_t4": capital["saldos_t4"], "pct_pib_real_anual": capital["pct_pib_real_anual"],
        "inversion_privada_t4": capital["inversion_cierre"]["inversion_privada"],
        "razones_valor_reposicion_sobre_pib_nominal_trimestral_coffee":
            capital["razones_valor_reposicion_sobre_pib_nominal_trimestral_coffee"],
        "decision_inventario_publico_2019": capital["decision_inventario_publico_2019"],
        "decisiones_medicion": capital["decisiones_medicion"],
        "convencion_de_referencia": "Cobertura institucional del FMI y el DANE. Eficiencia pública de 0,5 sobre el inventario inicial y los flujos. La referencia usa la acumulación ordinaria y la baja extraordinaria por el sismo se reserva para sensibilidad.",
        "referencia_de_precios_adoptada": escala["referencia_de_precios_adoptada"],
        "referencia_de_precios_sensibilidad": escala["referencia_de_precios_sensibilidad"],
        "archivo_escala": "estimacion_escala_capital.json",
        "archivo": "estimacion_capital.json",
    }
    cierre["estado_inicial_parcial"] = {
        **escala["opciones"][escala["referencia_de_precios_adoptada"]]["candidatos_estado_t4"],
        "deficit_primario": aplicacion["deficit_primario_heredado_ec48_sobre_pib_t4"],
        "tau_vat": instrumentos["tarifa_iva_efectiva_heredada_de_2026t4"],
        "R": tasa_t4,
        "Rf": externa["costo_externo"]["factor_rf_heredado"],
    }
    medicion = estimar_heredados(cierre, escala, pib_nom_sa)
    cierre["estado_inicial"] = cierre["estado_inicial_parcial"] | medicion["estados_incorporados"]
    cierre["otros_estados_pendientes_de_medicion_en_unidades_del_modelo"] = []
    cierre["medicion_de_estados_heredados"] = {
        "archivo": "estimacion_estados_heredados.json", "metodo": "estados_heredados.md",
        "lectura": "El estado inicial de la corrida central contiene los 28 valores. El campo estado_inicial_parcial conserva los diez incorporados en la revisión anterior. El trimestre de cierre es una estimación.",
    }
    regla["deuda_interna_mas_externa_t4_sobre_pib_en_unidades_del_modelo"] = medicion["deuda_bruta_sobre_pib_ajustado"]
    if guardar_estimaciones:
        carpeta = data / "coffee_original_2026t4"
        guardar_json(carpeta / "estimacion_balance_iva.json", fiscal)
        guardar_json(carpeta / "estimacion_deuda_gnc.json", deuda)
        guardar_json(carpeta / "estimacion_posicion_externa.json", externa)
        guardar_capital(capital, trayectoria_capital)
        guardar_json(carpeta / "estimacion_escala_capital.json", escala)
        guardar_json(carpeta / "estimacion_estados_heredados.json", medicion)
    return cierre


if __name__ == "__main__":
    cierre = preparar_cierre(guardar_estimaciones=True)
    deuda = cierre["deuda_bruta_gnc_octubre_observada_billones_cop"]
    np.testing.assert_allclose(deuda["interna"] + deuda["externa_convertida_a_cop"], deuda["total"])
    carpeta = ROOT / "outputs" / "coffee_original_2026t4"
    carpeta.mkdir(exist_ok=True)
    guardar_json(carpeta / "estado_2026t4.json", cierre)
