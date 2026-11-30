"""Build end-2026 conditioning data from history and projections available in November."""
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "replication"))
from base2026_history import GDP_GROWTH_2026, POLICY_PCT_2026Q4, load_history
from regla_fiscal_48 import (COEFICIENTES_ADOPTADOS_COLOMBIA, ELASTICIDAD_RECAUDO_NO_PETROLERO_PIB_COLOMBIA,
                              PISO_INVERSION_PUBLICA_COLOMBIA,
                              PRIMER_TRIMESTRE_IVA_COLOMBIA, REZAGO_IVA_COLOMBIA,
                              TOPE_IVA_COLOMBIA, TRASLADO_RECAUDO_CICLICO_A_META_PRIMARIA_COLOMBIA,
                              terminos_heredados)


def preparar_cierre():
    data = ROOT / "outputs"
    historial, pib_real, pib_nom_sa = load_history(data / "equilibrio_base2026")
    carf = json.loads((data / "financiamiento2027" / "insumos.json").read_text(encoding="utf-8"))
    observados = historial[historial["year"] == 2026]
    np.testing.assert_array_equal(observados["quarter"], [1, 2, 3])

    # Close the fiscal year in pesos before forming ratios to quarterly GDP.
    pib_anual = float(pib_nom_sa.sum())
    pib_t4 = pib_anual - observados["gdp_nom_original"].sum()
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

    return {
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
                    "tarifa_iva_efectiva_heredada_de_2026t4": None,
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
            "deuda_interna_mas_externa_t4_sobre_pib_en_unidades_del_modelo": None,
            "precio_petroleo_en_pesos_t4_relativo_a_su_referencia_del_modelo": None,
        },
        "otros_estados_pendientes_de_medicion_en_unidades_del_modelo": [
            "Capital privado y público de cierre",
            "Posición externa privada y costo externo heredado",
            "Inversión privada, trabajo e insumos importados rezagados",
            "Salarios, precios relativos e inflaciones sectoriales rezagados",
            "Registros petroleros para utilidades y rentas diferidas",
        ],
    }


if __name__ == "__main__":
    cierre = preparar_cierre()
    deuda = cierre["deuda_bruta_gnc_octubre_observada_billones_cop"]
    np.testing.assert_allclose(deuda["interna"] + deuda["externa_convertida_a_cop"], deuda["total"])
    carpeta = ROOT / "outputs" / "coffee_original_2026t4"
    carpeta.mkdir(exist_ok=True)
    (carpeta / "estado_2026t4.json").write_text(
        json.dumps(cierre, indent=2, ensure_ascii=False, allow_nan=False) + "\n", encoding="utf-8")
