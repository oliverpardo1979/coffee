"""Stress de refinanciación sobre el control fiscal de noviembre de 2026."""
import argparse
import csv
import json
import sys
from pathlib import Path

import numpy as np

here = Path(__file__).resolve().parent
parser = argparse.ArgumentParser()
parser.add_argument("--repo", type=Path, default=here.parents[1])
root = parser.parse_args().repo.resolve()
sys.path.insert(0, str(root / "replication"))
from default_diagnostics import paths, probabilities
from news_path import solve
from regime_disposal import DisposalModel, DisposalTree, inspect

base = here.parent / "financiamiento2027"
inputs = json.loads((base / "insumos.json").read_text())
with (base / "financiamiento_anual.csv").open() as stream:
    finance = next(csv.DictReader(stream))
funding_gap = .20 * float(finance["vence_heredada"]) / float(finance["PIB"])
m = DisposalModel()
ck = np.load(root / "outputs/bifurcation2027/postponement_fullpayment_640.npz")
T = ck["T"]
d = m.unpack(ck["common"])
scale = (4*d["y"]*.602+m.ag)/(d["b"]+d["Z"]*d["bgf"])
d["b"] *= scale
d["bgf"] *= scale
initial = m.pack(d)
dates = [1, 5, 9]
periods = 16

class CreditTree(DisposalTree):
    def kwargs(self):
        kw = super().kwargs()
        kw["cap"] = self.limit[self.time]
        for ids in self.branch:
            spell = ids[:self.exclusion]
            kw["cap"][spell] = np.minimum(kw["cap"][spell],
                (1-.15*self.intensity)*self.normal[self.time[spell]])
        kw["closed"][:] = 0
        return kw

def measures(path, date):
    seq = path[:periods]
    lag = np.vstack([initial, seq[:-1]])
    d = m.unpack(seq)
    cut = np.zeros(periods)
    if date is not None:
        cut[date] = tree.haircut
    v = m.default_flows(lag, seq, cut, cut)
    # Quarterly real levels in trend-adjusted units; annual nominal GDP denominator.
    nominal = np.cumprod(d["Pi"] * m.s["G"])
    ngdp = nominal * d["y"]
    result = []
    for i in range(0, periods, 4):
        ix = slice(i, i+4)
        end = i+3
        den = ngdp[ix].sum()
        debt = (d["b"]+d["Z"]*d["bgf"]-m.ag)*nominal
        result.append([np.mean(d["y"][ix]), np.mean(v["c"][ix]), np.mean(d["Z"][ix]),
                       100*np.sum(v["dt"][ix]*nominal[ix])/den, 100*debt[end]/den])
    return np.array(result)

prev = None
for H in (64, 160, 320):
    target = np.repeat(np.array(inputs["primario_pct"])/100, 4)
    gap = np.r_[target-m.dp_ss, (target[-1]-m.dp_ss)*.5**(np.arange(1,H-15)/8)]
    weight = np.r_[np.zeros(16),np.ones(H-16)]
    full, _ = solve(m,T,ck["x"][:H],initial,gap,weight)
    tree = CreditTree(m,T,initial,H=H,dates=dates,incidence="joint",
                      haircut=.10, tfp_loss=.005, availability=[.10]*len(dates))
    tree.gap, tree.weight = gap[tree.time], weight[tree.time]
    v = m.flows(np.vstack([initial,full[:-1]]),full)
    tree.limit = np.full(H, np.inf)
    tree.normal = v["gross"]/m.unpack(full)["y"]
    tree.limit[:4] = v["gross"][:4]/m.unpack(full)["y"][:4] - funding_gap
    if prev is None:
        x = full[tree.time].copy()
        p = np.zeros(len(dates))
        intensities = [.25,.5,.75,1.]
    else:
        x = full[tree.time].copy()
        for new, old in zip([np.arange(H),*tree.branch], segments):
            x[new[:len(old)]] = old
        intensities = [1.]
    for intensity in intensities:
        tree.intensity = intensity
        x,p,_ = tree.solve_hazard(x,p,verbose=False)
        print(H,intensity,p,flush=True)
    audit = inspect(tree,x,p)
    assert audit["passed"], audit
    segments = [x[:H].copy(),*[x[ids].copy() for ids in tree.branch]]
    branch = np.array([measures(a,b) for a,b in zip(paths(tree,x),[None,*dates])])
    mass = probabilities(tree,p)
    assert np.isclose(mass.sum(),1.)
    mean = np.average(branch,axis=0,weights=mass)
    if prev is not None:
        diff = float(np.max(abs(mean-prev)))
    prev = mean
assert diff < 1e-4, diff
control = measures(full,None)
original = json.loads((base/"control_coffee.json").read_text())["annual"]
for i,row in enumerate(original):
    np.testing.assert_allclose(control[i,[0,1,4]], [row["Y"],row["C"],100*row["net_debt"]],atol=1e-7)
labels = ["Pago íntegro","Estrés (media)","Estrés sin default",
          *[f"Default {2027+t//4}-T{1+t%4}" for t in dates]]
with (here/"trayectorias.csv").open("w",encoding="utf-8",newline="") as f:
    out = csv.writer(f)
    out.writerow(["escenario","anio","PIB_indice","consumo_indice","cambio_real_indice",
                  "deficit_total_pct_PIB","deuda_neta_pct_PIB"])
    for label, values in zip(labels,[control,mean,*branch]):
        normalized = values.copy()
        normalized[:,:3] *= 100/control[0,:3]
        for i,row in enumerate(normalized):
            out.writerow([label,2027+i,*row])
lag,_ = tree.arrays(x)
kw = tree.kwargs()
v = m.default_flows(lag,x,kw["hD"],kw["hF"])
gross = (np.maximum(v["fundsD"],0)+np.maximum(v["fundsF"],0))/m.unpack(x)["y"]
slack = (kw["cap"]-gross)[np.isfinite(kw["cap"])]
assert np.min(slack)>-1e-8
(here/"diagnostico.json").write_text(json.dumps(dict(
    fechas=dates, oportunidad=.10, quita=tree.haircut, acceso_restringido_trimestres=tree.exclusion,
    brecha_pib=funding_gap, probabilidad_condicional=p.tolist(),
    masas_supervivencia_y_default=mass.tolist(), nodos_tope_activo=int(sum(abs(slack)<1e-7)),
    diferencia_horizontes=diff,auditoria=audit),indent=2),encoding="utf-8")
