"""Archive the public observations needed to complete the inherited state, with a 30-Nov-2026 cutoff."""
import argparse
import calendar
import csv
import hashlib
import json
from datetime import date, timedelta
from pathlib import Path
from statistics import mean
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from openpyxl import load_workbook

from estimar_capital_2026t4 import FUENTES, guardar_json


TRM = "https://www.datos.gov.co/resource/32sa-8pi3.json?" + urlencode({
    "$where": "vigenciahasta >= '2016-12-30' AND vigenciadesde <= '2019-12-31'",
    "$order": "vigenciadesde", "$limit": 3000})
URLS = {
    "geih_sa.xlsx": "https://www.dane.gov.co/files/operaciones/GEIH/anex-GEIH-Desestacionalizado-oct2026.xlsx",
    "horas_ilo_m.csv": "https://rplumber.ilo.org/data/indicator/?id=HOW_TEMP_SEX_ECO_NB_M",
    "ingreso_hora_ilo.csv": "https://rplumber.ilo.org/data/indicator/?id=EAR_EHRA_SEX_NB_M",
    "cpiusa.json": "https://api.bls.gov/publicAPI/v2/timeseries/data/CUUR0000SA0?startyear=2017&endyear=2026",
    "trm_hist.json": TRM,
    "fob.xlsx": "https://www.dane.gov.co/files/operaciones/BCOM/anex-BCOM-Mensual-sep2026.xlsx",
}
for dato in json.loads((FUENTES/"catalogo.json").read_text(encoding="utf-8"))["anexos"]:
    if dato["id"] in {"DANE_CUODE_MAR", "DANE_CUODE_JUN", "DANE_CUODE_SEP", "DANE_CNTSI"}:
        URLS[dato["archivo"]] = dato["url"]

ANIOS = (2017, 2018, 2019, 2022, 2023, 2024, 2025, 2026)
MESES = "Ene Feb Mar Abr May Jun Jul Ago Sep Oct Nov Dic".split()


def extraer(cache):
    cache.mkdir(parents=True, exist_ok=True)
    fuentes = {}
    for archivo, url in URLS.items():
        ruta = cache/archivo
        if not ruta.exists():
            with urlopen(Request(url, headers={"User-Agent": "Mozilla/5.0"}), timeout=90) as r:
                contenido = r.read()
            ruta.write_bytes(contenido)
        fuentes[archivo] = {"url": url, "sha256": hashlib.sha256(ruta.read_bytes()).hexdigest()}

    with (cache/"horas_ilo_m.csv").open(encoding="utf-8-sig", newline="") as f:
        horas = {}
        for r in csv.DictReader(f):
            if (r["ref_area"], r["source"], r["sex"], r["classif1"]) != ("COL", "BA:358", "SEX_T", "ECO_SECTOR_TOTAL"):
                continue
            m = r["time"].replace("M", "-")
            if int(m[:4]) in ANIOS and m <= "2026-09":
                assert m not in horas and r["indicator"] == "HOW_TEMP_SEX_ECO_NB"
                horas[m] = float(r["obs_value"])
    wb = load_workbook(cache/"geih_sa.xlsx", data_only=True, read_only=True)
    filas = list(wb["Total nacional"].values)
    assert "Ocupación (TO)" in filas[14][0]
    ocupacion = {}
    for col, mes in enumerate(filas[12]):
        if mes not in MESES:
            continue
        if filas[11][col] is not None:
            anio = int(filas[11][col])
        m = f"{anio}-{MESES.index(mes)+1:02d}"
        if anio in ANIOS and m <= "2026-10":
            ocupacion[m] = float(filas[14][col])
    wb.close()
    esperado = {f"{a}-{m:02d}" for a in ANIOS for m in range(1, 13)}
    assert set(ocupacion) == {m for m in esperado if m <= "2026-10"}
    assert set(horas) == {m for m in esperado if m <= "2026-09"}
    ingresos_hora = {}
    with (cache/"ingreso_hora_ilo.csv").open(encoding="utf-8-sig", newline="") as f:
        for r in csv.DictReader(f):
            m = r["time"].replace("M", "-")
            if (r["ref_area"],r["source"],r["sex"]) == ("COL","BA:358","SEX_T") and m in horas:
                assert r["indicator"] == "EAR_EHRA_SEX_NB" and m not in ingresos_hora
                ingresos_hora[m] = float(r["obs_value"])
    assert ingresos_hora.keys() == horas.keys()

    series = json.loads((cache/"cpiusa.json").read_text())["Results"]["series"]
    assert len(series) == 1 and series[0]["seriesID"] == "CUUR0000SA0"
    cpi = {f"{r['year']}-{r['period'][1:]}": float(r["value"]) for r in series[0]["data"]
           if int(r["year"]) in (2017, 2018, 2019, 2026) and r["period"] in {f"M{m:02d}" for m in range(1, 13)}
           and f"{r['year']}-{r['period'][1:]}" <= "2026-10"}
    assert len(cpi) == 46
    diarias = {}
    for r in json.loads((cache/"trm_hist.json").read_text()):
        dia, fin = (date.fromisoformat(r[k][:10]) for k in ("vigenciadesde", "vigenciahasta"))
        while dia <= fin:
            if 2017 <= dia.year <= 2019:
                assert dia not in diarias
                diarias[dia] = float(r["valor"])
            dia += timedelta(days=1)
    trm = {f"{a}-{m:02d}": mean(diarias[date(a,m,j)] for j in range(1, calendar.monthrange(a,m)[1]+1))
           for a in (2017,2018,2019) for m in range(1,13)}

    wb = load_workbook(cache/"fbcf.xlsx", data_only=True, read_only=True)
    filas = list(wb["S1 - ECONOMIA INTERNA"].values)
    assert filas[20][0].startswith("CUENTA DE GENERACI") and filas[22][1] == "TOTAL GASTOS" and filas[23][0] == "D1"
    d1 = {}
    for j, q in enumerate(filas[11]):
        if q not in ("I", "II", "III", "IV"):
            continue
        if filas[10][j] is not None:
            anio = int(str(filas[10][j])[:4])
        t = f"{anio}-T{('I','II','III','IV').index(q)+1}"
        if anio in ANIOS and t <= "2026-T2":
            d1[t] = float(filas[23][j])
    wb.close()
    assert len(d1) == 30

    wb = load_workbook(cache/"fob.xlsx", data_only=True, read_only=True)
    filas = list(wb["Balanza mensual"].values)
    assert filas[8][2] == "Importaciones" and "FOB" in filas[7][1]
    fob = {r[0].month: r[2] for r in filas if isinstance(r[0], date) and r[0].year == 2026 and r[0].month <= 9}
    wb.close()
    comercio, previo = {}, 0.
    for q, archivo in enumerate(("cuode_mar.xlsx","cuode_jun.xlsx","cuode.xlsx"), 1):
        wb = load_workbook(cache/archivo, data_only=True, read_only=True)
        sh = wb["CUODE"]
        assert sh["A10"].value == "Total importaciones" and str(sh["BD9"].value).startswith("2026")
        acumulado = sh["BD10"].value
        comercio[f"2026-T{q}"] = {"fob_millones_usd": sum(fob[m] for m in range(3*q-2,3*q+1)),
                                  "cif_millones_usd": acumulado-previo}
        previo = acumulado
        wb.close()
    return {"corte": "2026-11-30", "fecha_de_consulta_de_la_revision": "2026-12-01", "fuentes": fuentes,
            "ocupacion_sa_pct": dict(sorted(ocupacion.items())), "horas_semanales_por_ocupado": dict(sorted(horas.items())),
            "ingreso_medio_hora_asalariados_cop": dict(sorted(ingresos_hora.items())),
            "remuneracion_asalariados_gasto_s1_mm_cop": d1, "ipc_eeuu_1982_84_100": dict(sorted(cpi.items())),
            "trm_media_mes_cop_usd": trm, "importaciones_totales": comercio,
            "canasta_venta_crudo_ecopetrol_usd_barril": {
                "2026-T1": {"precio": 68.2, "fuente_tabla_3": "https://files.ecopetrol.com.co/web/esp/inversionista/reporte-1t-2026.pdf#page=5"},
                "2026-T2": {"precio": 90.1, "fuente_tabla_3": "https://files.ecopetrol.com.co/web/esp/inversionista/reporte-2t-2026.pdf#page=5"},
                "2026-T3": {"precio": 82.2, "fuente_tabla_3": "https://files.ecopetrol.com.co/web/esp/inversionista/reporte-3t2026/reporte-3t-2026.pdf#page=5"}}}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cache", type=Path)
    args = parser.parse_args()
    guardar_json(FUENTES/"series_estados_heredados.json", extraer(args.cache))
