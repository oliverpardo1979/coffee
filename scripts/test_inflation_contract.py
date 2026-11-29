"""Local changes to the anticipated 2029 default contract, from the same 2026 state."""
import json
from pathlib import Path
import sys
import numpy as np
root = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/"replication"))
from regime_disposal import DisposalModel, DisposalTree, inspect
from long_debt_path import PathFailure

out = root/"outputs/bifurcation2027"
a = np.load(out/"joint_resumed_160.npz")
results = {}
for name,opts in [
    ("smaller_domestic_haircut",dict(domestic_multiplier=.9)),
    ("smaller_joint_haircut",dict(haircut=.45)),
    ("shorter_exclusion",dict(exclusion=7)),
    ("smaller_productivity_loss",dict(tfp_loss=.018))]:
    m = DisposalModel()
    tr = DisposalTree(m,a["T"],a["common"],H=160,dates=(8,),delay=8,incidence="joint",**opts)
    try:
        x,p,logs = tr.solve_hazard(a["x"],a["p"],verbose=False)
        pi = 100*(m.unpack(x[:4])["Pi"]**4-1)
        diag = inspect(tr,x,p)
        results[name] = dict(inflation=pi.tolist(),mean_absolute_change=float(np.abs(np.diff(pi)).mean()),
            passed=bool(diag["passed"]),residual=diag["max_residual"],probability=p.tolist())
    except (PathFailure,RuntimeError) as exc:
        results[name] = dict(failure=str(exc))
    print(name,results[name],flush=True)
    (out/"inflation_contract.json").write_text(json.dumps(results,indent=2)+"\n",encoding="utf-8")
