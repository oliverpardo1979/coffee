"""Joint restructuring sensitivity, distinct from external-only default."""
from pathlib import Path
import sys,json
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'replication'))
import numpy as np
from regime_disposal import DisposalModel,DisposalTree
from regime_validation import finish
from long_debt_path import PathFailure
OUT=ROOT/'outputs/bifurcation2027';current=np.load(OUT/'compliance_640.npz');seed=np.load(OUT/'external_review8_disposal_checkpoint.npz')
start=seed['common'];target=current['common'];m=DisposalModel();x,p=seed['x'],seed['p'];T=current['T']
previous=0.;levels=[0.,.05,.1,.25,.5,.75,1.,1.25,1.5,1.75,2.];attempts=[];tag='joint_review8_disposal'
while levels:
    value=float(levels.pop(0));domestic=min(value,1.);a=max(value-1,0.);common=(1-a)*start+a*target
    tree=DisposalTree(m,T,common,H=160,dates=(8,),delay=8,incidence='joint',domestic_multiplier=domestic)
    print('Joint restructuring',value,'domestic multiplier',domestic,flush=True)
    try:
        xx,pp,logs=tree.solve_hazard(x,p);x,p=xx,pp;previous=value
        attempts.append(dict(progress=value,domestic_multiplier=domestic,status='SOLVED',logs=logs))
        np.savez(OUT/(tag+'_checkpoint.npz'),x=x,p=p,progress=value,common=common)
    except (PathFailure,RuntimeError,np.linalg.LinAlgError) as error:
        attempts.append(dict(progress=value,status='NUMERICAL_FAILURE',reason=str(error),logs=getattr(error,'logs',[])))
        (OUT/(tag+'_attempts.json')).write_text(json.dumps(attempts,indent=2),encoding='utf-8')
        if value-previous<.001:raise
        levels=[(previous+value)/2,value]+levels
    (OUT/(tag+'_attempts.json')).write_text(json.dumps(attempts,indent=2),encoding='utf-8')
finish(OUT,tag,tree,x,p,'joint incidence sensitivity, own free-disposal completion')
