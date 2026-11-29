"""Recompute the 2020 history under announced adjustment from 2027Q1."""
from pathlib import Path
from types import SimpleNamespace
import sys,json,csv,hashlib
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'replication'))
from coffee_global_investment import GlobalInvestmentModel
from regime2027 import program,history_program
from news_path import solve
from news_program import path_check,annual_observables
from news_diagnostics import capital_profits
from long_debt_path import PathFailure
import numpy as np
OUT=ROOT/'outputs/bifurcation2027';OUT.mkdir(parents=True,exist_ok=True)
OLD=ROOT/'outputs/news2027';seed=np.load(OLD/'stylized_history_A_640.npz')
m=GlobalInvestmentModel();T=seed['T'];profile=seed['profile'];x=seed['x'].copy();zero=np.zeros(m.n)
attempts=[];previous=0.;levels=[0.,.25,.5,.75,1.]
while levels:
    calendar=levels.pop(0);g,w=history_program(m,len(x),profile,calendar)
    print('Common history, calendar',calendar,flush=True)
    try:
        xx,logs=solve(m,T,x,zero,g,w,verbose=True)
        x=xx;previous=calendar;attempts.append(dict(calendar=calendar,status='SOLVED',logs=logs))
        np.savez(OUT/'history_checkpoint.npz',x=x,calendar=calendar)
    except (PathFailure,RuntimeError,np.linalg.LinAlgError) as failure:
        attempts.append(dict(calendar=calendar,status='NUMERICAL_FAILURE',reason=str(failure),logs=getattr(failure,'logs',[])))
        (OUT/'history_attempts.json').write_text(json.dumps(attempts,indent=2),encoding='utf-8')
        if calendar-previous<.001:raise
        levels=[(previous+calendar)/2,calendar]+levels
    (OUT/'history_attempts.json').write_text(json.dumps(attempts,indent=2),encoding='utf-8')
g,w=history_program(m,len(x),profile);diag=path_check(m,T,x,zero,g,w);assert diag['passed'],diag
profit=capital_profits(SimpleNamespace(m=m,H=len(x),T=T,common=zero,branch=[],dates=[]),x,[]);assert profit['status']=='PASS'
common=x[27].copy();sg,sw=history_program(m,348,profile);short,logs=solve(m,T,x[:348],zero,sg,sw)
herr=float(abs(short[:108]-x[:108]).max());assert herr<1e-5
np.savez(OUT/'compliance_640.npz',x=x,T=T,common=common,gap=g,weight=w,profile=profile)
np.savez(OUT/'compliance_320.npz',x=short,T=T,common=short[27],gap=sg,weight=sw)
compliance=dict(status='PASS',diagnostic=diag,capital_firm=profit,horizon_error=herr,
    history_change_from_old_calendar=float(abs(x[:28]-seed['x'][:28]).max()),
    anticipated_adjustment='2027Q1',history='stylized rising deficits, no fitted 2026 stock or pre2027 consolidation')

# Extra no-default control: same 2026 state, surprise postponement to2029.
xx=x[28:].copy();g,w=program(m,len(xx),delay=8)
pay,logs=solve(m,T,xx,common,g,w,verbose=True)
psg,psw=program(m,320,delay=8);pshort,logs=solve(m,T,pay[:320],common,psg,psw)
pdiag=path_check(m,T,pay,common,g,w);assert pdiag['passed'],pdiag
pprofit=capital_profits(SimpleNamespace(m=m,H=len(pay),T=T,common=common,branch=[],dates=[]),pay,[]);assert pprofit['status']=='PASS'
ph=float(abs(pshort[:80]-pay[:80]).max());assert ph<1e-5
np.savez(OUT/'postponement_fullpayment_640.npz',x=pay,T=T,common=common,gap=g,weight=w)
np.savez(OUT/'postponement_fullpayment_320.npz',x=pshort,T=T,common=common,gap=psg,weight=psw)
annual=annual_observables(m,x)
with (OUT/'compliance_annual.csv').open('w',newline='',encoding='utf-8') as f:
    writer=csv.DictWriter(f,fieldnames=list(annual[0]));writer.writeheader();writer.writerows(annual)
lag=np.vstack([zero,x[:27]]);past_error=float(abs(m.residual(lag,x[:28],x[1:29],gap=x[:28,0]*0+profile-m.dp_ss,feedback_weight=np.zeros(28))).max())
assert past_error<1e-8 and np.array_equal(x[:28],np.vstack([x[:28],pay])[:28])
result=dict(status='PASS_COMMON_HISTORY_AND_NO_DEFAULT_CONTROLS',compliance=compliance,
    fullpayment_postponement=dict(diagnostic=pdiag,capital_firm=pprofit,horizon_error=ph,
        role='isolates fiscal postponement without sovereign risk, not the credibility/default regime'),
    common_prefix_identical=True,past_information_set_residual=past_error,
    end2026_net_debt=annual[6]['net_debt'],compliance_2027_primary_deficit=annual[7]['primary_deficit'],
    minimum_common_Cg_relative_to_stationary=float(np.min(m.unpack(x[:28])['cg']/m.ss['cg'])),
    local_terminal_radius=float(max(abs(np.linalg.eigvals(T)))),
    monetary_policy='unchanged Taylor and float, no nominal lower bound',default_status='NOT_YET_VALIDATED',
    inherited_sources={str(p.relative_to(ROOT)).replace('\\','/'):hashlib.sha256(p.read_bytes()).hexdigest() for p in [OLD/'stylized_history_A_640.npz',ROOT/'replication/coffee_global_investment.py']})
(OUT/'history_summary.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
print(json.dumps({k:v for k,v in result.items() if k not in ['compliance','fullpayment_postponement','inherited_sources']},indent=2),flush=True)
