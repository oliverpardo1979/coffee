"""Endogenous external default after the surprise, numerical route diagnostics.

The legacy root seeds continuation only. Every reported target uses the new
recomputed end2026 state and the new fiscal calendar. No risk is retroactively
inserted into the common 2020--26 information set.
"""
from pathlib import Path
import sys,json,argparse
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'replication'))
import numpy as np
from coffee_global_investment import GlobalInvestmentModel
from regime2027 import RegimeTree
from long_debt_path import PathFailure
from news_diagnostics import inspect,capital_profits
OUT=ROOT/'outputs/bifurcation2027';OLD=ROOT/'outputs/news2027'
args=argparse.ArgumentParser();args.add_argument('--route',choices=['calendar_first','joint'],required=True);opt=args.parse_args()
current=np.load(OUT/'compliance_640.npz');legacy=np.load(OLD/'corrected_legacy_160.npz')
T=current['T'];target=current['common'];start=legacy['common'];m=GlobalInvestmentModel()
x,p=legacy['x'].copy(),legacy['p'].copy();route=opt.route;tag='external_one_'+route
attempts=[]
def tree(H,calendar,common):return RegimeTree(m,T,common,H=H,dates=(8,),delay=8,calendar=calendar)
def legs(value):
    if route=='joint':return value,(1-value)*start+value*target
    if value<=1:return value,start
    return 1.,(2-value)*start+(value-1)*target
end=1. if route=='joint' else 2.;levels=list(np.arange(0,end+.001,.1));previous=0.
while levels:
    value=float(levels.pop(0));calendar,common=legs(value);tr=tree(160,calendar,common)
    print('Risk continuation',route,value,'calendar',calendar,flush=True)
    try:
        xx,pp,logs=tr.solve_hazard(x,p);x,p=xx,pp;previous=value
        attempts.append(dict(progress=value,calendar=calendar,status='SOLVED',logs=logs))
        np.savez(OUT/(tag+'_checkpoint.npz'),x=x,p=p,progress=value,calendar=calendar,common=common)
    except (PathFailure,RuntimeError,np.linalg.LinAlgError) as failure:
        attempts.append(dict(progress=value,calendar=calendar,status='NUMERICAL_FAILURE',reason=str(failure),logs=getattr(failure,'logs',[])))
        (OUT/(tag+'_attempts.json')).write_text(json.dumps(attempts,indent=2),encoding='utf-8')
        if value-previous<.001:raise
        levels=[(previous+value)/2,value]+levels
    (OUT/(tag+'_attempts.json')).write_text(json.dumps(attempts,indent=2),encoding='utf-8')
assert abs(value-end)<1e-9 and np.max(abs(common-target))<1e-9
np.savez(OUT/(tag+'_160.npz'),x=x,p=p,T=T,common=target,dates=np.array([8]))
horizons=[]
for H in [320,640]:
    new=tree(H,1.,target);guess=np.zeros((new.N,new.n))
    for before,after in zip([np.arange(tr.H)]+tr.branch,[np.arange(H)]+new.branch):
        guess[after[:len(before)]]=x[before]
        for t in range(len(before),len(after)):guess[after[t]]=T@guess[after[t-1]]
    xx,pp,logs=new.solve_hazard(guess,p)
    horizons.append(dict(H=H,state_error=float(abs(xx[:80]-x[:80]).max()),probability_error=float(abs(pp-p).max()),
        value_error=float(abs(new.values(xx)['value']-tr.values(x)['value'])),logs=logs))
    tr,x,p=new,xx,pp;np.savez(OUT/(tag+f'_{H}.npz'),x=x,p=p,T=T,common=target,dates=np.array([8]))
diag=inspect(tr,x,p);profit=capital_profits(tr,x,p)
assert diag['passed'] and profit['status']=='PASS',(diag,profit)
assert horizons[-1]['state_error']<1e-5 and horizons[-1]['probability_error']<1e-4 and horizons[-1]['value_error']<1e-4
q=np.ones(tr.H+1)
for t in range(tr.H-1,-1,-1):
    prob=float(p[0]) if t+1==8 else 0.
    q[t]=((1-prob)*(m.payF+m.survF*q[t+1])+prob*.5*(m.payF+m.survF))/m.funding_rate
price_error=float(abs(q[:-1]-m.unpack(x[:tr.H])['qF']).max());assert price_error<1e-8
pay=np.load(OUT/'postponement_fullpayment_640.npz')['x'];z,pp=tr.seed(pay);tr.intensity=0
zero=float(abs(tr.residual(z,pp)).max());assert zero<2e-8
result=dict(status='PASS_FINITE_ONE_REVIEW_CREDIBILITY_REGIME',route=route,calendar=1.,news='2027Q1',
    first_and_only_eligible_default='2029Q1',postponed_adjustment='2029Q1',diagnostic=diag,capital_firm=profit,
    horizon=horizons,creditor_price_error=price_error,zero_severity_error=zero,common_state_identical=True,
    limitations=['one fixed review date, timing not globally endogenous','one default episode maximum','assumed50percent haircut',
        'eight-quarter exclusion from both public markets','private external credit remains open','no nominal lower bound',
        'enforcement cost, recovery and productivity loss not empirically calibrated'])
(OUT/(tag+'_summary.json')).write_text(json.dumps(result,indent=2),encoding='utf-8')
print(json.dumps({k:v for k,v in result.items() if k not in ['diagnostic','capital_firm','horizon']},indent=2),flush=True)
