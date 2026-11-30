"""Reproducir las series públicas del registro de 2026-T4, con corte 2026-11-30."""
import argparse
import calendar
import csv
import io
import json
import math
import sys
import tempfile
import urllib.request
import xml.etree.ElementTree as ET
from collections import defaultdict
from datetime import date, timedelta
from pathlib import Path
from statistics import mean

from openpyxl import load_workbook


BASE = Path(__file__).resolve().parents[1] / "outputs" / "coffee_original_2026t4" / "fuentes_20261130"
CAMPOS = ("punto", "serie", "periodo", "desde", "hasta", "valor", "unidad", "fuente", "observaciones_base")


def cargar_fuentes(carpeta, anexos):
    for fuente in anexos:
        ruta = carpeta / fuente["archivo"]
        if not ruta.exists():
            solicitud = urllib.request.Request(fuente["url"], headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(solicitud, timeout=45) as respuesta:
                ruta.write_bytes(respuesta.read())
        yield fuente["id"], ruta


def leer_sdmx(ruta):
    raiz = ET.parse(ruta).getroot()
    return [(s.attrib, x.attrib) for s in raiz.findall(".//{*}Series") for x in s.findall("{*}Obs")]


def serie_pib(ruta, hoja):
    libro = load_workbook(ruta, read_only=True, data_only=True)
    datos = list(libro[hoja].iter_rows(max_row=21, values_only=True))
    libro.close()
    assert datos[20][1] == "Producto Interno Bruto"
    serie = {}
    for j in range(2, len(datos[20])):
        if datos[9][j] is not None:
            anio = int(str(datos[9][j])[:4])
        trimestre = ("I", "II", "III", "IV").index(datos[10][j]) + 1
        serie[anio, trimestre] = datos[20][j]
    return serie


def panel_fiscal(rutas):
    nominal = serie_pib(rutas["DANE_PIB_NOM"], "Cuadro 1")
    real = serie_pib(rutas["DANE_PIB_REAL"], "Cuadro 2")
    libro = load_workbook(rutas["MHCP_GNC"], read_only=True, data_only=True)
    datos = list(libro["Trimestral ($MM)"].values)
    libro.close()
    encabezado = ("periodo", "pib_nominal_original_mm_cop", "pib_real_ajustado_mm_cop_2015", "ingresos_gnc_mm_cop",
                  "ingresos_tributarios_gnc_mm_cop", "gastos_gnc_mm_cop", "intereses_gnc_mm_cop", "prestamo_neto_gnc_mm_cop",
                  "balance_total_gnc_mm_cop", "balance_primario_gnc_mm_cop", "balance_total_pct_pib_trimestral", "balance_primario_pct_pib_trimestral")
    filas = [encabezado]
    for j, fecha in enumerate(datos[5][1:], 1):
        t = fecha.year, fecha.month // 3
        if t < (2005, 1) or t > (2026, 3):
            continue
        y = nominal[t]
        ingresos, tributos, gastos, intereses, prestamo, balance = (datos[i-1][j] for i in (8, 11, 17, 19, 29, 31))
        if abs(ingresos - gastos - prestamo - balance) > .001 or y <= 0:
            raise ValueError(f"Revisar las cuentas del GNC o el PIB en {t}")
        primario = balance + intereses
        valores = (y, real[t], ingresos, tributos, gastos, intereses, prestamo, balance, primario, 100 * balance/y, 100 * primario/y)
        filas.append((f"{t[0]}-T{t[1]}", *(f"{v:.8f}" for v in valores)))
    return filas


def extraer(rutas, boletines):
    filas = []

    def guardar(punto, serie, periodo, desde, hasta, valor, unidad, fuente, n=1):
        if not math.isfinite(valor):
            raise ValueError(f"Valor inválido en {serie}, {periodo}")
        filas.append((punto, serie, periodo, desde, hasta, f"{valor:.8f}".rstrip("0").rstrip("."),
                      unidad, fuente, n))

    capital = {"CAPSTCK_PS_Q_POGDP_PT": (11, "capital_privado_fmi"),
               "CAPSTCK_S13_Q_POGDP_PT": (12, "capital_gobierno_general_fmi")}
    for s, x in leer_sdmx(rutas["IMF_ICSD"]):
        if s["INDICATOR"] in capital and x["TIME_PERIOD"] == "2019":
            punto, serie = capital[s["INDICATOR"]]
            guardar(punto, serie, "2019", "", "2019-12-31", float(x["OBS_VALUE"]), "% PIB a precios constantes", "IMF_ICSD")

    codigos = {"P_F3_S1Z_MV": "titulos_de_deuda_cartera_otros_sectores",
               "O_F4_S1Z_NV": "prestamos_otros_sectores", "IIP": "pii_nacional_total"}
    lado = {"A_P": "activos", "L_P": "pasivos"}
    for s, x in leer_sdmx(rutas["IMF_PII"]):
        if s["INDICATOR"] in codigos and s["BOP_ACCOUNTING_ENTRY"] in lado and s["UNIT"] == "USD" and x["TIME_PERIOD"] == "2026-Q2":
            serie = codigos[s["INDICATOR"]] + "_" + lado[s["BOP_ACCOUNTING_ENTRY"]]
            guardar(13, serie, "2026-T2", "", "2026-06-30", float(x["OBS_VALUE"]) / 1e6, "millones USD", "IMF_PII")

    libro = load_workbook(rutas["DANE_CNTSI"], read_only=True, data_only=True)
    fbcf = {}
    for sector, hoja in (("S1", "S1 - ECONOMIA INTERNA"), ("S13", "S13 - GOBIERNO")):
        datos = list(libro[hoja].values)
        valores = next(fila for fila in datos if fila[0] == "P51g")
        for j in range(3, len(valores)):
            if datos[10][j] is not None:
                anio = int(str(datos[10][j])[:4])
            if valores[j] is not None and anio >= 2020 and datos[11][j] in ("I", "II", "III", "IV"):
                trimestre = ("I", "II", "III", "IV").index(datos[11][j]) + 1
                fbcf[sector, anio, trimestre] = valores[j]
    libro.close()
    for sector, anio, tri in sorted(fbcf):
        if sector == "S1":
            mes = 3 * tri
            desde = date(anio, mes - 2, 1)
            hasta = date(anio, mes, calendar.monthrange(anio, mes)[1])
            total, gobierno = fbcf[sector, anio, tri], fbcf["S13", anio, tri]
            for punto, serie, valor in [(14, "fbcf_economia", total), (12, "fbcf_gobierno_general", gobierno),
                                       (14, "fbcf_fuera_gobierno_general", total - gobierno)]:
                n = 2 if serie == "fbcf_fuera_gobierno_general" else 1
                guardar(punto, serie, f"{anio}-T{tri}", desde, hasta, valor, "miles de millones COP corrientes", "DANE_CNTSI", n)

    acumulado_previo = 0
    fuente_previa = ""
    for tri, fuente in enumerate(("DANE_CUODE_MAR", "DANE_CUODE_JUN", "DANE_CUODE_SEP"), 1):
        libro = load_workbook(rutas[fuente], read_only=True, data_only=True)
        hoja = libro["CUODE"]
        assert hoja["BD9"].value.startswith("2026") and "intermedios" in hoja["A14"].value
        acumulado = hoja["BD14"].value
        mes = 3 * tri
        guardar(14, "importaciones_materias_primas_e_intermedios", f"2026-T{tri}", date(2026, mes-2, 1),
                date(2026, mes, calendar.monthrange(2026, mes)[1]), acumulado-acumulado_previo,
                "millones USD CIF corrientes", "+".join(filter(None, (fuente_previa, fuente))), 2 if fuente_previa else 1)
        acumulado_previo, fuente_previa = acumulado, fuente
        libro.close()

    libro = load_workbook(rutas["DANE_EMMET"], read_only=True, data_only=True)
    hoja = next(s for s in libro if s.title.startswith("2. Var Anual_"))
    assert hoja["A14"].value == "Total Industria" and "Sueldos" in hoja["J11"].value
    guardar(15, "sueldos_total_industria_variacion_anual", "2026-09", "2025-09-30", "2026-09-30",
            hoja["J14"].value, "% interanual", "DANE_EMMET")
    libro.close()

    libro = load_workbook(rutas["ANH"], read_only=True, data_only=True)
    filas_crudo = list(libro["Campos bpdc"].values)
    total_crudo = next(r for r in filas_crudo if r[0] == "Total General")
    campos = [r for r in filas_crudo[11:] if r[3] and r[4]]
    produccion = {}
    for mes, volumen in enumerate(total_crudo[5:14], 1):
        if abs(sum(r[mes+4] or 0 for r in campos) - volumen) > 0.05:
            raise ValueError(f"Suma de campos de la ANH, mes {mes}")
        produccion[mes] = volumen
        guardar(16, "produccion_fiscalizada_crudo", f"2026-{mes:02}", date(2026, mes, 1),
                date(2026, mes, calendar.monthrange(2026, mes)[1]), volumen, "barriles por dia calendario", "ANH")
    libro.close()

    trm = {}
    for fila in json.loads(rutas["SFC_TRM"].read_bytes()):
        dia = date.fromisoformat(fila["vigenciadesde"][:10])
        fin = date.fromisoformat(fila["vigenciahasta"][:10])
        while dia <= min(fin, date(2026, 11, 30)):
            if dia in trm:
                raise ValueError(f"Vigencias superpuestas de TRM en {dia}")
            trm[dia] = float(fila["valor"])
            dia += timedelta(days=1)
    for mes in range(1, 12):
        inicio = date(2026, mes, 1)
        fin = date(2026, mes, calendar.monthrange(2026, mes)[1])
        dias = [trm[date(2026, mes, d)] for d in range(1, fin.day + 1)]
        guardar(10, "trm_fin_mes", inicio.strftime("%Y-%m"), fin, fin, dias[-1], "COP/USD", "SFC_TRM")
        guardar(16, "trm_media_calendario", inicio.strftime("%Y-%m"), inicio, fin, mean(dias), "COP/USD", "SFC_TRM", len(dias))

    precios = defaultdict(dict)
    for r in json.loads(rutas["EIA"].read_bytes())["response"]["data"]:
        dia = date.fromisoformat(r["period"])
        if dia > date(2026, 11, 24):
            continue
        if r["series"] != "RBRTE" or dia in precios[dia.month] or dia not in trm:
            raise ValueError(f"Serie o fecha no válida de Brent/TRM en {dia}")
        precios[dia.month][dia] = float(r["value"])
    for mes, cotizaciones in sorted(precios.items()):
        desde, hasta = min(cotizaciones), max(cotizaciones)
        periodo = desde.strftime("%Y-%m")
        guardar(16, "brent_spot", periodo, desde, hasta, mean(cotizaciones.values()), "USD/barril", "EIA", len(cotizaciones))
        media_cop = mean(v * trm[d] for d, v in cotizaciones.items())
        guardar(16, "brent_en_pesos", periodo, desde, hasta, media_cop, "COP/barril", "EIA+SFC_TRM", len(cotizaciones))
        if mes in produccion:
            barriles = produccion[mes] * calendar.monthrange(2026, mes)[1]
            guardar(16, "valor_produccion_a_brent_aproximado", periodo, date(2026, mes, 1),
                    date(2026, mes, calendar.monthrange(2026, mes)[1]), barriles * media_cop / 1e9,
                    "miles de millones COP corrientes", "ANH+EIA+SFC_TRM", len(cotizaciones))
    for boletin in boletines:
        for observacion in boletin["observaciones"]:
            guardar(**observacion, fuente=boletin["id"])
    claves = [(f[1], f[2]) for f in filas]
    if len(claves) != len(set(claves)):
        raise ValueError("Serie y período duplicados")
    return sorted(filas, key=lambda f: (f[0], f[1], f[2]))


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--cache", type=Path, help="Carpeta con anexos oficiales. Descarga los que falten.")
    cli.add_argument("--salida", type=Path, help="Carpeta para escribir los dos CSV. Por defecto compara con el corte publicado.")
    opciones = cli.parse_args()
    catalogo = json.loads((BASE / "catalogo.json").read_text(encoding="utf-8"))
    with tempfile.TemporaryDirectory() as temporal:
        cache = opciones.cache or Path(temporal)
        cache.mkdir(parents=True, exist_ok=True)
        rutas = dict(cargar_fuentes(cache, catalogo["anexos"]))
        filas = extraer(rutas, catalogo["boletines_transcritos"])
        panel = panel_fiscal(rutas)
    for nombre, tabla in (("observaciones.csv", [CAMPOS, *filas]), ("panel_fiscal_pib.csv", panel)):
        buffer = io.StringIO(newline="")
        csv.writer(buffer, lineterminator="\n").writerows(tabla)
        if opciones.salida:
            opciones.salida.mkdir(exist_ok=True, parents=True)
            (opciones.salida / nombre).write_text(buffer.getvalue(), encoding="utf-8", newline="")
        elif buffer.getvalue() != (BASE / nombre).read_text(encoding="utf-8"):
            sys.exit(f"El archivo {nombre} difiere del corte publicado. Use --salida para comparar la revisión.")
    print(f"{len(filas)} observaciones y {len(panel)-1} trimestres fiscales.")


if __name__ == "__main__":
    main()
