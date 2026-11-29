"""COFFEE: dos trayectorias condicionales con obligaciones vencidas en su moneda."""
import argparse
import csv
import json
import sys
from pathlib import Path
import numpy as np

out = Path(__file__).resolve().parent
parser = argparse.ArgumentParser()
parser.add_argument("--repo", type=Path, default=out.parents[1])
root = parser.parse_args().repo.resolve()
sys.path.insert(0, str(root / "replication"))
from coffee_global_investment import GlobalInvestmentModel
from news_path import solve, evaluate

m = GlobalInvestmentModel()
ck = np.load(root / "outputs/bifurcation2027/postponement_fullpayment_640.npz")
T = ck["T"]
d = m.unpack(ck["common"])
scale = (4*d["y"]*.602+m.ag)/(d["b"]+d["Z"]*d["bgf"])
for k in ["b","bgf"]:
    d[k] *= scale
initial = m.pack(d)
delay = 4
primary = np.array([.045,.049,.052,.049])

def accounts(path, constrained):
    lag = np.vstack([initial,path[:-1]])
    d = m.unpack(path)
    v = m.flows(lag,path)
    # Domestic nominal units per trend-adjusted unit, and equivalent for USD.
    dom = np.cumprod(d["Pi"]*m.s["G"])
    foreign = (m.s["Pistar"]*m.s["G"])**np.arange(1,len(path)+1)
    factor = np.column_stack([dom, foreign/d["Z"]])
    service = np.column_stack([v["serviceD"],v["serviceF"]])
    coupons = np.column_stack([v["couponD"],v["couponF"]])
    amort = v["amortD"]+v["amortF"]
    need = v["dp"]+service.sum(axis=1)-v["asset_netflow"]
    # Market rolls principal and finances half of positive net borrowing in 2027.
    cap = amort+.5*np.maximum(need-amort,0)
    unpaid = np.zeros(len(path))
    if constrained:
        unpaid[:4] = np.maximum(need[:4]-cap[:4],0)/service[:4].sum(axis=1)
    assert np.all((0<=unpaid)&(unpaid<=1)), "Insufficient resources even after suspending all service"
    new = service*unpaid[:,None]*factor
    accrued_coupon = coupons*unpaid[:,None]*factor
    def delayed(a):
        return np.vstack([np.zeros((delay,2)),a[:-delay]])
    cured = delayed(new)
    relief = (new-cured)/factor
    interest_relief = ((accrued_coupon-delayed(accrued_coupon))/factor).sum(axis=1)
    stock = np.cumsum(new-cured,axis=0)/factor
    # Value of one nominal unit received four quarters late, without penalty.
    discount = np.ones((len(path),2))
    for t in range(4):
        discount[t] = [1/np.prod(d["R"][t:t+delay]),m.funding_rate**(-delay)]
    loss = unpaid[:,None]*(1-discount)
    return dict(d=d,v=v,lag=lag,dom=dom,stock=stock,cap=cap,unpaid=unpaid,
                relief=relief,interest_relief=interest_relief,new=new/factor,cured=cured/factor,
                loss_next=np.vstack([loss[1:],np.zeros((1,2))]),need=need,
                face_error=float(np.max(abs((new.sum(axis=0)-cured.sum(axis=0))/factor[0]))))

class Arrears:
    names = m.names
    def __init__(self,a):
        self.a = a
    def residual(self,lag,x,lead,**kwargs):
        a = self.a
        r = m.residual(lag,x,lead,**kwargs)
        rd,rf = a["relief"].T
        r[m.row["Ricardian_budget"]] += rd
        r[m.row["domestic_debt_flow"]] += rd/m.s["b"]
        r[m.row["foreign_public_debt_flow"]] -= (rd+rf)/.03
        d,n = m.unpack(x),m.unpack(lead)
        v = m.core.derive(d,m.unpack(lag))
        vn = m.core.derive(n,d)
        sdf = m.s["beta"]*vn["lam"]/(v["lam"]*n["Pi"]*m.s["G"]**m.p["sigma"])
        ld,lf = a["loss_next"].T
        r[-3] += sdf*m.payD*ld
        r[-2] += m.payF*lf/m.funding_rate
        return r

def summarize(path,a):
    d,v,nom = a["d"],a["v"],a["dom"]
    y = d["y"]
    debt = d["b"]+d["Z"]*d["bgf"]-m.ag+a["stock"].sum(axis=1)
    cash = v["dt"]-a["interest_relief"]
    quarterly,annual = [],[]
    for t in range(16):
        j = t//4*4
        den = sum(y[j:j+4]*nom[j:j+4])
        quarterly.append([y[t],v["c"][t],d["Z"][t],100*v["dt"][t]/y[t],
            100*cash[t]/y[t],100*debt[t]*nom[t]/den,100*a["stock"][t].sum()*nom[t]/den,
            100*a["new"][t].sum()*nom[t]/den,100*a["cured"][t].sum()*nom[t]/den,
            100*a["unpaid"][t],100*(a["need"][t]-a["relief"][t].sum())*nom[t]/den])
        if t%4==3:
            sl=slice(j,j+4)
            annual.append([np.mean(y[sl]),np.mean(v["c"][sl]),np.mean(d["Z"][sl]),
                100*sum(v["dt"][sl]*nom[sl])/den,100*sum(cash[sl]*nom[sl])/den,
                *quarterly[-1][5:7],sum(row[7] for row in quarterly[-4:]),
                sum(row[8] for row in quarterly[-4:]),sum(row[10] for row in quarterly[-4:])])
    return np.array(quarterly),np.array(annual)

def check(path,a,model):
    res = np.max(abs(evaluate(model,T,path,initial,gap,weight)))
    raw = m.audit(a["lag"],path)
    rd,rf = a["relief"].T
    balances = [raw["government"]-rd-rf,raw["household"]+rd,raw["external_balance"]-rf]
    err = max(float(max(abs(b))) for b in balances)
    assert max(res,err,a["face_error"]) < 1e-8, (res,err)
    np.testing.assert_allclose(a["v"]["dp"][:16]/a["d"]["y"][:16],np.repeat(primary,4),atol=1e-9)
    return dict(residuo=float(res),balances=err,conservacion_nominal=a["face_error"])

previous = None
for H in (160,320):
    gap = np.r_[np.repeat(primary,4)-m.dp_ss,(primary[-1]-m.dp_ss)*.5**(np.arange(1,H-15)/8)]
    weight = np.r_[np.zeros(16),np.ones(H-16)]
    full,_ = solve(m,T,ck["x"][:H],initial,gap,weight)
    path = full.copy()
    for it in range(45):
        a = accounts(path,True)
        model = Arrears(a)
        error = np.max(abs(evaluate(model,T,path,initial,gap,weight)))
        if error < 2e-10:
            break
        path,_ = solve(model,T,path,initial,gap,weight,tol=8e-12)
    a = accounts(path,True)
    receipts = a["v"]["fundsD"]+a["v"]["fundsF"]
    assert np.max(receipts[:4]-a["cap"][:4]) < 1e-8
    results = {}
    for label,z,data,model in [("Pago íntegro",full,accounts(full,False),m),
                               ("Cesación posible",path,a,Arrears(a))]:
        results[label] = (summarize(z,data),check(z,data,model))
    cur = np.array([v[0][1] for v in results.values()])
    if previous is not None:
        diff = float(np.max(abs(cur-previous)))
        assert diff<.001,diff
    previous = cur
    print(H,it,error,flush=True)

base=results["Pago íntegro"][0][1][0,:3].copy()
labels=["PIB","consumo_privado","tipo_cambio_real","deficit_causado","deficit_caja",
        "deuda_neta_con_atrasos","atrasos","entra_en_mora","pago_de_atrasos"]
for i,name in enumerate(["trimestral","anual"]):
    with (out/(name+".csv")).open("w",encoding="utf-8",newline="") as f:
        writer=csv.writer(f)
        writer.writerow(["escenario","periodo",*labels,*(["servicio_impago_pct"] if i==0 else []),"financiacion_caja"])
        for label,(tables,_) in results.items():
            for j,row in enumerate(tables[i]):
                row=row.copy()
                row[:3] *= 100/base
                period=f"{2027+j//4}-T{j%4+1}" if i==0 else str(2027+j)
                writer.writerow([label,period,*np.round(row,8)])
(out/"verificacion.json").write_text(json.dumps(dict(horizontes=[160,320],diferencia=diff,
    escenarios={k:v[1] for k,v in results.items()}),indent=2,ensure_ascii=False),encoding="utf-8")
