"""Subasta trimestral de deuda interna sobre las sendas fiscales de COFFEE."""
import argparse
import csv
import json
import math
import sys
from pathlib import Path

import numpy as np
from scipy.optimize import brentq

out = Path(__file__).resolve().parent
parser = argparse.ArgumentParser()
parser.add_argument("--repo", type=Path, default=out.parents[1])
root = parser.parse_args().repo.resolve()
sys.path.insert(0,str(root/"replication"))
from coffee_global_investment import GlobalInvestmentModel
from news_path import solve
from qz_solver import solve_qz

old = out.parent/"ajuste2028"
inputs = json.loads((out.parent/"financiamiento2027/insumos.json").read_text(encoding="utf-8"))
with (old/"trayectorias.csv").open(encoding="utf-8") as f:
    published = list(csv.DictReader(f))
m = GlobalInvestmentModel(separation=0.)
info,T,_ = solve_qz(*m.linearize())
assert info["status"]=="UNIQUE_STABLE_LOCAL_SOLUTION"
ck = np.load(root/"outputs/bifurcation2027/postponement_fullpayment_640.npz")
state=m.unpack(ck["common"])
scale=(4*state["y"]*.602+m.ag)/(state["b"]+state["Z"]*state["bgf"])
for k in ("b","bgf"):
    state[k]*=scale
initial=m.pack(state)
delta=m.deltaD
anchor_yield=.12859
coupon=(1+anchor_yield)**.25-1
duration=.25*(1+anchor_yield)**(-.75)/(delta+coupon)
cash_ratio=11.3/inputs["pib_2026"]

def path_inputs(label):
    rows=[r for r in published if r["escenario"]==label]
    fiscal=np.repeat([float(r["deficit_primario"])/100 for r in rows],4)
    H=320
    gap=np.r_[fiscal-m.dp_ss,(fiscal[-1]-m.dp_ss)*.5**(np.arange(1,H-len(fiscal)+1)/8)]
    weights=np.r_[np.zeros(len(fiscal)),np.ones(H-len(fiscal))]
    path,_=solve(m,T,ck["x"][:H],initial,gap,weights)
    x=path[:24]
    d=m.unpack(x)
    v=m.flows(np.vstack([initial,x[:-1]]),x)
    price_level=np.cumprod(d["Pi"]*m.s["G"])
    gdp=d["y"]*price_level
    gross=v["gross"]*price_level
    check=100*gross.reshape(6,4).sum(axis=1)/gdp.reshape(6,4).sum(axis=1)
    np.testing.assert_allclose(check,[float(r["financiacion_bruta"]) for r in rows],atol=4e-6)
    other=(v["dp"]+v["serviceF"]-v["fundsF"]-v["asset_netflow"])*price_level
    np.testing.assert_allclose(other+v["serviceD"]*price_level,v["fundsD"]*price_level,atol=1e-9)
    return gdp,other,price_level*v["fundsF"]

def auction(label, data, curve, slope=.37, growth=0.,cash_share=1.):
    gdp,other,foreign=data
    legacy=state["b"]
    new=0.
    cash=cash_ratio*4*state["y"]*cash_share
    elasticity=duration*slope
    assert elasticity>1
    rows=[]
    for t in range(len(gdp)):
        annual_gdp=sum(gdp[t//4*4:t//4*4+4])
        units=100/annual_gdp
        # Face and cash are nominal, with the 2026Q4 price/trend index set to one.
        reference=state["b"]*gdp[t]/state["y"]*(1+growth)**((t+1)/4)
        service=m.payD*legacy+(coupon+delta)*new
        surviving=(1-delta)*(legacy+new)
        need=other[t]+service
        assert need>0
        if curve=="exponencial":
            def price(face):
                return math.exp(-elasticity*((surviving+face)/reference-1))
            peak=reference/elasticity
        else:
            def price(face):
                return ((surviving+face)/reference)**(-elasticity)
            peak=surviving/(elasticity-1)
        maximum=peak*price(peak)
        # Preserve cash in successful auctions. Use the liquid buffer before missing a payment.
        borrowed=min(need,maximum)
        issued=peak if need>=maximum else brentq(lambda face:face*price(face)-need,0.,peak,xtol=1e-13)
        use=min(cash,max(0.,need-borrowed))
        missed=max(0.,need-borrowed-use)
        assert abs(need-borrowed-use-missed)<1e-10
        assert abs(price(issued)*issued-borrowed)<1e-10
        # Above the peak another peso of face lowers proceeds.
        assert peak*price(peak)>=max(.99*peak*price(.99*peak),1.01*peak*price(1.01*peak))
        cash-=use
        rows.append(dict(fiscal=label,curva=curve,pendiente=slope,crecimiento_extra=growth,
            caja_inicial_fraccion=cash_share,periodo=f"{2027+t//4}-T{1+t%4}",
            necesidad_total=(need+foreign[t])*units,financiacion_externa=foreign[t]*units,
            necesidad_interna=need*units,maximo_interno=maximum*units,obtenido_interno=borrowed*units,
            caja_usada=use*units,caja_final=cash*units,impago=missed*units,
            servicio_interno=service*units,precio=price(issued),
            rendimiento_pct=100*((1+(coupon+delta)/price(issued)-delta)**4-1)))
        if missed>1e-10:
            assert missed<=service+1e-9, "Separar el impago del servicio de los atrasos primarios"
            break
        legacy*=1-delta
        new=(1-delta)*new+issued
    return rows

def write(name,rows):
    with (out/name).open("w",encoding="utf-8",newline="") as f:
        writer=csv.DictWriter(f,fieldnames=rows[0])
        writer.writeheader()
        writer.writerows(rows)

details=[]
sensitivity=[]
thresholds=[]
for label in ("Sin ajuste","Ajuste creíble"):
    data=path_inputs(label)
    for curve in ("exponencial","potencia"):
        for slope in (.37,.467):
            # Boundary from complete sequential auctions; includes depletion of cash.
            def reaches_2030(g):
                history=auction(label,data,curve,slope,g)
                return len(history)>=16 and history[15]["impago"]<1e-9
            lo,hi=0.,.25
            assert reaches_2030(hi)
            if reaches_2030(lo):
                hi=0.
            else:
                for _ in range(32):
                    mid=(lo+hi)/2
                    if reaches_2030(mid):
                        hi=mid
                    else:
                        lo=mid
            thresholds.append(dict(fiscal=label,curva=curve,pendiente=slope,
                crecimiento_extra_minimo_anual_pct_hasta_2030=100*hi))
            for growth in (0.,.05,.10):
                for cash_share in (0.,1.,15.2/11.3):
                    rows=auction(label,data,curve,slope,growth,cash_share)
                    if slope==.37 and growth==0 and cash_share==1:
                        details.extend(rows)
                    last=rows[-1]
                    sensitivity.append({**{k:last[k] for k in ("fiscal","curva","pendiente",
                        "crecimiento_extra","caja_inicial_fraccion")},
                        "primera_cesacion":last["periodo"] if last["impago"]>1e-8 else "Sin cesación hasta 2032-T4",
                        "primer_faltante_pct_PIB":last["impago"]})
write("subastas.csv",details)
write("sensibilidad.csv",sensitivity)
write("umbrales.csv",thresholds)
