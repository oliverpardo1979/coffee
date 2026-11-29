"""Necesidades y fondos anuales según la fracción de posturas que se materializa."""
import csv
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from PIL import Image

p=Path(__file__).resolve().parent
def read(file):
    with file.open(encoding="utf8") as f:return list(csv.DictReader(f))
d=[r for r in read(p.parent/"ajuste2028/trayectorias.csv") if r["escenario"]=="Sin ajuste"]
cases=[r for r in read(p/"corridas.csv") if r["externo"]=="bonos_2026_mas_creditos_2025"
       and r["calendario"]=="uniforme"]
fig,ax=plt.subplots(figsize=(10,5.6))
fig.subplots_adjust(left=.09,right=.70,top=.78,bottom=.17)
fig.suptitle("Colombia sin ajuste | ¿Alcanza lo que se puede colocar?",x=.085,ha="left",fontsize=16,weight="bold")
fig.text(.085,.85,"Necesidades del Gobierno y financiación anual ilustrativa, con acceso externo de referencia.",fontsize=10)
years=[int(r["anio"]) for r in d]
ax.plot(years,[float(r["financiacion_bruta"]) for r in d],color="#163c50",marker="o",lw=2.4,label="Necesidad bruta")
for r,color,label in zip([cases[0],cases[2],cases[4]],["#ad4926","#a17518","#26705c"],
                        ["Ritmo adjudicado","Más 50 % de posturas restantes","Más 100 % de posturas restantes"]):
    ax.axhline(float(r["capacidad_anual_pct"]),ls="--",color=color,lw=2,label=label)
ax.set_ylabel("% del PIB del año");ax.set_xticks(years);ax.grid(axis="y",alpha=.18)
ax.spines[["top","right"]].set_visible(False)
ax.legend(loc="center left",bbox_to_anchor=(1.01,.52),frameon=False,fontsize=9)
fig.text(.085,.055,"Las posturas no adjudicadas son órdenes observadas. Su conversión en financiación adicional es un supuesto.",fontsize=9)
target=p/"comparacion.png"
fig.savefig(target,dpi=135)
with Image.open(target) as im:small=im.convert("RGB").quantize(colors=96)
small.save(target,optimize=True)
