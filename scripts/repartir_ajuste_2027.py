"""Distribuye el cambio del BPNE anual y calcula referencias para la ecuación 48."""
import csv
import json
import sys
from decimal import Decimal
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "replication"))
from regla_fiscal_48 import (COEFICIENTES_ADOPTADOS_COLOMBIA, ELASTICIDAD_RECAUDO_NO_PETROLERO_PIB_COLOMBIA,
                              TRASLADO_RECAUDO_CICLICO_A_META_PRIMARIA_COLOMBIA, meta_balance_primario_con_recaudo_ciclico,
                              recaudo_no_petrolero_con_brecha, rho_pib_por_traslado_en_pesos)

CARPETA = ROOT / "outputs" / "coffee_original_2026t4"
# MFMP 2026, pp. 46 y 49. Cifras en puntos del PIB anual.
DEUDA_NETA_CIERRE_2025 = Decimal("58.6")
DESVIO_AUTORIZADO_2026 = Decimal("2.00")
DESVIO_AUTORIZADO_2027 = Decimal("0.80")

# CARF, análisis del MFMP de junio de 2026, cuadro 5, y elasticidades 2026, nota 16.
RECAUDO_NO_PETROLERO_SOBRE_PIB_2027 = Decimal("0.140")
PARTICIPACION_HISTORICA_NO_CUOTAS = Decimal("0.87")


def piso_ordinario_bpne(deuda_neta_previa):
    """Piso anual en puntos del PIB, artículo 5 de la Ley 1473 de 2011."""
    if deuda_neta_previa > 70:
        return Decimal("1.8")
    return Decimal("0.2") + Decimal("0.1") * (deuda_neta_previa - 55)


def equivalencia_deuda(deuda_neta_previa, referencia_deuda_coffee):
    """Traduce un punto adicional de deuda anual al efecto directo de la ecuación 48."""
    aumento_piso = piso_ordinario_bpne(deuda_neta_previa + 1) - piso_ordinario_bpne(deuda_neta_previa)
    aporte = aumento_piso / 4
    peso_pib_trimestre = Decimal("0.25")
    cambio_deficit = -aporte / peso_pib_trimestre
    # El regresor relativo sube 0,01 / referencia cuando la deuda aumenta un punto del PIB.
    rho_B_directo = -cambio_deficit * referencia_deuda_coffee
    return {
        "deuda_neta_inicial_pct_pib_anual": float(deuda_neta_previa),
        "aumento_deuda_neta_pp_pib_anual": 1,
        "aumento_piso_bpne_pp_pib_anual": float(aumento_piso),
        "aporte_trimestral_pp_pib_anual": float(aporte),
        "peso_pib_de_cada_trimestre": float(peso_pib_trimestre),
        "cambio_deficit_primario_pp_pib_del_trimestre": float(cambio_deficit),
        "deuda_referencia_coffee_fraccion_pib_anual": float(referencia_deuda_coffee),
        "rho_B_equivalente_directo_condicional": float(rho_B_directo),
        "coeficientes_adoptados_colombia": COEFICIENTES_ADOPTADOS_COLOMBIA.copy(),
        "elasticidad_recaudo_tributario_no_petrolero_al_pib": ELASTICIDAD_RECAUDO_NO_PETROLERO_PIB_COLOMBIA,
        "pesos_de_mejora_en_meta_primaria_por_peso_de_recaudo_ciclico":
            TRASLADO_RECAUDO_CICLICO_A_META_PRIMARIA_COLOMBIA,
        "coeficientes_pendientes_de_estimacion": [
            c for c in ("rho_D", "rho_PIB", "rho_oil") if c not in COEFICIENTES_ADOPTADOS_COLOMBIA
        ],
        "condiciones": [
            "Piso vinculante, mismo margen de escape y mismos ajustes del balance estructural.",
            "Un punto adicional de deuda neta anual representa un punto de deuda total anualizada de COFFEE.",
            "Se mantiene la referencia de deuda de COFFEE y se compara con el mismo déficit rezagado.",
        ],
    }


def referencia_respuesta_pib_2027(deficit_referencia_sobre_pib):
    """Equivalencia local con la composición anual aplicada a un trimestre representativo."""
    contemporaneo = float(RECAUDO_NO_PETROLERO_SOBRE_PIB_2027 * PARTICIPACION_HISTORICA_NO_CUOTAS)
    cuotas = float(RECAUDO_NO_PETROLERO_SOBRE_PIB_2027 * (1 - PARTICIPACION_HISTORICA_NO_CUOTAS))
    deficit_referencia = float(deficit_referencia_sobre_pib)
    rho_pib = rho_pib_por_traslado_en_pesos(deficit_referencia_sobre_pib=deficit_referencia,
                                           recaudo_contemporaneo_sobre_pib=contemporaneo)
    # PIB de referencia de un peso. Solo cambia la actividad corriente.
    pib_con_brecha = 1.01
    balance_base = -deficit_referencia
    recaudo_con_brecha = recaudo_no_petrolero_con_brecha(contemporaneo, pib_relativo=pib_con_brecha)
    balance_con_brecha = meta_balance_primario_con_recaudo_ciclico(
        balance_base, recaudo_ciclico=recaudo_con_brecha - contemporaneo)
    return {
        "recaudo_no_petrolero_sobre_pib_anual_2027_carf_junio": float(RECAUDO_NO_PETROLERO_SOBRE_PIB_2027),
        "fraccion_no_cuotas_en_recaudo_no_petrolero_promedio_1986_2025": float(PARTICIPACION_HISTORICA_NO_CUOTAS),
        "recaudo_contemporaneo_sobre_pib_referencia": contemporaneo,
        "recaudo_cuotas_sobre_pib_referencia": cuotas,
        "deficit_primario_estacionario_sobre_pib_del_articulo": deficit_referencia,
        "rho_PIB_contemporaneo_local_condicional": rho_pib,
        "mejora_exacta_balance_pp_del_pib_corriente_con_brecha_de_uno_pct":
            100 * (balance_con_brecha / pib_con_brecha - balance_base),
        "supuesto": "Las ponderaciones anuales aproximan un trimestre representativo. Se mantienen fijos los precios, las tarifas, los demás flujos en pesos y la actividad del año anterior que determina las cuotas.",
        "alcance": "Referencia para la calibración colombiana. La composición efectiva del recaudo puede variar según el trimestre.",
        "fuentes": {
            "recaudo_no_petrolero_2027_cuadro_5": "https://www.carf.gov.co/documents/279032/1189251/Documento%2Bt%C3%A9cnico%2BCARF%2BMFMP%2B2026.pdf/e497a1b3-ed46-6e77-5381-62ad8c1a5c0d?download=true&t=1782477299092&version=2.0",
            "peso_no_cuotas_nota_16": "https://www.carf.gov.co/documents/d/guest/documento-tecnico-elasticidades-2026?download=true#page=16",
            "deficit_seccion_3": "https://repositorio.banrep.gov.co/server/api/core/bitstreams/55a2ff84-61be-4a3e-ad3d-7421b7dff87c/content#page=21",
        },
    }


def escribir_reparto():
    cierre = json.loads((CARPETA / "estado_2026t4.json").read_text(encoding="utf-8"),
                        parse_float=Decimal)
    deuda_2026 = cierre["gnc_anual_proyeccion_carf_sin_ley"]["deuda_neta_cierre_pct_pib_anual"]
    por_margen = (DESVIO_AUTORIZADO_2026 - DESVIO_AUTORIZADO_2027) / 4
    por_deuda = (piso_ordinario_bpne(deuda_2026) - piso_ordinario_bpne(DEUDA_NETA_CIERRE_2025)) / 4
    por_trimestre = por_margen + por_deuda

    with (CARPETA / "ajuste_uniforme_2027.csv").open("w", encoding="utf-8", newline="") as archivo:
        tabla = csv.writer(archivo, lineterminator="\n")
        tabla.writerow(("trimestre", "por_menor_desvio_pp_pib_anual_2027", "por_deuda_pp_pib_anual_2027",
                        "aporte_total_pp_pib_anual_2027", "aporte_total_acumulado_pp_pib_anual_2027"))
        for trimestre in range(1, 5):
            tabla.writerow((f"2027-T{trimestre}", por_margen, por_deuda, por_trimestre, trimestre * por_trimestre))

    referencias = cierre["insumos_regla_48"]["referencias_estacionarias_del_articulo_redondeadas"]
    calibracion = equivalencia_deuda(deuda_2026, referencias["deuda_sobre_PIB_anual"])
    calibracion["referencia_anual_para_la_respuesta_trimestral_al_pib"] = referencia_respuesta_pib_2027(referencias["DP"])
    calibracion["coeficientes_pendientes_de_estimacion"] = [
        c for c in calibracion["coeficientes_pendientes_de_estimacion"] if c != "rho_PIB"
    ]
    (CARPETA / "calibracion_parcial_regla_48.json").write_text(
        json.dumps(calibracion, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


if __name__ == "__main__":
    escribir_reparto()
