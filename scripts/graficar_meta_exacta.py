"""Graph the fiscal target and the two instruments using the verified reference allocation."""
import argparse
import csv
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np


def graficar_historica(carpeta):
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


def graficar(carpeta):
    with (carpeta/"trayectoria.csv").open(encoding="utf-8", newline="") as f:
        filas = [fila for fila in csv.DictReader(f) if fila["periodo"] != "Largo plazo"]
    tarifa = np.array([float(fila["tarifa_iva_efectiva_pct"]) for fila in filas])
    aumentos = np.flatnonzero(np.diff(tarifa) > 1e-7) + 1
    fin = min(len(filas), max(13, int(aumentos[0])+3 if aumentos.size else 13))
    filas = filas[:fin]
    t = np.arange(fin)
    def serie(nombre):
        return np.array([float(fila[nombre]) if fila[nombre] else np.nan for fila in filas])

    fig, ejes = plt.subplots(3, 1, figsize=(9.4, 6.4), sharex=True, layout="constrained")
    a, b, c = ejes
    a.plot(t, serie("balance_primario_pct_pib"), color="#196555", marker="o", markersize=4, label="Balance realizado")
    a.scatter(t[1:], serie("meta_balance_primario_pct_pib")[1:], s=65, edgecolors="#294258", facecolors="none",
              label="Meta de la regla fiscal", zorder=3)
    a.axhline(0, lw=.7, color="#777")
    a.set_title("Balance primario del GNC", loc="left", weight="bold")
    a.set_ylabel("% del PIB trimestral")
    a.legend(frameon=False, fontsize=9, loc="best", ncol=2)
    b.plot(t, serie("inversion_publica_ejecutada_pct_pib"), color="#355884", marker="o", markersize=4, label="Ejecutada")
    b.plot(t, serie("inversion_publica_programada_pct_pib"), color="#686663", ls="--", label="Programada")
    b.set_title("Inversión pública", loc="left", weight="bold")
    b.set_ylabel("% del PIB trimestral")
    b.legend(frameon=False, fontsize=9, loc="best", ncol=2)
    c.plot(t, tarifa[:fin], color="#954620", marker="o", markersize=4)
    c.set_title("Tarifa efectiva de IVA", loc="left", weight="bold")
    c.set_ylabel("% de las ventas gravadas")
    c.set_xticks(t, [fila["periodo"].replace("-", "\n") for fila in filas], fontsize=8)
    if aumentos.size:
        for ax in (b, c):
            ax.axvline(aumentos[0], color="#75604b", ls=":", lw=.9)
    for ax in ejes:
        ax.spines[["top","right"]].set_visible(False)
        ax.grid(axis="y", alpha=.18)
        ax.margins(x=.02)
    fig.savefig(carpeta/"balance_e_inversion.png", dpi=155)
    plt.close(fig)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rebaja-iva-historica", action="store_true")
    args = parser.parse_args()
    raiz = Path(__file__).resolve().parents[1]/"outputs/coffee_original_2026t4"
    if args.rebaja_iva_historica:
        graficar_historica(raiz/"meta_exacta")
    else:
        graficar(raiz/"inversion_residual")
