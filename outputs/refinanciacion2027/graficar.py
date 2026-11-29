"""Gráfica anual de la simulación y su distribución de fechas."""
import csv
import json
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from PIL import Image

here = Path(__file__).resolve().parent
with (here/"trayectorias.csv").open(encoding="utf-8") as f:
    rows = list(csv.DictReader(f))
audit = json.loads((here/"diagnostico.json").read_text())
fig, axes = plt.subplots(2,3, figsize=(13,7.4))
fig.subplots_adjust(left=.065,right=.98,bottom=.12,top=.83,hspace=.52,wspace=.31)
fig.suptitle("Colombia | Refinanciación y riesgo de default", x=.065, ha="left", fontsize=19, weight="bold")
specs = [("PIB_indice","PIB real"),("consumo_indice","Consumo privado real"),
         ("cambio_real_indice","Tipo de cambio real ↑ depreciación"),
         ("deficit_total_pct_PIB","Déficit total (+) / superávit (−)"),
         ("deuda_neta_pct_PIB","Deuda pública neta al cierre")]
for i,(ax,(key,title)) in enumerate(zip(axes.flat,specs)):
    for label,color,style in [("Pago íntegro","#176c78","-"),("Estrés (media)","#bd501d","-"),
                              ("Default 2027-T2","#624a85","--")]:
        curve = [r for r in rows if r["escenario"]==label]
        ax.plot([int(r["anio"]) for r in curve],[float(r[key]) for r in curve],style,
                color=color,lw=2,marker="o",ms=4,label=label)
    ax.set_xticks(range(2027,2031))
    ax.set_title(title,loc="left",fontsize=11,weight="bold")
    ax.set_ylabel("Índice · pago íntegro 2027 = 100" if i<3 else "% del PIB anual",fontsize=8)
    ax.ticklabel_format(useOffset=False)
ax = axes.flat[-1]
mass = audit["masas_supervivencia_y_default"]
bars = ax.bar(["2027-T2","2028-T2","2029-T2","Sin default"],
              [v*100 for v in mass[1:]+mass[:1]],color=["#9775ac"]*3+["#60747b"])
ax.bar_label(bars,fmt="%.1f%%",padding=3,fontsize=9)
ax.set_ylim(0,max(mass)*120)
ax.set_title("Fecha del primer default",loc="left",fontsize=11,weight="bold")
ax.set_ylabel("Probabilidad del escenario (%)",fontsize=8)
for ax in axes.flat:
    ax.grid(axis="y",alpha=.18)
    ax.set_axisbelow(True)
    ax.spines[["top","right"]].set_visible(False)
fig.legend(*axes.flat[0].get_legend_handles_labels(),loc="upper left",bbox_to_anchor=(.057,.94),
           ncol=3,frameon=False)
fig.text(.065,.035,"Media ponderada por la probabilidad de cada rama. Los índices reales descuentan la tendencia de COFFEE.",fontsize=9)
fig.savefig(here/"comparacion.png",dpi=145)
with Image.open(here/"comparacion.png") as original:
    compact = original.convert("RGB").quantize(colors=128)
compact.save(here/"comparacion.png", optimize=True)
