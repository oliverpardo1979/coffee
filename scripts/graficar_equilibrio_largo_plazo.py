"""Render fiscal and macroeconomic paths from the verified COFFEE solution."""
import argparse
import csv
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter, MaxNLocator
import numpy as np


CARPETA = Path(__file__).resolve().parents[1] / "outputs/coffee_original_2026t4"
AZUL, NARANJA, GRIS = "#18577d", "#aa4f2a", "#617079"


def graficar(carpeta):
    datos = json.loads((carpeta / "equilibrio_largo_plazo_2027.json").read_text(encoding="utf-8"))
    with (carpeta / "trayectoria_equilibrio_2027.csv").open(encoding="utf-8", newline="") as f:
        filas = list(csv.DictReader(f))[:17]  # 2026-T4 to 2030-T4.
    with np.load(carpeta / "solucion_equilibrio_2027.npz", allow_pickle=False) as archivo:
        d = dict(zip(archivo["nombres"], archivo["valores"].T))
        deuda = np.r_[datos["cierre"]["deuda_bruta_pct_cuatro_pib_trimestrales"],
                      25*(d["b"]+d["Z"]*d["bgf"])/d["y"]]
    limite = datos["estacionario_endogeno"]["indicadores"]["deuda_bruta_pct_cuatro_pib_trimestrales"]
    referencia = datos["supuestos"]["deuda_de_referencia_pct_cuatro_pib_trimestrales"]
    def serie(k):
        return [float(r[k]) if r[k] else np.nan for r in filas]

    fig, axes = plt.subplots(2, 2, figsize=(12, 7.8))
    fig.subplots_adjust(left=.082, right=.977, top=.87, bottom=.13, hspace=.64, wspace=.22)
    fig.suptitle("Colombia · Trayectoria de equilibrio desde 2026-T4", fontsize=18, x=.082, y=.965, ha="left")
    for ax in axes.flat:
        ax.spines[["top", "right"]].set_visible(False)
        ax.spines[["left", "bottom"]].set_color("#a8b0b4")
        ax.grid(axis="y", color="#dce1e4", linewidth=.7)
        ax.set_axisbelow(True)
        ax.tick_params(axis="both", labelsize=8.3, length=3, color="#819098")
        ax.yaxis.set_major_locator(MaxNLocator(nbins=5))
        ax.yaxis.set_major_formatter(FuncFormatter(lambda y, _: f"{y:g}".replace(".", ",")))
    ax = axes[0, 0]
    ultimo = 4*(2120-2026)
    ax.plot(np.arange(ultimo+1), deuda[:ultimo+1], color=AZUL, lw=2.2, label="Deuda bruta")
    ax.axhline(referencia, color=GRIS, ls=":", lw=1.6, label="Referencia fiscal · 57,5 %")
    ax.axhline(limite, color=NARANJA, ls="--", lw=1.4, label=f"Largo plazo · {limite:.2f} %".replace(".", ","))
    ax.plot(1, deuda[1], marker="o", color=AZUL, ms=3.5)
    ax.annotate(f"2027-T1 · {deuda[1]:.2f} %".replace(".", ","), (1,deuda[1]), xytext=(7, -2),
                textcoords="offset points", fontsize=8.3, ha="left", va="center", color=AZUL)
    marcas = [2026, 2040, 2060, 2080, 2100, 2120]
    ax.set_xticks([4*(y-2026) for y in marcas], [f"{y}-T4" for y in marcas])
    ax.set_title("Deuda bruta del GNC", loc="left", fontsize=13, pad=8)
    ax.set_ylabel("% de cuatro veces el PIB trimestral", fontsize=9)
    ax.set_xlim(0, ultimo)
    ax.legend(frameon=False, fontsize=8.2, loc="upper right")
    pan = ((axes[0, 1], "Balances del GNC", "% del PIB trimestral",
            ("balance_primario_pct_pib", "Balance primario"), ("balance_total_pct_pib", "Balance total")),
           (axes[1, 0], "PIB y tasa de cambio real", "Índice · 2026-T4 = 100",
            ("pib_deflactado_ipc_indice_2026t4_100", "PIB"), ("cambio_real_indice_2026t4_100", "Tasa de cambio real")),
           (axes[1, 1], "Inversión pública", "% del PIB trimestral",
            ("inversion_publica_ejecutada_pct_pib", "Ejecutada"), ("inversion_publica_programada_pct_pib", "Programada")))
    for ax, titulo, unidad, s1, s2 in pan:
        ax.set_title(titulo, loc="left", fontsize=13, pad=8)
        ax.set_ylabel(unidad, fontsize=9)
        ax.plot(serie(s2[0]), color=NARANJA, ls="--", lw=1.65, marker="s", ms=2.5, label=s2[1])
        ax.plot(serie(s1[0]), color=AZUL, lw=2, marker="o", ms=3.2, label=s1[1])
        if titulo == "Balances del GNC":
            ax.axhline(0, color=GRIS, lw=.8)
        marcas = [0, 2, 4, 8, 12, 16]
        ax.set_xticks(marcas, [filas[i]["periodo"] for i in marcas])
        ax.set_xlim(-.25, 16.25)
        ax.margins(y=.14)
        ax.legend(frameon=False, fontsize=8.3, loc="best")
    fig.text(.082, .045, "Cierre estimado de 2026-T4. PIB deflactado por el IPC del modelo. Un aumento de la tasa de cambio real indica depreciación.",
             fontsize=9, color="#48535a")
    fig.savefig(carpeta / "equilibrio_2027.png", dpi=150, facecolor="white")
    plt.close(fig)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--carpeta", type=Path, default=CARPETA)
    graficar(parser.parse_args().carpeta)
