"""Gráfica de los dos programas fiscales; requiere Matplotlib y Pillow."""
import csv
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from PIL import Image

folder=Path(__file__).resolve().parent
with (folder/"trayectorias.csv").open(encoding="utf-8") as f:
    rows=list(csv.DictReader(f))
fields=[("PIB","PIB real"),("consumo","Consumo privado real"),("cambio_real","Tipo de cambio real ↑ depreciación"),
        ("deficit_primario","Déficit primario (+) / superávit (−)"),("deficit_total","Déficit total"),
        ("deuda_neta","Deuda neta al cierre"),("financiacion_bruta","Financiación bruta"),
        ("rendimiento_COP","Rendimiento de deuda en pesos"),("rendimiento_externo","Rendimiento de deuda externa")]
fig,axes=plt.subplots(3,3,figsize=(14,10))
fig.subplots_adjust(left=.065,right=.98,bottom=.09,top=.86,hspace=.55,wspace=.30)
fig.suptitle("Colombia | Un año sin ajuste, dos sendas desde 2028",x=.065,ha="left",fontsize=21,weight="bold")
fig.text(.065,.91,"En 2027 ambos gobiernos ejecutan el mismo déficit primario. Desde ese año se conoce la política posterior.",fontsize=11)
for i,(ax,(field,title)) in enumerate(zip(axes.flat,fields)):
    for label,color,ls,marker in [("Ajuste creíble","#006778","-","o"),("Sin ajuste","#aa461f","--","s")]:
        curve=[r for r in rows if r["escenario"]==label]
        ax.plot([int(r["anio"]) for r in curve],[float(r[field]) for r in curve],ls,
                marker=marker,ms=4,lw=2,color=color,label=label)
    ax.set_title(title,loc="left",fontsize=11,weight="bold")
    ax.set_ylabel("Índice real*" if i<3 else ("% anual" if i>=7 else "% del PIB"),fontsize=9)
    ax.set_xticks([2027,2028,2029,2030,2031,2032])
    ax.tick_params(axis="x",labelsize=8)
    ax.grid(axis="y",alpha=.18)
    ax.spines[["top","right"]].set_visible(False)
    ax.ticklabel_format(useOffset=False,axis="y")
fig.legend(*axes.flat[0].get_legend_handles_labels(),ncol=2,frameon=False,loc="upper right",bbox_to_anchor=(.98,.982))
fig.text(.065,.025,"* Índices ajustados por tendencia; 2027 sin ajuste = 100. Rendimientos modelados. Para 2031–2032 se prolongan los saldos primarios de 2030.",fontsize=9)
p=folder/"comparacion.png"
fig.savefig(p,dpi=135)
with Image.open(p) as im:
    compact=im.convert("RGB").quantize(colors=128)
compact.save(p,optimize=True)
