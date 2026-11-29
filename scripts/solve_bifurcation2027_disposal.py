"""Separate free-disposal extension. Same fiscal history, costs and Taylor."""
from pathlib import Path
import sys,json
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'replication'))
import numpy as np
from regime_disposal import DisposalModel,DisposalTree
from regime_validation import finish
from long_debt_path import PathFailure
OUT=ROOT/'outputs/bifurcation2027';current=np.load(OUT/'compliance_640.npz')
seed=np.load(OUT/'external_one_calendar_first_checkpoint.npz');legacy=np.load(ROOT/'outputs/news2027/corrected_legacy_160.npz')
m=DisposalModel();T=current['T'];start=legacy['common'];target=current['common'];x,p=seed['x'],seed['p'];previous=float(seed['progress'])-1.
assert abs(float(seed['calendar'])-1)<1e-9
levels=[previous]+list(np.arange(previous+.05,1.,.05))+[1.];attempts=[];tag='external_review8_disposal'
while levels:
    a=float(levels.pop(0));common=(1-a)*start+a*target;tree=DisposalTree(m,T,common,H=160,dates=(8,),delay=8)
    print('Free disposal, state intensity',a,flush=True)
    try:
        xx,pp,logs=tree.solve_hazard(x,p);x,p=xx,pp;previous=a
        attempts.append(dict(state_intensity=a,status='SOLVED',logs=logs))
        np.savez(OUT/(tag+'_checkpoint.npz'),x=x,p=p,state_intensity=a,common=common)
    except (PathFailure,RuntimeError,np.linalg.LinAlgError) as error:
        attempts.append(dict(state_intensity=a,status='NUMERICAL_FAILURE',reason=str(error),logs=getattr(error,'logs',[])))
        (OUT/(tag+'_attempts.json')).write_text(json.dumps(attempts,indent=2),encoding='utf-8')
        if a-previous<.001:raise
        levels=[(previous+a)/2,a]+levels
    (OUT/(tag+'_attempts.json')).write_text(json.dumps(attempts,indent=2),encoding='utf-8')
finish(OUT,tag,tree,x,p,'separate free-disposal extension and inherited-state continuation')
