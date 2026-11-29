"""Continue the saved joint-default branch, preserving the original checkpoint."""
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "replication"))
import numpy as np
from long_debt_path import PathFailure
from regime_disposal import DisposalModel, DisposalTree
from regime_validation import finish

source = ROOT / "outputs/bifurcation2027"
output = source / "joint_resume"
output.mkdir(exist_ok=True)
saved = output / "checkpoint.npz"
with np.load(saved if saved.exists() else source / "joint_review8_disposal_checkpoint.npz") as seed:
    x, p, progress, common = (seed[k] for k in ("x", "p", "progress", "common"))
progress = float(progress)
with np.load(source / "external_review8_disposal_checkpoint.npz") as external:
    initial = external["common"]
with np.load(source / "compliance_640.npz") as compliance:
    terminal, target = compliance["T"], compliance["common"]
model = DisposalModel()

def game(value):
    weight = max(value - 1, 0.)
    state = (1 - weight) * initial + weight * target
    return DisposalTree(model, terminal, state, H=160, dates=(8,), delay=8,
                        incidence="joint", domestic_multiplier=min(value, 1.))

tree = game(progress)
np.testing.assert_array_equal(common, tree.common)
error = float(np.max(np.abs(tree.residual(x, p))))
assert error < 1e-8, error
print("Restart verified", progress, error, flush=True)
step = 0.005
while progress < 2:
    boundary = 1. if progress < 1. else 2.
    value = min(progress + step, boundary)
    tree = game(value)
    try:
        xx, pp, logs = tree.solve_hazard(x, p, verbose=False)
    except (PathFailure, np.linalg.LinAlgError) as exc:
        record = dict(value=value, status="failed", reason=str(exc))
        step /= 2
    else:
        temp = output / "next.npz"
        np.savez(temp, x=xx, p=pp, progress=value, common=tree.common)
        temp.replace(saved)
        progress, x, p = value, xx, pp
        record = dict(value=value, status="solved", residual=logs[-1]["economic_residual"])
        step = min(step * 1.5, 0.05)
    print(record, flush=True)
    with (output / "attempts.jsonl").open("a", encoding="utf-8") as log:
        log.write(json.dumps(record) + "\n")
    if step < 1e-5:
        raise SystemExit("Continuation stalled; checkpoint retained")
finish(source, "joint_resumed", tree, x, p, "joint incidence, restarted continuation")
