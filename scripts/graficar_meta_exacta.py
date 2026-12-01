"""Graph the fiscal target and the two instruments using the verified reference allocation."""
import csv
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np


def graficar(carpeta):
    with (carpeta/"trayectoria.csv").open(encoding="utf-8", newline="") as f:
        cierre, *filas = list(csv.DictReader(f))[:5]
    def valores(nombre):
        return np.array([float(f[nombre]) for f in filas])

    t = np.arange(1,5)
    saldo = valores("balance_primario_pct_pib")
    meta = valores("meta_balance_primario_pct_pib")
    plan = valores("inversion_publica_programada_pct_pib")
    invertido = valores("inversion_publica_ejecutada_pct_pib")
    fig, (a,b) = plt.subplots(1, 2, figsize=(9.2,4.1), layout="constrained")
    a.plot(np.r_[0,t], np.r_[float(cierre["balance_primario_pct_pib"]), saldo], color="#1b7060",
           marker="o", lw=2, label="Balance realizado")
    a.scatter(t, meta, s=85, linewidth=1.4, facecolors="none", edgecolors="#213957", label="Meta trimestral", zorder=3)
    a.axhline(0, color="#50575d", lw=.7)
    a.set_title("Balance primario del GNC", loc="left", weight="bold")
    a.set_xticks(np.r_[0,t], ["2026-T4","2027-T1","T2","T3","T4"])
    a.set_ylabel("% del PIB del trimestre")
    a.legend(frameon=False, loc="lower right", fontsize=9)
    b.bar(t, invertido, color="#566d95", width=.53, label="Inversión ejecutada")
    b.plot(t, plan, "--", color="#4b4a46", label="Inversión programada")
    b.set_title("Inversión pública", loc="left", weight="bold")
    b.set_xticks(t, ["2027-T1","T2","T3","T4"])
    b.set_ylabel("% del PIB del trimestre")
    b.set_ylim(0,3.05)
    b.legend(frameon=False, fontsize=9)
    for ax in (a,b):
        ax.grid(axis="y", alpha=.2)
        ax.spines[["top","right"]].set_visible(False)
    fig.savefig(carpeta/"balance_e_inversion.png", dpi=145)
    plt.close(fig)


if __name__ == "__main__":
    graficar(Path(__file__).resolve().parents[1]/"outputs/coffee_original_2026t4/meta_exacta")
