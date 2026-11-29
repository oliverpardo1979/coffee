"""Price and marginal-cost diagnostics for the 2027 single-review experiment."""
import json
from pathlib import Path
import sys
import numpy as np

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / "replication"))
from regime_disposal import DisposalModel, DisposalTree, inspect
from qz_solver import solve_qz

out = root / "outputs/bifurcation2027"
def stats(model, x):
    inflation = 100 * (model.unpack(x[:4])["Pi"]**4 - 1)
    return dict(inflation=inflation.tolist(), mean_absolute_change=float(np.abs(np.diff(inflation)).mean()))

def decomposition(model, x, common):
    # 2027 is strictly before the first review. Each node has a unique successor.
    d, lag, lead = [model.unpack(a) for a in (x[:4], np.vstack([common,x[:3]]), x[1:5])]
    v, vn = model.core.derive(d, lag), model.core.derive(lead,d)
    s, p = model.s, model.p
    discount = s["beta"] * vn["lam"] / (v["lam"] * lead["Pi"] * s["G"]**p["sigma"])
    scale = v["N"] / ((1-p["alpha_k"]-p["alpha_Md"])*d["yd"]*d["pd"])
    static = scale*d["w"]
    current = static*p["zeta_N"]*((v["hn"]-1)**2/2 + v["hn"]*(v["hn"]-1))
    future = -scale*discount*p["zeta_N"]*lead["Pi"]*s["G"]*lead["w"]*vn["hn"]**2*(vn["hn"]-1)
    mc = d["mc"]/d["pd"]
    np.testing.assert_allclose(static+current+future, mc, atol=1e-8)
    markup = 1-p["theta_d"]+p["theta_d"]*mc
    forward = discount*p["zeta_d"]*vn["ad"]*(vn["ad"]-1)*lead["Pi"]*s["G"]*lead["pd"]*lead["yd"]/(d["pd"]*d["yd"])
    np.testing.assert_allclose(markup+forward, p["zeta_d"]*v["ad"]*(v["ad"]-1), atol=1e-8)
    return {k:a.tolist() for k,a in dict(employment_pct=100*(v["N"]/model.core.steady_derived["N"]-1),
        domestic_inflation=100*(d["pid"]**4-1), imported_inflation=100*(d["pif"]**4-1),
        static_unit_labor_cost=static, current_adjustment=current, expected_adjustment=future,
        marginal_cost_over_price=mc, phillips_current=markup, phillips_forward=forward).items()}

data = np.load(out/"joint_resumed_160.npz")
x, prob, common = (data[k] for k in ("x","p","common"))
m = DisposalModel()
result = {"baseline":stats(m,x), "labor_cost":decomposition(m,x,common),
          "full_payment":stats(m,np.load(out/"postponement_fullpayment_640.npz")["x"]),
          "compliance":stats(m,np.load(out/"compliance_640.npz")["x"][28:]), "sensitivity":{}}
for parameter in ["zeta_N","zeta_Md","iota_d","phi_pi","zeta_d"]:
    m = DisposalModel()
    m.p[parameter] *= .9
    info,T,_ = solve_qz(*m.linearize())
    assert info["status"]=="UNIQUE_STABLE_LOCAL_SOLUTION",info["status"]
    tree = DisposalTree(m,T,common,H=160,dates=(8,),delay=8,incidence="joint")
    xx,pp,logs = tree.solve_hazard(x,prob,verbose=False)
    check = inspect(tree,xx,pp)
    result["sensitivity"][parameter] = dict(**stats(m,xx), parameter_value=m.p[parameter],
        residual=check["max_residual"], passed=bool(check["passed"]), default_probability=pp.tolist())
    print(parameter,result["sensitivity"][parameter],flush=True)
(out/"inflation_diagnostic.json").write_text(json.dumps(result,indent=2)+"\n",encoding="utf-8")
