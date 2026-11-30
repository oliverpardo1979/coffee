"""Render annual paths and reconstruct inflation directly from the saved price index."""
import csv
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.ticker import FuncFormatter, MaxNLocator

folder = Path(__file__).resolve().parents[1] / "outputs" / "equilibrio_base2026"
def read(name):
    with (folder / name).open(encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))
    return {k: np.array([float(r[k]) for r in rows]) for k in rows[0]}

a = read("anual.csv")
q = read("trimestres.csv")
years = a["year"]
price = np.r_[1., q["price"]]  # 2026Q4 = 1
quarterly = 100 * (price[1:] / price[:-1] - 1)
december = price[::4]
annual = 100 * (december[1:] / december[:-1] - 1)
assert np.allclose(np.prod((1 + quarterly/100).reshape(-1,4),axis=1),1+annual/100)
with (folder/"inflacion.csv").open("w",newline="",encoding="utf-8") as f:
    w=csv.writer(f)
    w.writerow(["year","quarter","inflation_qoq_pct","inflation_q4_q4_pct"])
    for i,rate in enumerate(quarterly):
        w.writerow([int(q["year"][i]),int(q["quarter"][i]),rate,annual[i//4] if i%4==3 else ""])

# References for 2026 only. The saved simulation starts in 2027.
# CARF pronunciamiento 20; DANE national accounts through September;
# Banco de la República October 2026 forecast and October policy decision.
reference = dict(real_gdp_index=100.,growth_pct=2.,consumption=73.2,
                 real_fx_q4=100.,total_spend=23.8,revenues=16.,primary_spend=19.9,
                 primary_deficit=3.9,deficit=7.8,debt=60.2,interest=3.9,
                 public_investment=np.nan,policy_q4=12.25)
for field, value in reference.items():
    a[field] = np.r_[value, a[field]]
years = np.r_[2026, years]
annual = np.r_[7.1, annual]
# Estimated Dec/Sep change implied by forecast Dec/Dec and observed Sep/Dec.
quarter_reference = 100 * (1.071 / 1.0574 - 1)

plt.rcParams.update({"font.size":10,"font.family":"DejaVu Sans","svg.fonttype":"none",
                     "axes.spines.top":False,"axes.spines.right":False,"axes.spines.left":False,
                     "axes.edgecolor":"#A8B5BC","axes.titleweight":"bold","axes.titlelocation":"left"})
colors=["#006D77","#AB481F","#575691"]
def panel(ax,x,title,unit,series,quarter=False):
    ax.set_title(title,pad=9)
    ax.set_ylabel(unit)
    ax.grid(axis="y",color="#DDE4E6",linewidth=.75)
    ax.set_axisbelow(True)
    for i,(label,y) in enumerate(series):
        ax.plot(x[1:],y[1:],color=colors[i],label=label,marker=["o","s","D"][i],ms=4,lw=2)
        if np.isfinite(y[0]):
            ax.plot(x[:2],y[:2],color=colors[i],lw=1.2,ls=":",zorder=1)
            ax.plot(x[0],y[0],marker=["o","s","D"][i],mfc="white",mec=colors[i],mew=1.6,ms=6)
    ax.set_xlim(x[0]-.28,x[-1]+.28)
    if title == 'Balance primario y balance total':
        ax.axhline(0,color='#59666B',linewidth=1,linestyle='--')
    if len(series)>1:
        ax.legend(loc="best",fontsize=8,framealpha=.93)
    ticks=x if quarter else [2026,2027,2029,2031,2033,2036]
    ax.set_xticks(ticks,labels=[("T4 26" if t==0 else f"T{int(t)} 27") if quarter else str(int(t)) for t in ticks])
    ax.yaxis.set_major_locator(MaxNLocator(nbins=5))
    ax.yaxis.set_major_formatter(FuncFormatter(lambda y,_: f"{y:g}".replace(".",",")))
    ax.tick_params(length=0,pad=5)
    ax.margins(x=.045,y=.16)

def figure(name,title,items):
    fig,axes=plt.subplots(2,2,figsize=(10.3,6.4))
    fig.subplots_adjust(left=.095,right=.98,bottom=.09,top=.84,wspace=.27,hspace=.58)
    fig.suptitle(title,x=.06,y=.97,ha="left",fontsize=18,fontweight="bold")
    notes = {"actividad":"Consumo 2026 observado a septiembre. PIB y cambio real con base 100.",
             "fiscal":"GNC 2026 según el CARF. Inversión pública comparable disponible desde 2027.",
             "precios":"Inflación 2026 estimada a diciembre. Tasa de política de octubre mantenida al cierre."}
    fig.text(.06,.89,"Marcador vacío: referencia 2026   ·   Marcador lleno: COFFEE desde 2027",fontsize=10)
    fig.text(.06,.015,notes[name],fontsize=9,color="#495963")
    for ax,args in zip(axes.flat,items):
        panel(ax,*args)
    for extension in ["svg","png"]:
        fig.savefig(folder/f"{name}.{extension}",dpi=140)
    plt.close(fig)

figure("actividad","Actividad y tasa de cambio real · 2026–2036",[
    (years,"PIB real","2026 = 100",[("PIB",a["real_gdp_index"])]),
    (years,"Crecimiento del PIB real","% anual",[("Crecimiento",a["growth_pct"])]),
    (years,"Consumo privado","% del PIB",[("Consumo",a["consumption"])]),
    (years,"Tasa de cambio real al cierre","2026-T4 = 100",[("Cambio real",a["real_fx_q4"])])])
figure("fiscal","Finanzas públicas · 2026–2036",[
    (years,"Ingresos y gastos","% del PIB",[("Gasto total",a["total_spend"]),("Ingresos",a["revenues"]),("Gasto primario",a["primary_spend"])]),
    (years,"Balance primario y balance total","% del PIB",[("Balance primario",-a["primary_deficit"]),("Balance total",-a["deficit"])]),
    (years,"Deuda pública al cierre","% del PIB anual",[("Deuda",a["debt"])]),
    (years,"Intereses e inversión pública","% del PIB",[("Intereses",a["interest"]),("Inversión pública",a["public_investment"])])])
quarters=np.arange(5)
figure("precios","Inflación, política monetaria y ajuste inicial",[
    (years,"Inflación al cierre","% T4 contra T4",[("Inflación",annual)]),
    (years,"Tasa de política al cierre","% efectivo anual",[("Política",a["policy_q4"])]),
    (quarters,"Inflación trimestral","% frente al trimestre previo",[("Inflación",np.r_[quarter_reference,quarterly[:4]])],True),
    (quarters,"Inversión pública trimestral","% del PIB trimestral",[("Inversión pública",np.r_[np.nan,100*q["public_investment"][:4]])],True)])
print("Inflación anual",annual.round(3),"Trimestral 2027",quarterly[:4].round(3))
