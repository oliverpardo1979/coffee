"""Report first-default timing and prices when the 2027 news arrives."""
import json
from pathlib import Path
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "replication"))
from regime_disposal import DisposalModel

out = ROOT / "outputs/bifurcation2027"
model = DisposalModel()
comparison = {}
for label in ("joint_resumed", "joint_three_reviews"):
    checks = json.loads((out / f"{label}_summary.json").read_text())
    assert checks["status"] == "PASS_FINITE_REVIEW_CREDIBILITY_REGIME"
    with np.load(out / f"{label}_640.npz") as data:
        x, common, dates, hazards = (data[k] for k in ("x", "common", "dates", "p"))
    if not comparison:
        inherited = common.copy()
    np.testing.assert_array_equal(inherited, common)
    survival = 1.
    events = []
    for t, hazard in zip(dates, hazards):
        events.append(dict(quarter=f"{2027+t//4}Q{t%4+1}", conditional=float(hazard),
                           first_default=float(survival * hazard)))
        survival *= 1 - hazard
    assert abs(survival + sum(e["first_default"] for e in events) - 1) < 1e-12
    state = model.unpack(x[0])
    comparison[label] = dict(events=events, no_default=float(survival),
                             news_qF=float(state["qF"]), news_qD=float(state["qD"]),
                             news_consumption=float(model.flows(common, x[0])["c"]),
                             max_residual=checks["diagnostic"]["max_residual"])
text = json.dumps(comparison, indent=2)
(out / "joint_review_comparison.json").write_text(text + "\n", encoding="utf-8")
print(text)
