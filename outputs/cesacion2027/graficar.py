"""Gráficas del producto, consumo, cambio real, déficit, deuda y mora."""
import csv
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import ScalarFormatter
from PIL import Image

folder = Path(__file__).resolve().parent
def read(period):
    with (folder/(period+".csv")).open(encoding="utf-8") as f:
        return list(csv.DictReader(f))
annual,quarters = read("anual"),read("trimestral")
fig,axes=plt.subplots(2,3,figsize=(14,7.9))
fig.subplots_adjust(left=.062,right=.98,top=.81,bottom=.12,wspace=.29,hspace=.48)
fig.suptitle("Colombia | Pago íntegro y cesación de pagos",x=.06,ha="left",fontsize=22,weight="bold")
fig.text(.06,.89,"Mismo programa fiscal en ambas trayectorias · Sin quita de principal ni de intereses",fontsize=11)
spec=[("PIB","PIB real"),("consumo_privado","Consumo privado real"),
      ("tipo_cambio_real","Tipo de cambio real ↑ depreciación"),("deficit_causado","Déficit total causado"),
      ("deuda_neta_con_atrasos","Deuda pública neta, incluidos atrasos"),("atrasos","Obligaciones vencidas pendientes")]
for i,(ax,(key,title)) in enumerate(zip(axes.flat,spec)):
    for scenario,color,style,marker in [("Pago íntegro","#006378","-","o"),("Cesación posible","#b6471b","--","s")]:
        data=[r for r in (quarters if i==5 else annual) if r["escenario"]==scenario]
        times=[2027+j/4 if i==5 else 2027+j for j in range(len(data))]
        ax.plot(times,[float(r[key]) for r in data],color=color,ls=style,marker=marker,lw=2,
                mfc="white" if scenario=="Cesación posible" else color, ms=4,label=scenario)
    if key=="deficit_causado":
        stress=[r for r in annual if r["escenario"]=="Cesación posible"]
        ax.plot(range(2027,2031),[float(r["deficit_caja"]) for r in stress],
                color="#75468a",ls=":",marker="^",lw=2,ms=4,label="Caja en cesación")
        ax.legend(handles=[ax.lines[-1]],loc="lower right",frameon=False,fontsize=8)
    ax.set_title(title,loc="left",fontsize=11,weight="bold")
    ax.set_ylabel("Índice · pago íntegro 2027 = 100" if i<3 else "% del PIB anual",fontsize=9)
    ax.set_xticks(range(2027,2031))
    if i==5:
        ax.set_xlabel("Saldo trimestral · marcas en T1",fontsize=8)
    ax.yaxis.set_major_formatter(ScalarFormatter(useOffset=False))
    ax.grid(axis="y",alpha=.20)
    ax.spines[["top","right"]].set_visible(False)
fig.legend(*axes.flat[0].get_legend_handles_labels(),loc="upper right",bbox_to_anchor=(.98,.94),frameon=False,ncol=2)
fig.text(.062,.04,"PIB y consumo en unidades reales ajustadas por tendencia. Deuda al cierre de cada año. Las líneas superpuestas indican resultados similares.",fontsize=9)
path=folder/"comparacion.png"
fig.savefig(path,dpi=140)
with Image.open(path) as im:
    compact=im.convert("RGB").quantize(colors=128)
compact.save(path,optimize=True)
