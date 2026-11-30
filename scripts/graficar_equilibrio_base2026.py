"""Quarterly figures for the calibrated COFFEE baseline; percentages use quarterly flows."""
import csv
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.lines import Line2D
from matplotlib.ticker import FuncFormatter, MaxNLocator

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "replication"))
from base2026_history import DEBT_RATIO_2026, POLICY_PCT_2026Q4, load_history

FOLDER = ROOT / "outputs" / "equilibrio_base2026"
IPC_CIERRE_2026 = 7.1


def quarter_data():
    obs, real_history, nominal_sa = load_history(FOLDER)
    obs = obs[obs["year"] == 2026]
    sim = np.genfromtxt(FOLDER / "trimestres.csv", names=True, delimiter=",")
    annual = np.genfromtxt(FOLDER / "anual.csv", names=True, delimiter=",")
    periods = 4 * sim["year"] + sim["quarter"] - 1
    np.testing.assert_array_equal(periods, np.arange(4 * 2027, 4 * 2037))

    # Quarterly GDP in 2026Q4 model units is re-expressed on the same DANE scale.
    real = np.r_[real_history, sim["real_y"] * real_history[-1]]
    nominal_year = sum(nominal_sa)
    nominal_original = np.r_[obs["gdp_nom_original"], nominal_year - sum(obs["gdp_nom_original"])]
    nominal_model = np.r_[nominal_sa / nominal_sa[-1], sim["nominal_y"]]
    four_quarters = np.convolve(nominal_model, np.ones(4), mode="valid")
    debt_share = 100 * sim["debt"] / four_quarters[1:]

    # The workbook's net lending enters the official balance separately.
    effective_spend = obs["spend_gnc"] + obs["net_lending_gnc"]
    np.testing.assert_allclose(obs["rev_gnc"] - effective_spend, obs["balance_gnc"])

    def fiscal_2026(first_three, annual_share):
        q4 = annual_share * nominal_year - first_three.sum()
        return 100 * np.r_[first_three, q4] / nominal_original

    # Annual CARF references: revenue 16.0%, primary deficit 3.9%, total deficit 7.8%.
    revenue = fiscal_2026(obs["rev_gnc"], .160)
    total_balance = fiscal_2026(obs["balance_gnc"], -.078)
    interest = fiscal_2026(obs["interest_gnc"], .078 - .039)
    spending = revenue - total_balance
    primary_spending = spending - interest

    # Historical CPI compares quarter-end months. COFFEE's price index is anchored
    # at December 2026, so the first three forward-looking YoY observations straddle the join.
    cpi_2026 = 1 + np.r_[obs["ipc_ytd_pct"], IPC_CIERRE_2026] / 100
    cpi = np.r_[cpi_2026, cpi_2026[-1] * sim["price"]]
    inflation_qoq = 100 * (cpi / np.r_[1., cpi[:-1]] - 1)
    inflation_yoy = np.r_[obs["ipc_yoy_pct"], IPC_CIERRE_2026,
                          100 * (cpi[4:] / cpi[:-4] - 1)]

    # Missing history stays missing, particularly productive investment vs. the
    # GNC fiscal investment category. They are displayed as separate series.
    missing_year = np.full(4, np.nan)
    no_simulation = np.full(len(sim), np.nan)
    out = {
        "pib_real_indice": 100 * real[4:] / np.mean(real_history[-4:]),
        "pib_var_trimestral_pct": 100 * (real[4:] / real[3:-1] - 1),
        "pib_var_interanual_pct": 100 * (real[4:] / real[:-4] - 1),
        "consumo_privado_pct_pib": np.r_[100 * obs["cons_nom_original"] / nominal_original[:3],
                                        np.nan, 100 * sim["consumption"]],
        "cambio_real_indice": np.r_[np.full(3, np.nan), 100., sim["real_fx"]],
        "ingresos_pct_pib": np.r_[revenue, 100 * sim["revenues"]],
        "gasto_primario_pct_pib": np.r_[primary_spending, 100 * sim["primary_spend"]],
        "intereses_pct_pib": np.r_[interest, 100 * sim["interest"]],
        "gasto_total_pct_pib": np.r_[spending, 100 * sim["total_spend"]],
        "balance_primario_pct_pib": np.r_[total_balance + interest, -100 * sim["primary_deficit"]],
        "balance_total_pct_pib": np.r_[total_balance, -100 * sim["deficit"]],
        "inversion_publica_coffee_pct_pib": np.r_[missing_year, 100 * sim["public_investment"]],
        "inversion_presupuestal_gnc_pct_pib": np.r_[100 * obs["budget_investment_gnc"] /
                                                   nominal_original[:3], np.nan, no_simulation],
        "consumo_publico_coffee_pct_pib": np.r_[missing_year, 100 * sim["public_consumption"]],
        "transferencias_coffee_pct_pib": np.r_[missing_year, 100 * sim["transfers"]],
        "deuda_pct_pib_4t": np.r_[obs["debt_net_pct"], 100 * DEBT_RATIO_2026, debt_share],
        "inflacion_trimestral_pct": inflation_qoq,
        "inflacion_interanual_pct": inflation_yoy,
        "tasa_politica_ea_pct": np.r_[obs["policy_end_pct"], POLICY_PCT_2026Q4, sim["policy"]],
    }
    np.testing.assert_allclose(out["ingresos_pct_pib"] - out["gasto_primario_pct_pib"],
                               out["balance_primario_pct_pib"], atol=1e-10)
    np.testing.assert_allclose(out["balance_primario_pct_pib"] - out["intereses_pct_pib"],
                               out["balance_total_pct_pib"], atol=1e-10)
    np.testing.assert_allclose(sim["primary_spend"], sim["public_investment"] +
                               sim["public_consumption"] + sim["transfers"], atol=1e-12)
    np.testing.assert_allclose(debt_share[3::4], annual["debt"], atol=1e-10)
    np.testing.assert_allclose(out["pib_real_indice"][4:].reshape(-1, 4).mean(axis=1),
                               annual["real_gdp_index"], atol=1e-10)
    for name, reference in [("ingresos_pct_pib", 16.), ("gasto_primario_pct_pib", 19.9),
                            ("balance_primario_pct_pib", -3.9), ("balance_total_pct_pib", -7.8)]:
        np.testing.assert_allclose(np.average(out[name][:4], weights=nominal_original), reference)
    return out, sim


def write_tables(data, sim):
    with (FOLDER / "panel_trimestral.csv").open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["periodo", "origen", *data])
        for i in range(len(data["pib_real_indice"])):
            label = f"{2026 + i // 4}-T{1 + i % 4}"
            origin = "COFFEE" if i >= 4 else ("cierre estimado/base" if i == 3 else "observado")
            values = [f"{v[i]:.10f}" if np.isfinite(v[i]) else "" for v in data.values()]
            writer.writerow([label, origin, *values])

    # Preserve the original 2027–36 inflation export with its previous schema.
    price = np.r_[1., sim["price"]]
    rate = 100 * (price[1:] / price[:-1] - 1)
    q4_prices = price[::4]
    annual = 100 * (q4_prices[1:] / q4_prices[:-1] - 1)
    np.testing.assert_allclose(data["inflacion_trimestral_pct"][4:], rate, atol=1e-10)
    np.testing.assert_allclose(data["inflacion_interanual_pct"][7::4], annual, atol=1e-10)
    with (FOLDER / "inflacion.csv").open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["year", "quarter", "inflation_qoq_pct", "inflation_q4_q4_pct"])
        for i, value in enumerate(rate):
            writer.writerow([int(sim["year"][i]), int(sim["quarter"][i]), value,
                             annual[i // 4] if i % 4 == 3 else ""])


INK = "#213540"
TEAL = "#006E70"
BLUE = "#325BA1"
RUST = "#A54522"
PLUM = "#755080"
GRAY = "#626D76"
QUARTERS = np.arange(44)


def panel(ax, title, unit, series, data):
    ax.axvspan(-.5, 3.5, color="#F2F5F7", zorder=0)
    for year_end in range(3, 43, 4):
        ax.axvline(year_end + .5, color="#CAD3D8", lw=.7, zorder=0)
    handles = []
    for key, label, color, style in series:
        y = data[key]
        ax.plot(QUARTERS[:3], y[:3], color=color, ls=":", lw=1.4, marker="o",
                markersize=4.2, mfc="white", mec=color)
        if np.isfinite(y[3]):
            ax.plot([2, 3], y[2:4], color=color, ls=":", lw=1.2)
            ax.plot(3, y[3], marker="D", ms=5.4, mfc="white", mec=color, mew=1.5)
        ax.plot(QUARTERS[4:], y[4:], color=color, ls=style, lw=1.9,
                marker="o", markersize=3.1, zorder=3)
        handles.append(Line2D([], [], color=color, lw=2, ls=style, label=label))
    if ax.get_ylim()[0] < 0 < ax.get_ylim()[1]:
        ax.axhline(0, color="#667A83", linewidth=1, linestyle=(0, (3, 3)), zorder=1)
    ax.set_xlim(-.5, 43.5)
    ax.margins(y=.15)
    ax.set_title(title, loc="left", fontsize=12, fontweight="bold", color=INK, pad=7)
    ax.set_ylabel(unit, fontsize=9, color=INK)
    ax.set_xticks(QUARTERS, [f"T{q % 4 + 1}" for q in QUARTERS], fontsize=8, color=INK)
    for year in range(2026, 2037):
        ax.text(1.5 + 4 * (year - 2026), -.19, str(year), transform=ax.get_xaxis_transform(),
                ha="center", va="top", fontsize=9.5, fontweight="bold", color=INK)
    ax.yaxis.set_major_locator(MaxNLocator(nbins=4))
    ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:g}".replace("-", "−").replace(".", ",")))
    ax.grid(axis="y", color="#DFE5E8", lw=.7)
    ax.set_axisbelow(True)
    ax.tick_params(axis="y", length=0, labelsize=9, pad=4)
    ax.tick_params(axis="x", length=2, color="#C0CBD0", pad=3)
    if len(series) > 1:
        ax.legend(handles=handles, loc="lower right", bbox_to_anchor=(1., 1.01),
                  borderaxespad=0., frameon=False, ncol=len(series), columnspacing=1.3,
                  handlelength=2.4, fontsize=8.5)


def figure(filename, heading, panels, footer, data):
    height = 2.18 * len(panels) + 1.45
    fig, axes = plt.subplots(len(panels), 1, figsize=(12.7, height))
    fig.subplots_adjust(left=.085, right=.985, top=1-.97/height, bottom=.93/height, hspace=.95)
    fig.text(.035, 1-.28/height, heading, fontsize=19, fontweight="bold", va="center", color=INK)
    fig.text(.036, 1-.61/height,
             "○  2026 observado      ◇  T4 2026 estimado o base del índice      ●  COFFEE desde T1 2027",
             fontsize=10, color=GRAY)
    for ax, specs in zip(axes, panels):
        panel(ax, *specs, data=data)
    fig.text(.036, .12/height, footer, color=GRAY, fontsize=9, va="bottom")
    for suffix in ["svg", "png"]:
        fig.savefig(FOLDER / f"{filename}.{suffix}", dpi=150, facecolor="white",
                    metadata={"Date": None} if suffix == "svg" else None)
    plt.close(fig)


def render(data):
    plt.rcParams.update({"font.family": "DejaVu Sans", "svg.fonttype": "none",
                         "svg.hashsalt": "coffee-trimestral", "axes.spines.top": False,
                         "axes.spines.right": False, "axes.spines.left": False,
                         "axes.edgecolor": "#CAD3D8", "ytick.color": INK})
    pct = "% del PIB trimestral"
    figure("fiscal", "Cuentas fiscales por trimestre", [
        ("Ingresos y gastos", pct, [
            ("gasto_total_pct_pib", "Gasto total", PLUM, "-."),
            ("gasto_primario_pct_pib", "Gasto primario", TEAL, "-"),
            ("ingresos_pct_pib", "Ingresos", BLUE, "--")]),
        ("Inversión e intereses", pct, [
            ("inversion_publica_coffee_pct_pib", "Inversión COFFEE", TEAL, "-"),
            ("inversion_presupuestal_gnc_pct_pib", "Inversión presupuestal GNC", GRAY, ":"),
            ("intereses_pct_pib", "Intereses", RUST, "--")]),
        ("Balance primario y balance total", pct, [
            ("balance_primario_pct_pib", "Balance primario", TEAL, "-"),
            ("balance_total_pct_pib", "Balance total", PLUM, "--")]),
        ("Deuda pública al cierre", "% del PIB de 4 trimestres", [
            ("deuda_pct_pib_4t", "Deuda", BLUE, "-")]),
    ], "En 2026 se muestra el Gobierno Nacional Central. La inversión presupuestal y la formación de capital de COFFEE tienen distinta cobertura.\n"
       "Los flujos de T4 2026 se infieren del cierre anual del CARF. Un balance positivo indica superávit.", data)
    figure("actividad", "Actividad económica y tasa de cambio por trimestre", [
        ("Nivel del PIB real", "Promedio 2026 = 100", [
            ("pib_real_indice", "PIB real", TEAL, "-")]),
        ("Crecimiento del PIB real", "%", [
            ("pib_var_trimestral_pct", "Frente al trimestre anterior", TEAL, "-"),
            ("pib_var_interanual_pct", "Frente al mismo trimestre del año anterior", BLUE, "--")]),
        ("Consumo privado", pct, [
            ("consumo_privado_pct_pib", "Consumo", TEAL, "-")]),
        ("Tasa de cambio real", "T4 2026 = 100", [
            ("cambio_real_indice", "Cambio real", BLUE, "-")]),
    ], "PIB real ajustado por estacionalidad en 2026. Consumo observado hasta T3 2026.\n"
       "En el índice de tasa de cambio real, un aumento indica depreciación.", data)
    figure("precios", "Inflación y política monetaria por trimestre", [
        ("Inflación del trimestre", "% trimestre a trimestre", [
            ("inflacion_trimestral_pct", "Inflación trimestral", RUST, "-")]),
        ("Inflación de los últimos cuatro trimestres", "% interanual", [
            ("inflacion_interanual_pct", "Inflación interanual", TEAL, "-")]),
        ("Tasa de política monetaria", "% efectivo anual", [
            ("tasa_politica_ea_pct", "Política", BLUE, "-")]),
    ], "IPC de marzo, junio y septiembre de 2026. Diciembre estimado con la proyección de inflación interanual de 7,1 %.\n"
       "La tasa de política de T4 2026 supone que el 12,25 % de octubre se mantiene hasta diciembre.", data)


if __name__ == "__main__":
    data, simulation = quarter_data()
    write_tables(data, simulation)
    render(data)
