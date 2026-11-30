"""Extrae series del FMI y del Banco de la República para el corte del 30-11-2026."""
import argparse
import csv
import hashlib
import re
from pathlib import Path
from xml.etree import ElementTree

from estimar_deuda_gnc_2026t4 import FUENTES, cuadrar

HUELLAS = {
    "pii": "ad7f98a22c9f5fa71d7e57551a563ba0a4fb99d5afff4ad86599a1140630b4e0",
    "deuda": "9682b503a12e5d949173d7e4ffa9bf63c18c4ae630c47631c2f416d87e40302c",
    "micro": "e3fa928ffb1be151a6b75f8e0a4a1c76b197cfc4914ff1fd1dc96491d25c8e87",
}
SECTORES = ("S122", "S1Z")
INSTRUMENTOS = ("titulos", "prestamos", "depositos")
PII = dict(zip(INSTRUMENTOS, ("P_F3_{}_MV", "O_F4_{}_NV", "O_F2_{}_NV"), strict=True))
MESES = "Ene Feb Mar Abr May Jun Jul Ago Sep Oct Nov Dic".split()
MESES_COMPLETOS = "Enero Febrero Marzo Abril Mayo Junio Julio Agosto Septiembre Octubre Noviembre Diciembre".split()


def escribir(nombre, filas):
    with (FUENTES / nombre).open("w", encoding="utf-8", newline="") as archivo:
        salida = csv.DictWriter(archivo, fieldnames=filas[0], lineterminator="\n")
        salida.writeheader()
        salida.writerows(filas)


def extraer_pii(ruta):
    serie = {}
    for s in ElementTree.parse(ruta).getroot().iter():
        if s.tag.rsplit("}", 1)[-1] != "Series":
            continue
        if (s.get("COUNTRY"), s.get("UNIT"), s.get("FREQUENCY")) != ("COL", "USD", "Q"):
            raise ValueError("Se esperaba una PII trimestral de Colombia en USD")
        clave = s.get("BOP_ACCOUNTING_ENTRY"), s.get("INDICATOR")
        if clave in serie:
            raise ValueError(f"Serie duplicada: {clave}")
        serie[clave] = {o.get("TIME_PERIOD"): float(o.attrib["OBS_VALUE"]) / 1e6 for o in s}
    filas = []
    for periodo in sorted(serie["A_P", "IIP"]):
        if periodo[-1] not in "24":
            continue
        fila = {"periodo": periodo}
        for lado, entrada in (("a", "A_P"), ("p", "L_P")):
            for instrumento, patron in PII.items():
                for sector in SECTORES:
                    indicador = patron.format(sector)
                    if (entrada, indicador) not in serie:
                        if (lado, instrumento, sector) != ("p", "depositos", "S1Z"):
                            raise ValueError(f"Falta {entrada} {indicador}")
                        # El total nacional de depósitos pasivos concilia con S122 en cada fecha.
                        cuadrar(serie[entrada, "O_F2_NV"][periodo], serie[entrada, patron.format("S122")][periodo])
                        valor = 0.
                    else:
                        valor = serie[entrada, indicador][periodo]
                    fila[f"{lado}_{instrumento}_{sector}"] = valor
            fila[f"{lado}_proveedores_S1Z"] = serie[entrada, "O_F81_S1Z"][periodo]
            fila[f"{lado}_vinculadas_pais"] = serie[entrada, "D_FL"][periodo]
            fila[f"{lado}_total_pais"] = serie[entrada, "IIP"][periodo]
        filas.append(fila)
    if filas[-1]["periodo"] != "2026-Q2":
        raise ValueError("Última observación distinta de 2026-T2")
    escribir("posicion_internacional_semestral.csv", filas)


def extraer_deuda(ruta, micro):
    import openpyxl

    libro = openpyxl.load_workbook(ruta, read_only=True, data_only=True)
    tabla = list(libro["Cuadro 2 Saldo Detalle"].values)
    libro.close()
    libro = openpyxl.load_workbook(micro, read_only=True, data_only=True)
    intereses = {}
    for sector, anio, mes, _, _, _, concepto, _, _, _, valor, _, _ in libro["BASE"].values:
        if sector == "Privado" and concepto.lower() == "intereses":
            clave = (anio, MESES_COMPLETOS.index(mes) + 1)
            if clave in intereses:
                raise ValueError(f"Intereses privados duplicados: {clave}")
            intereses[clave] = valor
    libro.close()
    filas, servicio = [], []
    for c, mes in enumerate(tabla[4]):
        if mes not in MESES:
            continue
        if tabla[3][c] is not None:
            anio = int(re.search(r"\d{4}", str(tabla[3][c])).group())
        num = MESES.index(mes) + 1
        if anio < 2012:
            continue
        periodo = f"{anio}-{num:02}"

        def valor(fila):
            v = tabla[fila - 1][c]
            if v is None:
                raise ValueError(f"Falta saldo en fila {fila}, {periodo}")
            return v

        if (2025, 8) <= (anio, num) <= (2026, 8):
            servicio.append({"periodo": periodo, "saldo_privado_largo": valor(54) + valor(77),
                             "intereses_privados_largo": intereses[anio, num]})
        if num not in (6, 8, 12):
            continue
        fila = {"periodo": periodo}
        # Los préstamos con relación de inversión directa (filas 70 y 81) ya están en los totales.
        fila.update(priv_titulos_S122=valor(55), priv_prestamos_S122=valor(53) + valor(56),
                    priv_depositos_S122=valor(52), priv_titulos_S1Z=valor(78),
                    priv_prestamos_S1Z=valor(74) + valor(79) - valor(81), priv_depositos_S1Z=0.,
                    pub_titulos_S122=valor(46), pub_prestamos_S122=valor(41) + valor(47),
                    pub_depositos_S122=0., pub_titulos_S1Z=valor(67),
                    pub_prestamos_S1Z=valor(62) + valor(68) - valor(70), pub_depositos_S1Z=0.,
                    priv_proveedores=valor(75) + valor(80), pub_proveedores=valor(69),
                    priv_vinculadas=valor(81), pub_vinculadas=valor(70))
        for prefijo, sector, total, adicionales in (
                ("priv", "S122", 50, 0), ("pub", "S122", 37, 0),
                ("priv", "S1Z", 72, fila["priv_proveedores"] + fila["priv_vinculadas"] + valor(76)),
                ("pub", "S1Z", 58, fila["pub_proveedores"] + fila["pub_vinculadas"])):
            cuadrar(sum(fila[f"{prefijo}_{i}_{sector}"] for i in INSTRUMENTOS) + adicionales, valor(total))
        filas.append(fila)
    if filas[-1]["periodo"] != "2026-08" or len(servicio) != 13:
        raise ValueError("Fechas del boletín inconsistentes")
    escribir("deuda_externa_por_sector.csv", filas)
    escribir("servicio_externo_privado.csv", servicio)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for nombre in HUELLAS:
        parser.add_argument(nombre, type=Path)
    args = parser.parse_args()
    for nombre, esperado in HUELLAS.items():
        if hashlib.sha256(getattr(args, nombre).read_bytes()).hexdigest() != esperado:
            raise ValueError(f"El archivo {nombre} difiere de la versión documentada")
    extraer_pii(args.pii)
    extraer_deuda(args.deuda, args.micro)
