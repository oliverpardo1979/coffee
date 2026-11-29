"""Smooth the four 2027 public consumption quantities while preserving their mean."""
import json
from pathlib import Path
import sys
import numpy as np

root = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/"replication"))
from regime_disposal import DisposalTree, DisposalModel, inspect

class SpendingModel(DisposalModel):
    def residual(self,lag,x,lead,*args,spending=None,**kwargs):
        r = super().residual(lag,x,lead,*args,**kwargs)
        if spending is not None:
            cg = self.unpack(x)["cg"]
            r[-1] = np.where(spending>0,(cg-spending)/self.ss["cg"],r[-1])
        return r

class SpendingTree(DisposalTree):
    def kwargs(self):
        kw = super().kwargs()
        kw["spending"] = np.where(self.time<4,self.program[np.minimum(self.time,3)],0.)
        return kw

out = root/"outputs/bifurcation2027"
result = []
for H in (160,320):
    a = np.load(out/f"joint_resumed_{H}.npz")
    m = SpendingModel()
    tree = SpendingTree(m,a["T"],a["common"],H=H,dates=(8,),delay=8,incidence="joint")
    x,p = a["x"],a["p"]
    original = m.unpack(x[:4])["cg"]
    for fraction in (0.,.25,.5,.75,1.):
        tree.program = (1-fraction)*original+fraction*original.mean()
        x,p,logs = tree.solve_hazard(x,p,verbose=False)
        pi = 100*(m.unpack(x[:4])["Pi"]**4-1)
        check = inspect(tree,x,p)
        result.append(dict(H=H,fraction=fraction,inflation=pi.tolist(),
            mean_absolute_change=float(np.abs(np.diff(pi)).mean()),
            passed=bool(check["passed"]),residual=check["max_residual"],probability=p.tolist()))
        print(result[-1],flush=True)
        (out/"inflation_spending.json").write_text(json.dumps(result,indent=2)+"\n",encoding="utf-8")
