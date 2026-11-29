"""Save only a fully checked target game, independent of the numerical route."""
from pathlib import Path
import json
import numpy as np
from regime2027 import RegimeTree
from news_diagnostics import inspect,capital_profits


def finish(out,tag,tree,x,p,route):
    out=Path(out);m=tree.m;T=tree.T;common=tree.common;dates=tuple(tree.dates);incidence=tree.incidence
    np.savez(out/(tag+'_160.npz'),x=x,p=p,T=T,common=common,dates=np.array(dates))
    horizon=[]
    for H in [320,640]:
        new=type(tree)(m,T,common,H=H,dates=dates,delay=8,incidence=incidence)
        guess=np.zeros((new.N,new.n))
        for before,after in zip([np.arange(tree.H)]+tree.branch,[np.arange(H)]+new.branch):
            guess[after[:len(before)]]=x[before]
            for t in range(len(before),len(after)):guess[after[t]]=T@guess[after[t-1]]
        xx,pp,logs=new.solve_hazard(guess,p)
        horizon.append(dict(H=H,state_error=float(abs(xx[:80]-x[:80]).max()),probability_error=float(abs(pp-p).max()),
            value_error=float(abs(new.values(xx)['value']-tree.values(x)['value'])),logs=logs))
        tree,x,p=new,xx,pp;np.savez(out/(tag+f'_{H}.npz'),x=x,p=p,T=T,common=common,dates=np.array(dates))
    if getattr(m,'free_disposal',False):
        from regime_disposal import inspect as disposal_inspect
        diag=disposal_inspect(tree,x,p)
    else:diag=inspect(tree,x,p)
    profit=capital_profits(tree,x,p)
    assert diag['passed'] and profit['status']=='PASS',(diag,profit)
    assert horizon[-1]['state_error']<1e-5 and horizon[-1]['probability_error']<1e-4 and horizon[-1]['value_error']<1e-4
    q=np.ones(tree.H+1);events=dict(zip(dates,p))
    for t in range(tree.H-1,-1,-1):
        prob=events.get(t+1,0.);h=.5 if incidence in ['external','joint'] else 0.
        q[t]=((1-prob)*(m.payF+m.survF*q[t+1])+prob*(1-h)*(m.payF+m.survF))/m.funding_rate
    price_error=float(abs(q[:-1]-m.unpack(x[:tree.H])['qF']).max());assert price_error<1e-8
    pay=np.load(out/'postponement_fullpayment_640.npz')['x'];z,pp=tree.seed(pay);tree.intensity=0
    zero=float(abs(tree.residual(z,pp)).max());assert zero<2e-8
    result=dict(status='PASS_FINITE_REVIEW_CREDIBILITY_REGIME',route=route,calendar=1.,incidence=incidence,dates=list(map(int,dates)),news='2027Q1',
        production_closure='free_disposal' if getattr(m,'free_disposal',False) else 'equality',
        postponed_adjustment='2029Q1',diagnostic=diag,capital_firm=profit,horizon=horizon,
        creditor_price_error=price_error,zero_severity_error=zero,common_state_identical=True,
        limitations=['finite eligible review dates, not a recurrent global game','one default episode maximum','assumed50percent haircut',
            'eight-quarter exclusion from both public markets','private external credit remains open','no nominal lower bound',
            'enforcement cost, recovery and productivity loss not empirically calibrated'])
    (out/(tag+'_summary.json')).write_text(json.dumps(result,indent=2),encoding='utf-8')
    print(json.dumps({k:v for k,v in result.items() if k not in ['diagnostic','capital_firm','horizon']},indent=2),flush=True)
    return result
