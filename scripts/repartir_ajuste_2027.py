"""Distribuye el cambio del piso anual del BPNE en aportes trimestrales iguales."""
import csv
import json
import sys
from decimal import Decimal
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "replication"))
from regla_fiscal_48 import COEFICIENTES_ADOPTADOS_COLOMBIA, ELASTICIDAD_RECAUDO_NO_PETROLERO_PIB_COLOMBIA

CARPETA = ROOT / "outputs" / "coffee_original_2026t4"
# MFMP 2026, pp. 46 y 49. Cifras en puntos del PIB anual.
DEUDA_NETA_CIERRE_2025 = Decimal("58.6")
DESVIO_AUTORIZADO_2026 = Decimal("2.00")
DESVIO_AUTORIZADO_2027 = Decimal("0.80")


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
        "coeficientes_pendientes_de_estimacion": [
            c for c in ("rho_D", "rho_PIB", "rho_oil") if c not in COEFICIENTES_ADOPTADOS_COLOMBIA
        ],
        "condiciones": [
            "Piso vinculante, mismo margen de escape y mismos ajustes del balance estructural.",
            "Un punto adicional de deuda neta anual representa un punto de deuda total anualizada de COFFEE.",
            "Se mantiene la referencia de deuda de COFFEE y se compara con el mismo déficit rezagado.",
        ],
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
    (CARPETA / "calibracion_parcial_regla_48.json").write_text(
        json.dumps(calibracion, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


if __name__ == "__main__":
    escribir_reparto()
