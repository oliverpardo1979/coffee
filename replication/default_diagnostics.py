"""Numerical and welfare accounting for a solved default event tree."""
import numpy as np
from default_tree import enforcement


def probabilities(tree,p):
    survival=1.;mass=[]
    for prob in p:
        mass.append(survival*prob);survival*=1-prob
    return np.r_[survival,mass]


def paths(tree,x):
    return [x[:tree.H]]+[np.vstack([x[:t],x[ids]]) for t,ids in zip(tree.dates,tree.branch)]


def inspect(tree,x,p):
    m=tree.m;kw=tree.kwargs();lag,lead=tree.arrays(x)
    residual=tree.residual(x,p);values=tree.values(x)
    audit=m.audit(lag,x,kw['hD'],kw['hF'])
    balances={k:float(abs(v).max()) for k,v in audit.items() if 'writeoff' not in k}
    v=m.default_flows(lag,x,kw['hD'],kw['hF']);d=m.unpack(x)
    domains={k:float(np.min(v[k])) for k in ['H','Hl','c']}
    domains.update({k:float(np.min(d[k])) for k in ['cg','qD','qF','I','ig','b','bgf']})
    raw_domains={k:float(np.min(d[k])) for k in m.names if k not in ['bf','u']}
    investment_ratio=d['I']/m.unpack(lag)['I']
    minimum_ratio=float(np.min(investment_ratio))
    closed=kw['closed']>.999999
    markets=['D','F'] if m.closed_market=='all' else (['F'] if m.closed_market=='external' else ['D'])
    exclusion_flow=max(float(abs(v['funds'+k][closed]).max()) for k in markets) if np.any(closed) else 0.
    mass=probabilities(tree,p)
    flow=values['flow'];delta=m.gov_discount
    allpaths=paths(tree,x)
    expected_flow=0.
    for probability,path in zip(mass,allpaths):
        ll=np.vstack([tree.common,path[:-1]])
        utilities=m.utility(ll,path)-m.utility_ss
        expected_flow+=probability*(delta**np.arange(tree.H)@utilities+delta**tree.H*(tree.tail_gradient@path[-1]))
    enforcement_cost=0.;survival=1.
    for t,prob,gain,availability in zip(tree.dates,p,values['gain'],tree.availability):
        gain=max(float(gain),0.)
        base_probability=float(enforcement(np.array(gain),tree.enforcement_scale)[0])
        truncated=availability*(tree.enforcement_scale*base_probability-gain*(1-base_probability))
        enforcement_cost+=survival*delta**t*(truncated+prob*tree.fixed_cost)
        survival*=1-prob
    welfare_error=abs(expected_flow-enforcement_cost-values['value'])
    result=dict(max_residual=float(abs(residual).max()),probability_fixed_point=float(abs(p-values['pstar']).max()),
                financial_balances=balances,domains=domains,raw_positive_domains=raw_domains,exclusion_new_funds=exclusion_flow,closed_market=m.closed_market,
                probabilities=p.tolist(),unconditional_first_default=mass[1:].tolist(),no_default_probability=float(mass[0]),
                default_probability=float(sum(mass[1:])),gains=values['gain'].tolist(),
                government_value=float(values['value']),expected_enforcement_cost=float(enforcement_cost),
                welfare_accounting_error=float(welfare_error),terminal_max_deviation=float(abs(x[tree.last]).max()))
    result['equations_and_accounts_passed']=bool(result['max_residual']<2e-8 and max(balances.values())<1e-8 and min(domains.values())>0 and min(raw_domains.values())>0
                          and exclusion_flow<1e-8 and min(p)>-1e-8 and max(p)<1+1e-8 and welfare_error<1e-7)
    result['min_investment_ratio']=minimum_ratio
    result['necessary_local_capital_concavity_passed']=bool(minimum_ratio>=2/3-1e-10)
    result['global_private_optimality_proven']=False
    result['passed']=result['equations_and_accounts_passed'] and result['necessary_local_capital_concavity_passed']
    return result


def quarterly(tree,x,p):
    """Nonlinear observables evaluated in each history, then averaged."""
    m=tree.m;weights=probabilities(tree,p);histories=paths(tree,x);H=tree.H
    outputs=[]
    for j,path in enumerate(histories):
        lag=np.vstack([tree.common,path[:-1]])
        hD=np.zeros(H);hF=hD.copy();closed=hD.copy()
        if j:
            t=tree.dates[j-1]
            if tree.incidence in ['domestic','joint']:hD[t]=tree.haircut
            if tree.incidence in ['external','joint']:hF[t]=tree.haircut
            closed[t:t+tree.exclusion]=1.
        d=m.unpack(path);v=m.default_flows(lag,path,hD,hF)
        outputs.append(dict(Y=d['y'],C=v['c'],Co=d['co'],Cl=v['cl'],Cg=d['cg'],Ig=d['ig'],
            net_debt=(d['b']+d['Z']*d['bgf']-m.ag)/(4*d['y']),gross_debt=(d['b']+d['Z']*d['bgf'])/(4*d['y']),
            qD=d['qD'],qF=d['qF'],policy_annual=d['R']**4-1,inflation_annual=d['Pi']**4-1,
            sovereign_promised_yield=(m.payF/d['qF']+m.survF)**4-1,
            sovereign_promised_spread=(m.payF/d['qF']+m.survF)**4-m.funding_rate**4,
            private_foreign_rate=d['Rf']**4-1,primary_deficit=v['dp']/d['y'],
            public_consumption_expenditure=v['pdF']*d['cg']/d['y'],
            fundsD=v['fundsD'],fundsF=v['fundsF'],closed=closed))
    expected={key:sum(w*row[key] for w,row in zip(weights,outputs)) for key in outputs[0]}
    annual=[]
    for j,(path,ob) in enumerate(zip(histories,outputs)):
        d=m.unpack(path);scale=np.cumprod(d['Pi']*m.s['G']);gdp=d['y']*scale
        for year in range(H//4):
            sl=slice(4*year,4*year+4);end=4*year+3;den=sum(gdp[sl])
            annual.append(dict(history=j,probability=weights[j],year=2027+year,
                net_debt=float((d['b'][end]+d['Z'][end]*d['bgf'][end]-m.ag)*scale[end]/den),
                primary_deficit=float(sum(ob['primary_deficit'][sl]*gdp[sl])/den),
                Y=float(np.mean(ob['Y'][sl])),C=float(np.mean(ob['C'][sl]))))
    return expected,outputs,annual
