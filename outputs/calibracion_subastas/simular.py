"""Contraste trimestral de las necesidades COFFEE con fondos observados y posturas."""
import csv
import json
import sys
from collections import defaultdict
from pathlib import Path
import numpy as np

out=Path(__file__).resolve().parent
root=Path(sys.argv[1]).resolve() if len(sys.argv)>1 else out.parents[1]
sys.path.insert(0,str(root/"replication"))
from coffee_global_investment import GlobalInvestmentModel
from news_path import solve
from qz_solver import solve_qz

def read(file):
    with file.open(encoding="utf8") as f:
        return list(csv.DictReader(f))
def write(file,rows):
    with (out/file).open("w",encoding="utf8",newline="") as f:
        w=csv.DictWriter(f,fieldnames=rows[0]);w.writeheader();w.writerows(rows)

ins=json.loads((out.parent/"financiamiento2027/insumos.json").read_text(encoding="utf8"))
gdp26=ins["pib_2026"]
observed=read(out/"subastas_observadas.csv")
competitive=[r for r in observed if r["operacion"]=="SUBASTA"]
def total(rows,k):
    return sum(float(r[k]) for r in rows)
accepted=total(observed,"aprobado")
unfilled=total(competitive,"recibido")-total(competitive,"aprobado")
annualize=1.2/gdp26
direct=.015  # colocaciones directas ejecutadas 2025, Hacienda
bonds=(4.95+5.20)*3.18299/gdp26 # USD miles de millones a billones COP
official=.006 # desembolsos multilaterales y bilaterales, 2025, % PIB
external=bonds+official
cash26=11.3/gdp26
report={}
for group in ("TCO","COP","UVR"):
    rows=[r for r in competitive if r["instrumento"]==group]
    report[group]=dict(jornadas=len(set(r["fecha"] for r in rows)),
        efectivo_adjudicado=total(rows,"aprobado"),efectivo_posturas=total(rows,"recibido"),
        corte_min=min(float(r["corte_pct"]) for r in rows),corte_max=max(float(r["corte_pct"]) for r in rows))
report.update(efectivo_total_con_no_competitivas=accepted,posturas_sin_adjudicar=unfilled,
    tes_anualizados_pct=100*accepted*annualize,directas_pct=100*direct,
    externo_pct=100*external,caja_2026_pct=100*cash26)
stages=[r for r in read(out.parent/"ajuste2028/trayectorias.csv") if r["escenario"]=="Sin ajuste"]
m=GlobalInvestmentModel(separation=0.)
info,T,_=solve_qz(*m.linearize())
assert info["status"]=="UNIQUE_STABLE_LOCAL_SOLUTION"
ck=np.load(root/"outputs/bifurcation2027/postponement_fullpayment_640.npz")
d=m.unpack(ck["common"])
scale=(4*d["y"]*.602+m.ag)/(d["b"]+d["Z"]*d["bgf"])
for k in ("b","bgf"):
    d[k]*=scale
initial=m.pack(d)
targets=np.repeat([float(r["deficit_primario"])/100 for r in stages],4)
gap=np.r_[targets-m.dp_ss,(targets[-1]-m.dp_ss)*.5**(np.arange(1,297)/8)]
x,_=solve(m,T,ck["x"][:320],initial,gap,np.r_[np.zeros(24),np.ones(296)])
x=x[:24]
v=m.flows(np.vstack([initial,x[:-1]]),x)
ds=m.unpack(x)
prices=np.cumprod(ds["Pi"]*m.s["G"])
annual_gdp=(ds["y"]*prices).reshape(6,4).sum(axis=1)
needs=v["gross"]*prices
service=(v["serviceD"]+v["serviceF"])*prices
np.testing.assert_allclose(100*needs.reshape(6,4).sum(axis=1)/annual_gdp,
    [float(r["financiacion_bruta"]) for r in stages],atol=4e-6)
def cash_test(fraction,ext,calendar="uniforme",extra_sessions=0.,prefund=False):
    if calendar=="uniforme":
        ext_weights=np.ones(4)/4
    else:
        # Only the commercial bond portion is concentrated in Q1 and Q4.
        ext_weights=(bonds*np.array([4.95/10.15,0,0,5.2/10.15])+official/4)/external
    buffer=4*d["y"]*cash26
    rows=[]
    for t,need in enumerate(needs):
        den=annual_gdp[t//4]
        internal=(direct+(1+extra_sessions)*annualize*(accepted+fraction*unfilled))*den/4
        intl=ext*ext_weights[t%4]*den
        funding=internal+intl if prefund else min(need,internal+intl)
        use=min(buffer,max(0.,need-funding))
        saving=max(0.,funding-need)
        missed=max(0.,need-funding-use)
        buffer+=saving-use
        assert np.isclose(need+saving,funding+use+missed) and missed<=service[t]+1e-10
        rows.append(dict(periodo=f"{2027+t//4}-T{1+t%4}",necesidad=100*need/den,
            oferta_interna=100*internal/den,oferta_externa=100*intl/den,
            fondos_obtenidos=100*funding/den,ahorro_caja=100*saving/den,uso_caja=100*use/den,caja_final=100*buffer/den,
            obligacion_impaga=100*missed/den,servicio_exigible=100*service[t]/den))
        if missed>1e-10:break
    return rows
cases=[]
records=[]
for f in (0,.25,.5,.75,1.):
    for ext_name,ext in [("ejecutado_2025",.023),("bonos_2026_mas_creditos_2025",external),("PGN_2027",87.7/2100)]:
        for calendar in (["uniforme","bonos_T1_T4"] if ext_name=="bonos_2026_mas_creditos_2025" else ["uniforme"]):
            dates=cash_test(f,ext,calendar)
            last=dates[-1]
            case=dict(posturas_extra=f,externo=ext_name,calendario=calendar)
            cases.append({**case,"capacidad_anual_pct":100*(direct+annualize*(accepted+f*unfilled)+ext),
                "primera_cesacion":last["periodo"] if last["obligacion_impaga"]>1e-8 else "Sin cesación a 2032-T4",
                "primer_impago_pct_PIB":last["obligacion_impaga"]})
            records.extend([{**case,**row} for row in dates])
write("corridas.csv",cases)
write("caja.csv",records)
monthly=defaultdict(float)
for r in observed:
    monthly[int(r["fecha"][5:7])]+=float(r["aprobado"])
hot,start=max((sum(monthly[k] for k in range(i,i+3)),i) for i in range(1,9))
report["periodo_de_mayor_colocacion"]=[start,start+2]
report["colocado_tres_meses_billones"]=hot
extra=hot*4/(1.2*accepted)-1
tests=[]
for f,expansion in [(0,0),(.5,0),(1,0),(0,extra)]:
    for prefund in (False,True):
        path=cash_test(f,external,"bonos_T1_T4",expansion,prefund)
        last=path[-1]
        tests.append(dict(extra_posturas=f,expansion=expansion,prefinancia=prefund,
            capacidad_anual_pct=100*(direct+external+(1+expansion)*annualize*(accepted+f*unfilled)),
            primer_impago=last["periodo"] if last["obligacion_impaga"]>1e-8 else "Sin cesación a 2032-T4"))
write("ventanas_y_prefinanciacion.csv",tests)
report["fraccion_extra_para_cubrir_2030_sin_caja"]=(float(stages[3]["financiacion_bruta"])/100-
    direct-accepted*annualize-external)/(unfilled*annualize)
report["multiplicador_jornadas_para_2030_con_todas_las_posturas"]=(float(stages[3]["financiacion_bruta"])/100-
    direct-external)/((accepted+unfilled)*annualize)
(out/"calibracion.json").write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding="utf8")
