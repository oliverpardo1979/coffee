"""Extract the ICSD opening stocks and DANE quarterly inputs for the 2026 capital estimates."""
import argparse
import csv
import hashlib
import io
import json
import urllib.request
from pathlib import Path
from xml.etree import ElementTree

from openpyxl import load_workbook


FUENTES = Path(__file__).resolve().parents[1] / "outputs/coffee_original_2026t4/fuentes_20261130"
TRIMESTRES = ("I", "II", "III", "IV")
INDICADORES = (
    "CAPSTCK_PS_Q_POGDP_PT", "CAPSTCK_S13_Q_POGDP_PT", "B1GQ_Q_PU_RY2017",
    "CAPSTCK_PS_Q_PU_RY2017", "P51G_PS_Q_PU_RY2017",
    "CAPSTCK_S13_Q_PU_RY2017", "P51G_S13_Q_PU_RY2017",
)


def obtener(carpeta, fuente):
    ruta = carpeta / fuente["archivo"]
    if not ruta.exists():
        req = urllib.request.Request(fuente["url"], headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=60) as respuesta:
            ruta.write_bytes(respuesta.read())
    return ruta


def columna_trimestral(filas, anios, trimestres, codigo, valores):
    salida = {}
    for j, trimestre in enumerate(filas[trimestres]):
        if trimestre not in TRIMESTRES:
            continue
        if filas[anios][j] is not None:
            anio = int(str(filas[anios][j]).strip()[:4])
        fecha = (anio, TRIMESTRES.index(trimestre) + 1)
        if fecha in salida or not isinstance(filas[valores][j], (float, int)):
            raise ValueError(f"Revisar {codigo} en {fecha}")
        salida[fecha] = filas[valores][j] / 1000  # Billones COP, 10^12.
    return salida


def gasto(ruta, hoja):
    libro = load_workbook(ruta, read_only=True, data_only=True)
    filas = list(libro[hoja].iter_rows(max_row=21, values_only=True))
    libro.close()
    assert filas[17][0] == "P.51" and filas[20][0] == "B.1b"
    return [columna_trimestral(filas, 9, 10, filas[i][0], i) for i in (17, 20)]


def sector(ruta, hoja):
    libro = load_workbook(ruta, read_only=True, data_only=True)
    filas = list(libro[hoja].iter_rows(max_row=167, values_only=True))
    libro.close()
    assert filas[166][0] == "P51g"
    return columna_trimestral(filas, 10, 11, "P51g", 166)


def ipc_mensual(ruta):
    libro = load_workbook(ruta, read_only=True, data_only=True)
    filas = list(libro["IndicesIPC"].iter_rows(max_row=21, values_only=True))
    libro.close()
    meses = ("enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto",
             "septiembre", "octubre", "noviembre", "diciembre")
    assert tuple(str(f[0]).strip().lower() for f in filas[9:21]) == meses
    datos = []
    for col, anio in enumerate(filas[8]):
        if isinstance(anio, int) and 2017 <= anio <= 2026:
            for mes in range(1, 13):
                valor = filas[8 + mes][col]
                if (anio, mes) <= (2026, 10):
                    assert isinstance(valor, (int, float)) and valor > 0
                    datos.append((f"{anio}-{mes:02d}", valor))
                else:
                    assert valor is None
    assert len(datos) == 118 and dict(datos)["2018-12"] == 100
    return datos


def escribir(archivo, encabezado, filas, sha256=None):
    salida = io.StringIO(newline="")
    escritor = csv.writer(salida, lineterminator="\n")
    escritor.writerow(encabezado)
    escritor.writerows(filas)
    contenido = salida.getvalue().encode("utf-8")
    if sha256 and hashlib.sha256(contenido).hexdigest() != sha256:
        raise ValueError(f"La fuente revisó los valores de {archivo}")
    (FUENTES / archivo).write_bytes(contenido)


def extraer(carpeta):
    catalogo = json.loads((FUENTES / "catalogo.json").read_text(encoding="utf-8"))
    fuentes = {f["id"]: f for f in catalogo["anexos"]}
    rutas = {}
    for nombre in ("DANE_PIB_REAL", "DANE_PIB_NOM", "DANE_CNTSI", "IMF_ICSD_HIST", "DANE_IPC_INDICES"):
        fuente = fuentes[nombre]
        ruta = obtener(carpeta, fuente)
        # SDMX regenerates the envelope timestamp. Validate its data below.
        if nombre != "IMF_ICSD_HIST" and hashlib.sha256(ruta.read_bytes()).hexdigest() != fuente["sha256_descarga"]:
            raise ValueError(f"El anexo de {nombre} cambió de versión")
        rutas[nombre] = ruta
    escribir("ipc_nacional_mensual.csv", ("mes", "ipc_nacional_dic2018_100"), ipc_mensual(rutas["DANE_IPC_INDICES"]))
    io, y = gasto(rutas["DANE_PIB_REAL"], "Cuadro 1")
    isa, _ = gasto(rutas["DANE_PIB_REAL"], "Cuadro 2")
    nominal, _ = gasto(rutas["DANE_PIB_NOM"], "Cuadro 1")
    total, gob = (sector(rutas["DANE_CNTSI"], hoja) for hoja in ("S1 - ECONOMIA INTERNA", "S13 - GOBIERNO"))
    fechas = sorted(t for t in io if (2016, 1) <= t <= (2026, 3))
    assert len(fechas) == 43 and set(total) == set(gob) and max(total) == (2026, 2)
    columnas = ("pib_real_original", "fbcf_real_original", "fbcf_real_sa", "fbcf_nom_original",
                "fbcf_nom_cntsi_s1", "fbcf_nom_cntsi_s13")
    escribir("inversion_para_capital.csv", ("periodo", *columnas),
             ((f"{a}-T{q}", *(format(s[a, q], ".12f") if (a, q) in s else ""
                                for s in (y, io, isa, nominal, total, gob))) for a, q in fechas))
    raiz = ElementTree.parse(rutas["IMF_ICSD_HIST"]).getroot()
    valores = {(int(obs.get("TIME_PERIOD")), serie.get("INDICATOR")): obs.get("OBS_VALUE")
               for serie in raiz.findall(".//{*}Series") if serie.get("INDICATOR") in INDICADORES
               for obs in serie.findall("{*}Obs")}
    assert len(valores) == 5 * len(INDICADORES)
    escribir("capital_icsd_2015_2019.csv", ("anio", *INDICADORES),
             ((a, *(valores[a, k] for k in INDICADORES)) for a in range(2015, 2020)),
             fuentes["IMF_ICSD_HIST"]["sha256_extracto"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("carpeta", type=Path, help="Caché de anexos oficiales")
    cache = parser.parse_args().carpeta
    cache.mkdir(parents=True, exist_ok=True)
    extraer(cache)
