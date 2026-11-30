"""Extrae las ediciones oficiales disponibles el 30 de noviembre de 2026."""
import argparse
import calendar
import csv
import hashlib
import json
from collections import defaultdict
from datetime import date, datetime, timedelta
from io import BytesIO
from pathlib import Path
from statistics import mean
from zipfile import ZipFile

from openpyxl import load_workbook

ROOT = Path(__file__).resolve().parents[1]
SALIDA = ROOT / "outputs/coffee_original_2026t4/fuentes_20261130"
MESES = "enero febrero marzo abril mayo junio julio agosto septiembre octubre noviembre diciembre".split()
ROMANOS = {"I": 1, "II": 2, "III": 3, "IV": 4}


def tabla_trimestral(hoja, fila_anio, fila_trimestre, fila_dato, codigo):
    filas = list(hoja.values)
    assert filas[fila_dato - 1][0].strip() == codigo
    valores = {}
    for j, trimestre in enumerate(filas[fila_trimestre - 1]):
        if trimestre not in ROMANOS:
            continue
        if trimestre == "I":
            anio = int(str(filas[fila_anio - 1][j])[:4])
        clave = (anio, ROMANOS[trimestre])
        assert clave not in valores
        valores[clave] = float(filas[fila_dato - 1][j])
    return valores


def guardar(nombre, cabecera, filas):
    with (SALIDA / nombre).open("w", encoding="utf-8", newline="") as archivo:
        tabla = csv.writer(archivo, lineterminator="\n")
        tabla.writerow(cabecera)
        tabla.writerows(filas)


def extraer(carpeta):
    catalogo = json.loads((SALIDA / "catalogo.json").read_text(encoding="utf-8"))
    huellas = {v["archivo"]: v["sha256_descarga"] for v in catalogo["anexos"]}
    for nombre in ("fbcf.xlsx", "pib_nom.xlsx", "iva_dian_20261130.zip", "iva_exportaciones.xlsx", "trm.data"):
        if hashlib.sha256((carpeta / nombre).read_bytes()).hexdigest() != huellas[nombre]:
            raise ValueError(f"Edición distinta al corte del 30 de noviembre: {nombre}")

    dane = load_workbook(carpeta / "fbcf.xlsx", read_only=True, data_only=True)
    iva = tabla_trimestral(dane["S131 - GOBIERNO CENTRAL"], 11, 12, 42, "D211")
    assert iva == tabla_trimestral(dane["S13 - GOBIERNO"], 11, 12, 42, "D211")
    pib = load_workbook(carpeta / "pib_nom.xlsx", read_only=True, data_only=True)
    importaciones = tabla_trimestral(pib["Cuadro 1"], 10, 11, 20, "P.7")

    with ZipFile(carpeta / "iva_dian_20261130.zip") as z:
        dian = load_workbook(BytesIO(z.read(z.namelist()[0])), read_only=True, data_only=True).active
    filas = list(dian.values)
    cabecera = filas[8]
    assert "IVA interno" in cabecera[6] and "IVA Externo" in cabecera[29] and "Consumo" in cabecera[14]
    cobros = defaultdict(list)
    meses_vistos = set()
    for r in filas[9:]:
        if not isinstance(r[0], int) or r[0] < 2016 or str(r[1]).lower() not in MESES:
            continue
        mes = MESES.index(r[1].lower()) + 1
        assert (r[0], mes) not in meses_vistos
        meses_vistos.add((r[0], mes))
        assert abs(r[6] - r[7] - r[8]) < 0.01 and abs(r[27] - r[28] - r[29]) < 0.01
        cobros[r[0], (mes - 1) // 3 + 1].append((r[6], r[29], r[14]))
    assert max(cobros) == (2026, 3) and max(iva) == (2026, 2) and len(cobros) == 43
    trimestrales = []
    for (anio, t), meses in sorted(cobros.items()):
        assert len(meses) == 3
        # DIAN publica millones, el DANE publica miles de millones de COP.
        totales = [round(sum(x)/1000, 8) for x in zip(*meses)]
        trimestrales.append([f"{anio}-T{t}", iva.get((anio, t), ""), *totales, round(importaciones[anio, t], 8)])
    guardar("tributos_e_importaciones.csv",
            ["periodo", "dane_d211", "dian_iva_interno_bruto", "dian_iva_externo_bruto",
             "dian_impuesto_consumo_bruto", "dane_importaciones"], trimestrales)

    trm = {}
    for f in json.loads((carpeta / "trm.data").read_bytes()):
        dia = date.fromisoformat(f["vigenciadesde"][:10])
        fin = date.fromisoformat(f["vigenciahasta"][:10])
        while dia <= fin:
            assert dia not in trm
            trm[dia] = float(f["valor"])
            dia += timedelta(days=1)
    exp = load_workbook(carpeta / "iva_exportaciones.xlsx", read_only=True, data_only=True).active
    filas = list(exp.values)
    assert "Petróleo y sus derivados" in filas[11][8] and "Dólares FOB" in filas[12][8]
    petroleo = []
    for f in filas:
        dia = f[0]
        if isinstance(dia, datetime) and dia.year == 2026:
            dias = calendar.monthrange(2026, dia.month)[1]
            cambio = mean(trm[date(2026, dia.month, d)] for d in range(1, dias + 1))
            petroleo.append([dia.strftime("%Y-%m"), round(f[8], 6), round(cambio, 8)])
    assert [r[0] for r in petroleo] == [f"2026-{m:02d}" for m in range(1, 10)]
    guardar("exportaciones_petroleras_trm.csv",
            ["mes", "petroleo_y_derivados_miles_usd_fob", "trm_media_calendario_cop_usd"], petroleo)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("carpeta", type=Path, help="directorio con las cinco descargas del catálogo")
    extraer(parser.parse_args().carpeta)
