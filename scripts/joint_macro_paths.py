"""Quarterly macroeconomic paths and ex ante averages for the joint-default games."""
import csv
from pathlib import Path
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "replication"))
from default_diagnostics import paths, probabilities
from regime_disposal import DisposalModel, DisposalTree

out = ROOT / "outputs/bifurcation2027"
m = DisposalModel()
full = np.load(out / "compliance_640.npz")["x"]
# Four extra stationary quarters provide a full rolling GDP denominator for 2019.
prefix = np.vstack([np.zeros((8, m.n)), full[:28]])
series = [
    ("PIB", "% frente a tendencia"), ("Consumo privado", "% frente a tendencia"),
    ("Cambio real", "% frente a tendencia · alza = depreciación"),
    ("Déficit primario", "% del PIB trimestral"), ("Déficit total", "% del PIB trimestral"),
    ("Deuda neta", "% del PIB nominal de cuatro trimestres"),
    ("Inversión privada", "% frente a tendencia"), ("Consumo público", "% frente a tendencia"),
    ("Inflación", "% anualizado del trimestre"), ("Tasa de política", "% efectivo anual"),
    ("Bono doméstico", "Precio por unidad de nominal"), ("Bono externo", "Precio por unidad de nominal")]

def measures(path, date=None):
    x = np.vstack([prefix, path[:80]])
    d = m.unpack(x)
    haircut = np.zeros(len(x))
    if date is not None:
        haircut[len(prefix) + date] = .5
    flows = m.default_flows(np.vstack([np.zeros(m.n), x[:-1]]), x, haircut, haircut)
    nominal = np.cumprod(d["Pi"] * m.s["G"])
    trailing = np.convolve(d["y"] * nominal, np.ones(4), "full")[:len(x)]
    debt = (d["b"] + d["Z"] * d["bgf"] - m.ag) * nominal / trailing
    def deviation(key):
        return 100 * (d[key] / m.ss[key] - 1)
    return np.column_stack([deviation("y"), 100*(flows["c"]/m.core.steady_derived["c"]-1),
        deviation("Z"), 100*flows["dp"]/d["y"], 100*flows["dt"]/d["y"], 100*debt,
        deviation("I"), deviation("cg"), 100*(d["Pi"]**4-1), 100*(d["R"]**4-1),
        d["qD"], d["qF"]])[4:]

curves = {"Ajuste en 2027": measures(full[28:]),
          "Postergación con pago íntegro": measures(np.load(out/"postponement_fullpayment_640.npz")["x"])}
conditional = {}
for tag, label in [("joint_resumed", "Una revisión"), ("joint_three_reviews", "Tres revisiones")]:
    data = np.load(out/f"{tag}_640.npz")
    np.testing.assert_array_equal(data["common"], prefix[-1])
    tree = DisposalTree(m, data["T"], data["common"], H=640, dates=data["dates"],
                        delay=8, incidence="joint")
    weights = probabilities(tree, data["p"])
    np.testing.assert_allclose(weights.sum(), 1.)
    branches = []
    for path, date in zip(paths(tree, data["x"]), [None, *tree.dates]):
        obs = measures(path, date)
        branches.append(obs)
        if tag == "joint_three_reviews":
            name = "Sin impago en la ventana" if date is None else f"Default {2027+date//4}-T{date%4+1}"
            conditional[name] = obs
    curves[label] = np.average(branches, axis=0, weights=weights)

years = 2019 + np.arange(len(next(iter(curves.values()))))/4
with (out/"trayectorias.csv").open("w", encoding="utf-8-sig", newline="") as f:
    writer = csv.writer(f)
    writer.writerow(["Escenario", "Trimestre", *[f"{key} ({unit})" for key, unit in series]])
    for name, obs in (curves | conditional).items():
        assert np.isfinite(obs).all()
        for i, row in enumerate(obs):
            writer.writerow([name, f"{2019+i//4}-T{i%4+1}", *row])

for name, group, start, stop, title in [
    ("trayectorias", curves, 2025, 2040, "Ajuste fiscal, postergación y default conjunto"),
    ("fechas_default", {k:v for k,v in conditional.items() if k.startswith("Default")},
     2027, 2035, "Tres revisiones · trayectorias según la fecha efectiva del impago")]:
    fig, axes = plt.subplots(4, 3, figsize=(14, 13), layout="constrained")
    show = (years >= start) & (years < stop+1)
    for j, (ax, (variable, unit)) in enumerate(zip(axes.flat, series)):
        for (label, obs), color, style in zip(group.items(), ["#126653","#6c7181","#d07818","#503b99"], ["-","--","-.",":"]):
            ax.plot(years[show], obs[show,j], label=label, color=color, ls=style, lw=2)
        ax.set_title(variable, loc="left", weight="bold")
        ax.set_ylabel(unit, fontsize=8)
        ax.grid(alpha=.18)
        ax.spines[["top","right"]].set_visible(False)
        ax.ticklabel_format(useOffset=False, axis="x")
        ax.axvspan(2028.75, 2029.25, color="#888888", alpha=.10)
    fig.suptitle(title, fontsize=17)
    fig.legend(*axes.flat[0].get_legend_handles_labels(),
               loc="outside lower center", ncol=len(group))
    fig.savefig(out/f"{name}.png", dpi=145)
    if name == "trayectorias":
        labels = ["1 · Ajuste desde 2027", "3 · Default conjunto con revisión en 2029-T1"]
        for ax in axes.flat:
            ax.set_ylim(ax.get_ylim())
            ax.lines[3].remove()
            ax.lines[1].remove()
            ax.patches[-1].remove()
            ax.axvline(2029, color="#888888", lw=.8, zorder=0)
        fig.legends[0].remove()
        fig.legend(axes.flat[0].lines[:2], labels, loc="outside lower center", ncol=2)
        fig.suptitle("Ajuste desde 2027 y default conjunto con una revisión en 2029-T1", fontsize=17)
        fig.savefig(out/"escenarios_1_3.png", dpi=145)
    plt.close(fig)
