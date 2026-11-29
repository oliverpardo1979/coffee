"""Continue the crisis root as adjustment costs for both variable inputs fall."""
import json
from pathlib import Path
import sys
import numpy as np
root = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/"replication"))
from regime_disposal import DisposalModel, DisposalTree, inspect
from qz_solver import solve_qz
from long_debt_path import PathFailure

out = root/"outputs/bifurcation2027"
a = np.load(out/"joint_resumed_160.npz")
x, p = a["x"], a["p"]
records = []
for factor in (.8,.6,.4,.2,0.):
    m = DisposalModel()
    for key in ("zeta_N","zeta_Md"):
        m.p[key] *= factor
    info,T,_ = solve_qz(*m.linearize())
    record = dict(factor=factor,terminal=info["status"])
    if T is not None:
        tr = DisposalTree(m,T,a["common"],H=160,dates=(8,),delay=8,incidence="joint")
        try:
            x,p,logs = tr.solve_hazard(x,p,verbose=False)
            pi = 100*(m.unpack(x[:4])["Pi"]**4-1)
            diag = inspect(tr,x,p)
            record.update(inflation=pi.tolist(),mean_absolute_change=float(np.abs(np.diff(pi)).mean()),
                passed=bool(diag["passed"]),residual=diag["max_residual"],probability=p.tolist())
        except (PathFailure,RuntimeError) as exc:
            record.update(failure=str(exc))
    records.append(record)
    (out/"inflation_input_adjustment.json").write_text(json.dumps(records,indent=2)+"\n",encoding="utf-8")
    print(record,flush=True)
    if not record.get("passed"):
        break
