"""Test p=0 and solve private allocations separately from sovereign choice."""
from pathlib import Path
import sys,json,argparse
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'replication'))
import numpy as np
from coffee_global_investment import GlobalInvestmentModel
from regime2027 import RegimeTree
from regime_fixedp import solve
from regime_validation import finish
from long_debt_path import PathFailure
OUT=ROOT/'outputs/bifurcation2027';arg=argparse.ArgumentParser();arg.add_argument('--review',type=int,default=1);arg.add_argument('--disposal',action='store_true');args=arg.parse_args()
raw=np.load(OUT/'postponement_fullpayment_640.npz')
if args.disposal:
    from regime_disposal import DisposalModel,DisposalTree
    m=DisposalModel();tr=DisposalTree(m,raw['T'],raw['common'],H=160,dates=(args.review,),delay=8)
else:
    m=GlobalInvestmentModel();tr=RegimeTree(m,raw['T'],raw['common'],H=160,dates=(args.review,),delay=8)
x,p=tr.seed(raw['x'][:160]);tag=f'external_review{args.review}'+('_disposal' if args.disposal else '')+'_fixedp';attempts=[];levels=[0.,.1,.25,.5,.75,1.];previous=0.
while levels:
    severity=levels.pop(0);tr.intensity=severity;print('Fixed-p severity',severity,flush=True)
    try:
        xx,logs=solve(tr,x,p);x=xx;previous=severity;attempts.append(dict(severity=severity,probability=0.,status='SOLVED_PRIVATE',logs=logs))
        np.savez(OUT/(tag+'_checkpoint.npz'),x=x,p=p,intensity=severity,common=raw['common'])
    except (PathFailure,RuntimeError,np.linalg.LinAlgError) as error:
        attempts.append(dict(severity=severity,status='NUMERICAL_FAILURE',reason=str(error),logs=getattr(error,'logs',[])))
        (OUT/(tag+'_attempts.json')).write_text(json.dumps(attempts,indent=2),encoding='utf-8')
        if severity-previous<.001:raise
        levels=[(previous+severity)/2,severity]+levels
    (OUT/(tag+'_attempts.json')).write_text(json.dumps(attempts,indent=2),encoding='utf-8')
value=tr.values(x);records=[dict(p=0.,pstar=float(value['pstar'][0]),gain=float(value['gain'][0]),residual=float(-value['pstar'][0]))]
(OUT/(tag+'_cdf.json')).write_text(json.dumps(records,indent=2),encoding='utf-8')
if abs(value['pstar'][0])<1e-8:
    finish(OUT,tag,tr,x,p,'fixed-p0 private solve with verified sovereign choice')
else:
    previous_p=0.;previous_x=x.copy();targets=[.1,.25,.5,.75,.9,.99,.999,1-1e-10]
    while targets:
        pp=targets.pop(0)
        try:
            xx,logs=solve(tr,x,np.array([pp]));lower_p,lower_x=previous_p,previous_x.copy();x=xx;previous_p=pp;value=tr.values(x)
            records.append(dict(p=pp,pstar=float(value['pstar'][0]),gain=float(value['gain'][0]),residual=float(pp-value['pstar'][0])))
            print('CDF scan',records[-1],flush=True)
            np.savez(OUT/(tag+'_probability_checkpoint.npz'),x=x,p=np.array([pp]),common=raw['common'])
            if records[-1]['residual']>=0:
                upper_p,upper_x=pp,x.copy()
                for iteration in range(40):
                    mid=(lower_p+upper_p)/2;guess=(lower_x+upper_x)/2
                    xx,logs=solve(tr,guess,np.array([mid]));value=tr.values(xx);cdf=float(mid-value['pstar'][0])
                    records.append(dict(bisection_iteration=iteration,p=mid,pstar=float(value['pstar'][0]),residual=cdf))
                    (OUT/(tag+'_cdf.json')).write_text(json.dumps(records,indent=2),encoding='utf-8')
                    print('CDF bisection',mid,cdf,flush=True)
                    if abs(cdf)<1e-9:
                        finish(OUT,tag,tr,xx,np.array([mid]),'fixed-p scalar bracketing, full target CDF verified');break
                    if cdf<0:lower_p,lower_x=mid,xx
                    else:upper_p,upper_x=mid,xx
                else:raise RuntimeError('CDF bracket not converged')
                break
            previous_x=x.copy()
        except (PathFailure,RuntimeError,np.linalg.LinAlgError) as error:
            records.append(dict(p=pp,status='NUMERICAL_FAILURE',reason=str(error),logs=getattr(error,'logs',[])))
            if pp-previous_p<.001:
                (OUT/(tag+'_cdf.json')).write_text(json.dumps(records,indent=2),encoding='utf-8');raise
            targets=[(previous_p+pp)/2,pp]+targets
        (OUT/(tag+'_cdf.json')).write_text(json.dumps(records,indent=2),encoding='utf-8')
