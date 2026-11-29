"""Annual event windows. WDI constant-price volumes and exchange rates; IMF WEO fiscal balance."""
from concurrent.futures import ThreadPoolExecutor
import csv
import json
from pathlib import Path
from urllib.request import urlopen
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

events = {"ARG": ("Argentina", 2001), "ECU": ("Ecuador", 2008),
          "GRC": ("Grecia", 2012), "LKA": ("Sri Lanka", 2022)}
codes = {"pib":"NY.GDP.MKTP.KN","consumo":"NE.CON.PRVT.KN","nominal":"PA.NUS.FCRF",
         }
out = Path(__file__).resolve().parents[1]/"outputs/historical_defaults"
out.mkdir(exist_ok=True,parents=True)

def download(code):
    url = "https://api.worldbank.org/v2/country/"+";".join(events)+"/indicator/"+code+"?format=json&date=1999:2024&per_page=500"
    with urlopen(url,timeout=40) as response:
        meta, records = json.load(response)
    assert meta["pages"] == 1
    return {(r["countryiso3code"],int(r["date"])):r["value"] for r in records}

with ThreadPoolExecutor(5) as pool:
    data=dict(zip(codes,pool.map(download,codes.values())))
with urlopen("https://www.imf.org/external/datamapper/api/v1/GGXCNL_NGDP",timeout=40) as response:
    fiscal=json.load(response)["values"]["GGXCNL_NGDP"]
with urlopen("https://www.imf.org/external/datamapper/api/v1/PCPIPCH",timeout=40) as response:
    inflation=json.load(response)["values"]["PCPIPCH"]
rows=[]
for iso,(name,event) in events.items():
    for offset in range(-2,3):
        year=event+offset
        r=dict(pais=name,anio=year,tiempo=offset)
        for key in codes:
            value=data[key].get((iso,year))
            base=data[key].get((iso,event-1))
            if key=="ipc":
                r[key]=value
            elif value is None or base is None:
                r[key]=None
            else:
                r[key]=100*(base/value if key=="reer" else value/base)
        r["deficit"]=-fiscal[iso][str(year)]
        r["ipc"]=inflation[iso][str(year)]
        # Real bilateral FX = local currency per USD times US CPI / local CPI.
        relative_prices=1.
        base_year=event-1
        for y in range(min(base_year,year)+1,max(base_year,year)+1):
            relative_prices *= (1+inflation["USA"][str(y)]/100)/(1+inflation[iso][str(y)]/100)
        r["real_usd"]=r["nominal"]*(relative_prices if year>=base_year else 1/relative_prices)
        rows.append(r)
with (out/"episodios.csv").open("w",encoding="utf-8",newline="") as f:
    writer=csv.DictWriter(f,fieldnames=rows[0]);writer.writeheader();writer.writerows(rows)
fig,axes=plt.subplots(2,3,figsize=(13,7.6),layout="constrained")
for ax,(key,title,unit) in zip(axes.flat,[
        ("pib","PIB real","Índice"),("consumo","Consumo privado real","Índice"),
        ("deficit","Déficit del gobierno general","% del PIB · positivo = déficit"),
        ("nominal","Cambio nominal frente al dólar","Índice · alza = depreciación"),
        ("real_usd","Cambio real frente al dólar","Índice bilateral · alza = depreciación"),
        ("ipc","Inflación del IPC","Variación anual, %")]):
    for (name,event),color,marker in zip(events.values(),["#125b72","#ca681f","#534094","#19825b"],["o","s","^","D"]):
        values=[r[key] for r in rows if r["pais"]==name]
        ax.plot(range(-2,3), values, label=f"{name} {event}",color=color,marker=marker,lw=2)
    ax.set_title(title,loc="left",weight="bold");ax.set_ylabel(unit,fontsize=9)
    ax.axvline(0,color="#555555",lw=.8);ax.grid(alpha=.2);ax.set_xticks(range(-2,3),["−2","−1","Evento","+1","+2"])
    ax.spines[["top","right"]].set_visible(False)
fig.suptitle("Cuatro episodios de deuda soberana · dos años antes y después",fontsize=17)
fig.legend(*axes.flat[0].get_legend_handles_labels(),loc="outside lower center",ncol=4)
fig.savefig(out/"episodios.png",dpi=145)
for row in rows:
    print(row["pais"],row["anio"],*[None if v is None else round(v,1) for v in list(row.values())[3:]])
