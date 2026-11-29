"""Compare joint default at 2029Q1 with an adjacent three-quarter review window."""
from pathlib import Path
import sys
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "replication"))
from regime_disposal import DisposalModel, DisposalTree
from regime_validation import finish

out = ROOT / "outputs/bifurcation2027"
dates = (7, 8, 9)
with np.load(out / "joint_resumed_160.npz") as control:
    x, p, T, common = (control[k] for k in ("x", "p", "T", "common"))
model = DisposalModel()
H = 160
single = DisposalTree(model, T, common, H=H, dates=(8,), delay=8, incidence="joint")
assert np.max(np.abs(single.residual(x, p))) < 2e-8
tree = DisposalTree(model, T, common, H=H, dates=dates, delay=8, incidence="joint")
default = x[H:]
guess = np.vstack([x[:H]] + [
    np.vstack((default, T @ default[-1]))[:H-date] for date in dates])
probability = np.array([0., p[0], 0.])
# Start with the two additional opportunities disabled, then turn them on.
for availability in (0., .1, .25, .5, .75, .9, .99, 1.):
    tree.availability[:] = (availability, 1., availability)
    print("Opportunity availability", availability, flush=True)
    guess, probability, logs = tree.solve_hazard(guess, probability)
    if availability == 0.:
        np.testing.assert_allclose(guess[:H], x[:H], atol=1e-7, rtol=0.)
        np.testing.assert_allclose(probability, [0., p[0], 0.], atol=1e-8, rtol=0.)
finish(out, "joint_three_reviews", tree, guess, probability, "adjacent reviews around 2029Q1")
