"""Persistencia descriptiva del déficit primario trimestral del GNC."""
import csv
from pathlib import Path

import numpy as np


PANEL = (Path(__file__).resolve().parents[1] / "outputs" / "coffee_original_2026t4"
         / "fuentes_20261130" / "panel_fiscal_pib.csv")


def leer_panel():
    with PANEL.open(encoding="utf-8-sig", newline="") as archivo:
        filas = [f for f in csv.DictReader(archivo) if "2005-T1" <= f["periodo"] <= "2026-T3"]
    anio = np.array([int(f["periodo"][:4]) for f in filas])
    trimestre = np.array([int(f["periodo"][-1]) for f in filas])
    np.testing.assert_array_equal(4 * anio + trimestre, np.arange(2005 * 4 + 1, 2026 * 4 + 4))
    deficit = -np.array([float(f["balance_primario_pct_pib_trimestral"]) for f in filas]) / 100
    saldo = np.array([float(f["balance_primario_gnc_mm_cop"]) for f in filas])
    pib = np.array([float(f["pib_nominal_original_mm_cop"]) for f in filas])
    np.testing.assert_allclose(deficit, -saldo / pib, rtol=0, atol=1e-9)
    return anio, trimestre, deficit


def estimar(anio, trimestre, deficit, muestra, cortes=()):
    """OLS con interceptos trimestrales e intervalo normal aproximado HAC(4)."""
    periodos = np.flatnonzero(muestra[1:] & muestra[:-1]) + 1
    estacionalidad = np.eye(4)[trimestre[periodos] - 1]
    cambios_de_nivel = [anio[periodos] >= inicio for inicio in cortes]
    x = np.column_stack([estacionalidad, *cambios_de_nivel, deficit[periodos - 1]])
    y = deficit[periodos]
    coeficientes, _, rango, _ = np.linalg.lstsq(x, y, rcond=None)
    if rango != x.shape[1] or len(y) <= rango:
        raise ValueError("La muestra es insuficiente para esta especificación.")

    residuos = y - x @ coeficientes
    # Los ceros mantienen la distancia calendario entre pares al excluir años completos.
    scores = np.zeros((len(deficit), rango))
    scores[periodos] = x * residuos[:, None]
    suma = scores.T @ scores
    for rezago in range(1, 5):
        cruzada = scores[rezago:].T @ scores[:-rezago]
        suma += (1 - rezago / 5) * (cruzada + cruzada.T)
    inversa = np.linalg.inv(x.T @ x)
    cov = (len(y) / (len(y) - rango)) * inversa @ suma @ inversa
    rho = coeficientes[-1]
    margen = 1.96 * np.sqrt(cov[-1, -1])
    return len(y), rho, rho - margen, rho + margen


if __name__ == "__main__":
    anio, trimestre, deficit = leer_panel()
    completa = np.ones(len(anio), dtype=bool)
    muestras = [
        ("Muestra completa", completa, ()),
        ("Desde 2012", anio >= 2012, ()),
        ("Sin 2020 y 2021", (anio < 2020) | (anio > 2021), ()),
        ("Medias por periodo", completa, (2012, 2020, 2022)),
        ("Desde 2022", anio >= 2022, ()),
    ]
    print("Muestra,pares,rho,IC95_inferior,IC95_superior")
    for nombre, muestra, cortes in muestras:
        n, rho, inferior, superior = estimar(anio, trimestre, deficit, muestra, cortes)
        print(f"{nombre},{n},{rho:.4f},{inferior:.4f},{superior:.4f}")
