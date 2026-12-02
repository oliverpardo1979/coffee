"""Measure S13 expenditure and solve conditional steady states of the primary-balance model."""
import argparse
import csv
import hashlib
import json
from dataclasses import fields
from pathlib import Path

import numpy as np
from scipy.optimize import least_squares

from resolver_equilibrio_largo_plazo import CARPETA, insumos
from coffee_long_run_equilibrium import comprobar_infinita
from coffee_primary_balance import ProgramaFiscal


FUENTES = CARPETA / "fuentes_20261130"
CONSUMO = FUENTES / "consumo_publico_dane.csv"
REFERENCIA = CARPETA / "inversion_residual" / "referencia.npz"


def leer_csv(archivo):
    with archivo.open(encoding="utf-8-sig", newline="") as entrada:
        return {r["periodo"]: r for r in csv.DictReader(entrada)}


def extraer_consumo(archivo, ficha):
    import openpyxl

    if hashlib.sha256(archivo.read_bytes()).hexdigest() != ficha["sha256_descarga"]:
        raise ValueError("El anexo del PIB no corresponde a la edición 2026-T3")
    libro = openpyxl.load_workbook(archivo, data_only=True, read_only=True)
    try:
        filas = list(libro["Cuadro 1"].iter_rows(max_row=21, values_only=True))
    finally:
        libro.close()
    if filas[15][1].strip() != "Gasto de consumo final del gobierno general" or filas[20][0] != "B.1b":
        raise ValueError("Cambió la definición o la posición de las series del DANE")
    pib = leer_csv(FUENTES / "panel_fiscal_pib.csv")
    trimestres = {"I": 1, "II": 2, "III": 3, "IV": 4}
    datos = []
    for col in range(2, len(filas[10])):
        if filas[9][col] is not None:
            anio = int(str(filas[9][col])[:4])
        t = f"{anio}-T{trimestres[filas[10][col]]}"
        np.testing.assert_allclose(filas[20][col], float(pib[t]["pib_nominal_original_mm_cop"]), rtol=0, atol=1e-5)
        datos.append((t, filas[15][col]))
    if len(datos) != len(pib) or {t for t, _ in datos} != set(pib):
        raise ValueError("Fechas incompatibles entre el PIB y el consumo")
    with CONSUMO.open("w", encoding="utf-8", newline="") as salida:
        tabla = csv.writer(salida, lineterminator="\n")
        tabla.writerow(["periodo", "consumo_gobierno_general_nominal_mm_cop"])
        tabla.writerows(datos)


def evidencia():
    pib = {t: float(r["pib_nominal_original_mm_cop"]) for t, r in leer_csv(FUENTES / "panel_fiscal_pib.csv").items()}
    consumo = {t: float(r["consumo_gobierno_general_nominal_mm_cop"]) for t, r in leer_csv(CONSUMO).items()}
    # The existing archived investment panel is in trillions of COP; GDP and consumption are in billions.
    inversion = {t: 1000 * float(r["fbcf_nom_cntsi_s13"]) for t, r in leer_csv(FUENTES / "inversion_para_capital.csv").items()
                 if r["fbcf_nom_cntsi_s13"]}
    if set(pib) != set(consumo) or max(consumo) != "2026-T3" or max(inversion) != "2026-T2":
        raise ValueError("Revise los periodos y las ediciones de las series")
    ventanas = {}
    for desde, hasta, n in [
        ("2017-T1", "2019-T4", 12), ("2022-T1", "2025-T4", 16), ("2024-T1", "2024-T4", 4),
        ("2025-T1", "2025-T4", 4), ("2025-T3", "2026-T2", 4), ("2025-T4", "2026-T3", 4),
    ]:
        fechas = sorted(t for t in pib if desde <= t <= hasta)
        if len(fechas) != n:
            raise ValueError(f"Faltan trimestres en {desde} a {hasta}")
        producto = sum(pib[t] for t in fechas)
        cuota_inversion = None
        if all(t in inversion for t in fechas):
            cuota_inversion = 100 * sum(inversion[t] for t in fechas) / producto
        elif hasta <= max(inversion):
            raise ValueError("Falta inversión pública en un período publicado")
        ventanas[f"{desde} a {hasta}"] = dict(trimestres=n, consumo_pct_pib=100 * sum(consumo[t] for t in fechas) / producto,
                                               inversion_pct_pib=cuota_inversion)
    return ventanas


def medir(modelo, x, programa):
    d = modelo.unpack(x)
    v = modelo.derive(d, d, oil_factor=programa.dotacion_petrolera_relativa)
    # The GDP used in equation 48 excludes the selective consumption tax.
    pib = d["y"] + modelo.s["tau_c"] * v["c"]
    return d, v, pib, v["pdF"] * modelo.s["cg"] / pib, v["pdF"] * d["ig"] / pib


def documentar_fijo(modelo, x, programa):
    d, v, pib, consumo, inversion = medir(modelo, x, programa)
    heredado = {k: d[k] for k in modelo.estados_heredados}
    # Audit a constant allocation from its own state, including independent continuation and transversality.
    _, _, controles, prueba = comprobar_infinita(modelo, heredado, programa.por_trimestre(16), np.tile(x, (16, 1)))
    if len(controles["residuos_por_ecuacion"]) != 41:
        raise ValueError("No se verificaron las 41 ecuaciones de la aplicación")
    return dict(consumo_pct_pib=float(100 * consumo), inversion_pct_pib=float(100 * inversion),
                tarifa_efectiva_iva_pct=float(100 * d["tau_vat"]), ingresos_pct_pib=float(100 * v["rec"] / pib),
                balance_primario_pct_pib=float(-100 * v["dp"] / pib), nivel_consumo_publico=float(modelo.s["cg"]),
                nivel_precios_relativo=float(d["ipc_relativo"]), transferencias_directas_pct_pib=float(100 * modelo.s["tl"] / pib),
                ecuaciones=len(controles["residuos_por_ecuacion"]), residuo_maximo=float(max(controles["residuos_por_ecuacion"].values())),
                residuo_verificacion_independiente=float(prueba["residuo_41_ecuaciones"]),
                factores_descuento_patrimonio=prueba["factores_descuento_patrimonio"])


def alternativas():
    modelo, _, programa, _, _ = insumos()
    modelo.igualdad_balance = True
    modelo.permitir_rebaja_iva = False
    final = ProgramaFiscal(**{f.name: float(getattr(programa, f.name)[-1]) for f in fields(programa)})
    with np.load(REFERENCIA) as archivo:
        if archivo["nombres"].tolist() != list(modelo.names):
            raise ValueError("Variables de la referencia incompatibles")
        ref = (archivo["estacionario"] - modelo.base) / modelo.scales
    indice_iva, indice_ipc = (modelo.index[k] for k in ("tau_vat", "ipc_relativo"))
    consumo_base = modelo.s["cg"]
    casos = {"referencia_publicada": documentar_fijo(modelo, ref, final)}

    def ecuaciones(z, meta_consumo, meta_inversion):
        x = z[:-1]
        modelo.s["cg"] = consumo_base * (1 + z[-1])
        _, _, _, consumo, inversion = medir(modelo, x, final)
        if meta_inversion is None:
            cierre = x[indice_iva] - ref[indice_iva]
        else:
            cierre = (inversion - meta_inversion) / meta_inversion
        return np.r_[modelo.residual(x, x, x, program=final), (consumo - meta_consumo) / meta_consumo,
                     x[indice_ipc] - ref[indice_ipc], cierre]

    z = np.r_[ref, 0.]
    try:
        # Use intermediate consumption shares for numerical continuation only.
        for meta, inversion, nombre in [(0.15, None, None), (0.16, None, None),
                                        (0.17, None, "consumo_17_iva_de_referencia"),
                                        (0.17, 0.02, "consumo_17_inversion_2")]:
            ajuste = least_squares(ecuaciones, z, args=(meta, inversion), jac="cs", ftol=1e-13, xtol=1e-13, gtol=1e-13)
            z = ajuste.x
            error = float(np.max(np.abs(ecuaciones(z, meta, inversion))))
            if not ajuste.success or error > 1e-9 or np.linalg.matrix_rank(ajuste.jac) != len(z):
                raise ValueError("Las condiciones del estado estacionario y sus anclas no concilian")
            if nombre:
                casos[nombre] = documentar_fijo(modelo, z[:-1], final)
    finally:
        modelo.s["cg"] = consumo_base
    return casos


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--anexo-pib", type=Path, help="Regenerar el extracto del anexo nominal DANE 2026-T3")
    args = cli.parse_args()
    fichas = json.loads((FUENTES / "catalogo.json").read_text(encoding="utf-8"))["anexos"]
    insumos_dane = {r["id"]: r for r in fichas if r["id"] in ("DANE_PIB_NOM", "DANE_CNTSI")}
    if args.anexo_pib:
        extraer_consumo(args.anexo_pib, insumos_dane["DANE_PIB_NOM"])
    resultado = dict(
        alcance="Alternativas estacionarias condicionales, sin calcular la transición desde 2027-T1.",
        unidades="Los flujos se expresan en porcentaje del PIB nominal a precios de mercado. El consumo final y la FBCF observados corresponden al gobierno general (S13). En COFFEE se miden las compras para consumo e inversión del gobierno del modelo.",
        observaciones="Cuentas nacionales originales a precios corrientes. Cociente de sumas sobre el mismo conjunto de trimestres. Un nulo indica falta de publicación para la ventana completa.",
        fuentes=[dict(id=r["id"], url=r["url"], sha256=r["sha256_descarga"]) for r in insumos_dane.values()],
        extraccion="PIB por gasto, cuadro 1, filas 16 y 21. CNTSI, hoja S13 - GOBIERNO, fila 167 P51g.",
        ventanas_dane=evidencia(), referencia_npz_sha256=hashlib.sha256(REFERENCIA.read_bytes()).hexdigest(),
        condiciones="En ambos ejercicios se conserva el nivel relativo de precios de largo plazo de la referencia. El primer caso conserva también su IVA terminal. El segundo despeja la tarifa constante compatible con ambas participaciones. La regla fiscal y la secuencia de instrumentos son las de la referencia. La tarifa heredada a la apertura de 2027 sigue en 5,71 %.",
        estados_estacionarios=alternativas(),
    )
    destino = CARPETA / "inversion_residual" / "calibracion_gasto_largo_plazo.json"
    destino.write_bytes((json.dumps(resultado, indent=2, ensure_ascii=False, allow_nan=False) + "\n").encode("utf-8"))


if __name__ == "__main__":
    main()
