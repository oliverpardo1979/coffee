from pathlib import Path
import sys,json
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'replication'))
import numpy as np
from coffee_global_investment import GlobalInvestmentModel
from regime2027 import RegimeTree
OUT=ROOT/'outputs/bifurcation2027';m=GlobalInvestmentModel();T=np.load(OUT/'compliance_640.npz')['T'];rows=[]
for file in OUT.glob('external_one_*_checkpoint.npz'):
    r=np.load(file);tr=RegimeTree(m,T,r['common'],H=160,dates=(8,),delay=8,calendar=float(r['calendar']))
    d=m.unpack(r['x']);values=[]
    for name in ['mc','rk','co','cg','q','qD','qF','R','Pi']:
        k=int(np.argmin(d[name]));values.append(dict(name=name,min=float(d[name][k]),node=k,calendar_time=int(tr.time[k])))
    rows.append(dict(case=file.name,progress=float(r['progress']),p=r['p'].tolist(),
        residual=float(abs(tr.residual(r['x'],r['p'])).max()),minima=values))
(OUT/'risk_checkpoint_diagnostics.json').write_text(json.dumps(rows,indent=2),encoding='utf-8');print(json.dumps(rows,indent=2),flush=True)
