"""Distribuye el cambio del piso anual del BPNE en aportes trimestrales iguales."""
import csv
import json
from decimal import Decimal
from pathlib import Path


CARPETA = Path(__file__).resolve().parents[1] / "outputs" / "coffee_original_2026t4"
# MFMP 2026, pp. 46 y 49. Cifras en puntos del PIB anual.
DEUDA_NETA_CIERRE_2025 = Decimal("58.6")
DESVIO_AUTORIZADO_2026 = Decimal("2.00")
DESVIO_AUTORIZADO_2027 = Decimal("0.80")


def piso_ordinario_bpne(deuda_neta_previa):
    """Piso anual en puntos del PIB, artículo 5 de la Ley 1473 de 2011."""
    if deuda_neta_previa > 70:
        return Decimal("1.8")
    return Decimal("0.2") + Decimal("0.1") * (deuda_neta_previa - 55)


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


if __name__ == "__main__":
    escribir_reparto()
