"""Control de pago integro con el solver no lineal de COFFEE."""
import argparse
import json
import sys
from pathlib import Path
import numpy as np

here = Path(__file__).resolve().parent
parser = argparse.ArgumentParser()
parser.add_argument("--repo", type=Path, default=here.parents[1])
root = parser.parse_args().repo.resolve()
sys.path.insert(0, str(root / "replication"))
from coffee_global_investment import GlobalInvestmentModel
from news_program import annual_observables, path_check
from news_path import solve

data = json.loads((here / "insumos.json").read_text())
model = GlobalInvestmentModel()
checkpoint = np.load(root / "outputs/bifurcation2027/postponement_fullpayment_640.npz")
state = model.unpack(checkpoint["common"])
# Reescala ambos saldos en la misma proporcion, preservando la composicion.
gross = state["b"] + state["Z"] * state["bgf"]
scale = (4 * state["y"] * data["deuda_neta_pct_2026"] / 100 + model.ag) / gross
for instrument in ["b", "bgf"]:
    state[instrument] *= scale
initial = model.pack(state)
transition = checkpoint["T"]
target = np.repeat(np.array(data["primario_pct"]) / 100, 4)
previous = None
for horizon in (160, 320):
    gap = np.zeros(horizon)
    feedback = np.ones(horizon)
    gap[:16] = target - model.dp_ss
    feedback[:16] = 0
    # La regla estabilizadora de COFFEE se reactiva desde 2031.
    gap[16:] = (target[-1] - model.dp_ss) * 0.5 ** (np.arange(1, horizon-15) / 8)
    seed = checkpoint["x"][:horizon].copy()
    if previous is not None:
        seed[:len(previous)] = previous
    path, _ = solve(model, transition, seed, initial, gap, feedback)
    audit = path_check(model, transition, path, initial, gap, feedback)
    assert audit["passed"], audit
    if previous is not None:
        difference = float(np.max(np.abs(previous[:16] - path[:16])))
        assert difference < 1e-5, difference
    previous = path
annual = annual_observables(model, path[:16], initial, start=2027)
assert np.max(np.abs([row["primary_deficit"] - target[4*i] for i, row in enumerate(annual)])) < 1e-8
result = dict(quarterly_debt_proxy=0.602, initial_stock_scale=float(scale),
              horizon_difference=difference, audit=audit, annual=annual)
(here / "control_coffee.json").write_text(json.dumps(result, indent=2) + "\n")
