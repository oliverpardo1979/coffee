"""Diagnostics for the concave-investment extension, including profit deviations."""
import numpy as np
from default_diagnostics import inspect as original_inspect,paths,probabilities


def inspect(tree,x,p):
    d=original_inspect(tree,x,p);m=tree.m;lag,_=tree.arrays(x)
    hh=m.unpack(x)['I']/m.unpack(lag)['I']
    d['original_2_over_3_screen']=d.pop('necessary_local_capital_concavity_passed')
    d['max_capital_formation_curvature']=float(np.max(m.capital_curvature(hh)))
    d['concave_investment_passed']=bool(d['max_capital_formation_curvature']<=1e-12)
    d['passed']=d['equations_and_accounts_passed'] and d['concave_investment_passed']
    return d


def capital_profits(tree,x,p):
    """Actual rent/cost deviations with the two terminal supporting prices.

    Test controls are time-adapted and coincide at all common tree nodes.
    Terminal capital and lagged investment receive their dual values. This
    avoids incorrectly setting a patient capital firm's continuation to zero.
    Concavity plus the Euler equations is the general supporting-plane
    certificate; the finite deviations also verify its implementation.
    """
    m=tree.m;H=tree.H;G=m.s['G'];sig=m.p['sigma']
    histories=paths(tree,x);weights=probabilities(tree,p);results=[]
    t=np.arange(H)
    profiles=[('minus1pct_forever',np.full(H,.99)),('plus1pct_forever',np.full(H,1.01)),
        ('minus10pct_forever',np.full(H,.9)),('plus10pct_forever',np.full(H,1.1)),
        ('oscillating20pct',np.exp(.2*np.sin(t/3))),
        ('first_quarter_minus10pct',np.r_[.9,np.ones(H-1)]),
        ('first_quarter_plus10pct',np.r_[1.1,np.ones(H-1)])]
    for name,multiplier in profiles:
        gain=0.;certificate=0.;minimum=1e100
        for weight,path in zip(weights,histories):
            lag=np.vstack([tree.common,path[:-1]]);d,l=m.unpack(path),m.unpack(lag)
            v=m.core.derive(d,l);D=m.gov_discount**t*v['lam']/v['lam'][0]
            current=d['I'];previous=l['I'];trial=current*multiplier
            trial_previous=np.r_[previous[0],trial[:-1]]
            F,Fi,Fl=m.technology(current,previous)
            FF=m.technology(trial,trial_previous)[0]
            deltaI=trial-current;deltaL=trial_previous-previous
            gap=FF-F-Fi*deltaI-Fl*deltaL
            deltaK=np.zeros(H+1)
            for j in range(H):deltaK[j+1]=(1-m.p['delta'])/G*deltaK[j]+FF[j]-F[j]
            rent=(1-m.s['tau_k'])*d['rk']+m.s['tau_k']*m.p['delta']*d['q']
            cash=rent*deltaK[:-1]/G-v['pI']*deltaI
            lead=m.unpack(tree.T@path[-1]);vn=m.core.derive(lead,{k:val[-1] for k,val in d.items()})
            future_lag_derivative=m.technology(lead['I'],current[-1])[2]
            mu=m.gov_discount*vn['lam']/v['lam'][-1]*lead['q']*future_lag_derivative
            pv=D@cash+D[-1]*(d['q'][-1]*deltaK[-1]+mu*deltaI[-1])
            gain+=weight*pv;certificate+=weight*(D*d['q'])@gap
            minimum=min(minimum,float(np.min(d['k']+deltaK[1:])))
        results.append(dict(deviation=name,expected_profit_gain=float(gain),
            supporting_plane_bound=float(certificate),identity_error=float(abs(gain-certificate)),
            min_deviating_capital=minimum,passed=bool(gain<2e-8 and abs(gain-certificate)<2e-8 and minimum>0)))
    return dict(status='PASS' if all(r['passed'] for r in results) else 'FAIL',
        deviations=results,maximum_gain=max(r['expected_profit_gain'] for r in results),
        maximum_identity_error=max(r['identity_error'] for r in results),
        scope='Capital-firm optimization conditional on positive prices, given SDF, and stable bounded continuation. Not global equilibrium uniqueness.')
