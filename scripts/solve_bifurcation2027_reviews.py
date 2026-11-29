"""Default is eligible after the news. Review timing is an explicit sensitivity."""
from pathlib import Path
import sys,json,argparse
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'replication'))
import numpy as np
from coffee_global_investment import GlobalInvestmentModel
from regime2027 import RegimeTree
from regime_validation import finish
from long_debt_path import PathFailure
OUT=ROOT/'outputs/bifurcation2027'
arg=argparse.ArgumentParser();arg.add_argument('--review',type=int,choices=[1,4,8],default=1);args=arg.parse_args()
raw=np.load(OUT/'postponement_fullpayment_640.npz');T=raw['T'];common=raw['common'];m=GlobalInvestmentModel()
tree=RegimeTree(m,T,common,H=160,dates=(args.review,),delay=8);x,p=tree.seed(raw['x'][:160])
tag=f'external_review{args.review}_severity';levels=[0.,.05,.15,.3,.5,.75,1.];previous=0.;attempts=[]
while levels:
    level=levels.pop(0);tree.intensity=level;print(tag,level,flush=True)
    try:
        xx,pp,logs=tree.solve_hazard(x,p);x,p=xx,pp;previous=level
        attempts.append(dict(intensity=level,status='SOLVED',logs=logs))
        np.savez(OUT/(tag+'_checkpoint.npz'),x=x,p=p,intensity=level,common=common)
    except (PathFailure,RuntimeError,np.linalg.LinAlgError) as failure:
        attempts.append(dict(intensity=level,status='NUMERICAL_FAILURE',reason=str(failure),logs=getattr(failure,'logs',[])))
        (OUT/(tag+'_attempts.json')).write_text(json.dumps(attempts,indent=2),encoding='utf-8')
        if level-previous<.001:raise
        levels=[(previous+level)/2,level]+levels
    (OUT/(tag+'_attempts.json')).write_text(json.dumps(attempts,indent=2),encoding='utf-8')
finish(OUT,tag,tree,x,p,'severity, alternative eligible review date')
