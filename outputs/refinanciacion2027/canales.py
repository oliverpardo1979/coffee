"""Aísla la quita inesperada en el nodo de decisión de 2027-T2."""
import json
from pathlib import Path
import runpy
import numpy as np

here = Path(__file__).resolve().parent
r = runpy.run_path(str(here/"simular.py"))
m, tree, x, initial, T = (r[k] for k in ["m","tree","x","initial","T"])
from news_path import solve
ids = tree.branch[0]
kw = {k:v[ids].copy() for k,v in tree.kwargs().items()}
gap, weight = kw.pop("gap"), kw.pop("feedback_weight")
class Conditional:
    names = m.names
    def residual(self, lag, current, lead, **fiscal):
        return m.residual(lag,current,lead,**kw,**fiscal)

common = x[0]
seed = x[ids].copy()
zero = seed
for cut in (.10,.05,0.):
    kw["hD"][0] = kw["hF"][0] = cut
    zero, log = solve(Conditional(),T,zero,common,gap,weight)
    if cut == .10:
        np.testing.assert_allclose(zero,seed,atol=1e-8)
    print("quita", cut, log[-1]["max_scaled_residual"],flush=True)

def accounts(seq,cut):
    d = m.unpack(seq)
    h = np.array([0.,cut,0.,0.])
    v = m.default_flows(np.vstack([initial,seq[:-1]]),seq,h,h)
    values = dict(PIB=d["y"],consumo=v["c"],consumo_publico=d["cg"],
                  compras_publicas=v["pdF"]*(d["cg"]+d["ig"]),
                  inversion=v["pI"]*d["I"],exportaciones_netas=v["tb"],
                  recaudo=v["rec"],gasto_primario=v["gp"],
                  primario=v["dp"],servicio=v["serviceD"]+v["serviceF"],
                  intereses=v["couponD"]+v["couponF"],colocacion=v["fundsD"]+v["fundsF"],
                  activos=v["asset_netflow"],quita=v["writeoffD"]+v["writeoffF"])
    np.testing.assert_allclose(values["PIB"],values["consumo"]+values["inversion"]+
                               values["compras_publicas"]+values["exportaciones_netas"],atol=1e-8)
    np.testing.assert_allclose(values["primario"]+values["servicio"],
                               values["colocacion"]+values["activos"],atol=1e-8)
    return {k:v.tolist() for k,v in values.items()}
out = {"paga":accounts(x[:4],0), "quita10":accounts(np.vstack([common,seed[:3]]),.10),
       "quita0":accounts(np.vstack([common,zero[:3]]),0),
       "residuo_contrafactual":log[-1]["max_scaled_residual"]}
(here/"canales_2027.json").write_text(json.dumps(out,indent=2),encoding="utf-8")
