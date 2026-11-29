"""Dos programas fiscales condicionales desde el mismo cierre colombiano de 2026."""
import argparse
import csv
import json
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
from qz_solver import solve_qz
from news_path import solve, evaluate

m = GlobalInvestmentModel(separation=0.)
info,T,_ = solve_qz(*m.linearize())
assert info["status"]=="UNIQUE_STABLE_LOCAL_SOLUTION"
ck = np.load(root/"outputs/bifurcation2027/postponement_fullpayment_640.npz")
state = m.unpack(ck["common"])
scale = (4*state["y"]*.602+m.ag)/(state["b"]+state["Z"]*state["bgf"])
for k in ("b","bgf"):
    state[k] *= scale
initial = m.pack(state)
baseline = np.array([.045,.049,.052,.049,.049,.049])
names = ["PIB","consumo","cambio_real","deficit_primario","deficit_total","deuda_neta",
         "financiacion_bruta","rendimiento_COP","rendimiento_externo","intereses_netos"]
def simulate(program,H,seed=None):
    n = 4*len(program)
    gap = np.r_[np.repeat(program,4)-m.dp_ss,
                (program[-1]-m.dp_ss)*.5**(np.arange(1,H-n+1)/8)]
    weight = np.r_[np.zeros(n),np.ones(H-n)]
    path,_ = solve(m,T,ck["x"][:H] if seed is None else seed,initial,gap,weight)
    lag = np.vstack([initial,path[:-1]])
    a = m.accounting(lag,path,gap,weight)
    v = m.flows(lag,path)
    d = m.unpack(path)
    nominal = np.cumprod(d["Pi"]*m.s["G"])
    net = d["b"]+d["Z"]*d["bgf"]-m.ag
    year = []
    for j in range(len(program)):
        sl = slice(4*j,4*j+4)
        end=4*j+3
        den = np.sum(d["y"][sl]*nominal[sl])
        def share(flow):
            return 100*np.sum(flow[sl]*nominal[sl])/den
        year.append([np.mean(d["y"][sl]),np.mean(v["c"][sl]),np.mean(d["Z"][sl]),
                     share(v["dp"]),share(v["dt"]),100*net[end]*nominal[end]/den,
                     share(v["gross"]),100*np.mean(a["domestic_yield_annual"][sl]),
                     100*np.mean(a["external_yield_annual"][sl]),share(v["dt"]-v["dp"])])
    residual = float(np.max(abs(evaluate(m,T,path,initial,gap,weight))))
    balances = float(max(np.max(abs(a[k])) for k in ("government_budget","household_budget","external_balance")))
    assert all(np.min(values)>0 for values in (v["H"],v["Hl"],v["c"],d["cg"],d["I"],d["qD"],d["qF"]))
    assert max(residual,balances)<1e-8
    year = np.array(year)
    np.testing.assert_allclose(year[:,3],100*program,atol=1e-7)
    return path,year,dict(residuo=residual,balances=balances)

def adjustment(step):
    return baseline[0]-step*np.minimum(np.arange(len(baseline)),3)

seed=None
def target(step):
    global seed
    seed,years,_ = simulate(adjustment(step),120,seed)
    print("Calibración",step,years[3,5]-years[2,5],flush=True)
    return years[3,5]-years[2,5]

step = brentq(target,.003,.035,xtol=1e-8)
programs={"Ajuste creíble":adjustment(step),"Sin ajuste":baseline}
previous=None
for horizon in (160,320):
    result={}
    for label,prog in programs.items():
        _,result[label],audit = simulate(prog,horizon)
        if label==next(iter(programs)):
            checks={}
        checks[label]=audit
        print(label,horizon,result[label][-1,5],flush=True)
    if previous is not None:
        distance=max(float(np.max(abs(result[k]-previous[k]))) for k in result)
        assert distance<.001,distance
    previous=result
assert abs(result["Ajuste creíble"][3,5]-result["Ajuste creíble"][2,5])<.005
unit=result["Sin ajuste"][0,:3].copy()
with (out/"trayectorias.csv").open("w",encoding="utf-8",newline="") as f:
    writer=csv.writer(f)
    writer.writerow(["escenario","anio",*names])
    for label,data in result.items():
        values=data.copy()
        values[:,:3] *= 100/unit
        for j,row in enumerate(values):
            writer.writerow([label,2027+j,*np.round(row,7)])
sensibilidad={}
for label,prog in programs.items():
    _,extended,_=simulate(np.r_[prog,prog[-1]],320)
    sensibilidad[label]=dict(deuda_2030=float(extended[3,5]),deuda_2032=float(extended[5,5]),
                             financiacion_2030=float(extended[3,6]))
(out/"diagnostico.json").write_text(json.dumps(dict(ajuste_anual_pp=100*step,
    sensibilidad_regla_terminal_un_anio_despues=sensibilidad,
    diferencia_horizontes=distance,solucion_local=info["status"],verificaciones=checks),
    ensure_ascii=False,indent=2),encoding="utf-8")
