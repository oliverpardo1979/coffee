"""Gráfico de acceso al mercado; necesidades y máximos de cada subasta trimestral."""
import csv
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from PIL import Image

here=Path(__file__).resolve().parent
with (here/"subastas.csv").open(encoding="utf-8") as f:
    data=[r for r in csv.DictReader(f) if r["fiscal"]=="Sin ajuste"]
fig,axes=plt.subplots(1,2,figsize=(12,5.5),sharey=True)
fig.subplots_adjust(top=.75,bottom=.22,left=.08,right=.98,wspace=.13)
fig.suptitle("Colombia sin ajuste | ¿Cuándo deja de alcanzar la caja?",x=.075,ha="left",fontsize=18,weight="bold")
fig.text(.075,.86,"Capacidad de los compradores creciendo al ritmo del PIB nominal · Dos curvas con la misma sensibilidad inicial",fontsize=10)
for ax,(curve,title) in zip(axes,[("exponencial","El precio cae más rápido"),("potencia","El precio cae más despacio")]):
    rows=[r for r in data if r["curva"]==curve]
    dates=[int(r["periodo"][:4])+(int(r["periodo"][-1])-1)/4 for r in rows]
    for field,color,label,style in [("necesidad_interna","#a4461d","Efectivo interno necesario","-"),("maximo_interno","#086a79","Máximo que recauda la subasta","--")]:
        ax.plot(dates,[float(r[field]) for r in rows],ls=style,color=color,label=label,lw=2.5)
    ax.axvline(dates[-1],color="#666",ls=":",lw=1.)
    ax.set_title(title+" · "+rows[-1]["periodo"],loc="left",fontsize=11,weight="bold")
    ax.set_xlim(2027,2030.65)
    ax.set_xticks(range(2027,2031))
    ax.grid(axis="y",alpha=.2)
    ax.spines[["top","right"]].set_visible(False)
axes[0].set_ylabel("Flujo del trimestre, % del PIB anual")
fig.legend(*axes[0].get_legend_handles_labels(),loc="lower center",bbox_to_anchor=(.5,.055),frameon=False,ncol=2)
fig.text(.075,.035,"Las curvas terminan en el primer vencimiento impago después de usar la caja. Calibración de estrés, sin probabilidades asignadas.",fontsize=9)
p=here/"subastas.png"
fig.savefig(p,dpi=130)
with Image.open(p) as im:
    compact=im.convert("RGB").quantize(colors=128)
compact.save(p,optimize=True)
