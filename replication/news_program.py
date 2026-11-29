"""Common fiscal history under the old announcement, followed by 2027 news."""
import numpy as np
from long_debt_path import program


def fiscal_program(model,H,annual_deficits,shift=0.,delay=0,quarter_profile=None):
    """2020--26 annual targets, then the announced 2027 program.

    shift changes only 2020--26, for the alternative fitting end-2026 debt.
    Past deficits are replicated each quarter of their year. No intra-year
    fiscal data or historical expectations are thereby claimed to be fitted.
    """
    if H<=32:raise ValueError('H must include the common history and adjustment')
    past=(np.repeat(np.asarray(annual_deficits)+shift,4) if quarter_profile is None else np.asarray(quarter_profile))
    if len(past)!=28:raise ValueError('Seven annual deficits required')
    gap,weight=program(model,H-28,delay=delay)
    return np.r_[past-model.dp_ss,gap],np.r_[np.zeros(28),weight]


def smooth_history(model,annual_targets,weights=None):
    """Minimum squared quarterly curvature, respecting annual weighted means.

    Data do not identify the quarterly profile. Boundary assumptions: the
    expansion is announced in 2020Q1 and phased in from the stationary initial
    fiscal target, and 2027 starts at 4.5%. This is not an observed quarter path.
    """
    N=28
    if weights is None:
        q=model.s['Pi']*model.s['G'];v=q**np.arange(4);weights=np.tile(v/v.sum(),(7,1))
    fixed=np.r_[model.dp_ss,model.dp_ss,np.zeros(N),.045,.045]
    mapper=np.zeros((N+4,N));mapper[2:2+N]=np.eye(N)
    D=np.diff(np.eye(N+4),n=2,axis=0);A=D@mapper;b=D@fixed
    Q=A.T@A+1e-10*np.eye(N);linear=A.T@b
    C=np.zeros((8,N))
    for j in range(7):C[j,4*j:4*j+4]=weights[j]
    C[7,0]=1.;target=np.r_[annual_targets,model.dp_ss]
    system=np.block([[Q,C.T],[C,np.zeros((8,8))]])
    result=np.linalg.solve(system,np.r_[-linear,target])[:N]
    assert abs(C@result-target).max()<1e-10
    return result


def annual_gdp_weights(model,x):
    d=model.unpack(x[:28]);nominal=d['y']*np.cumprod(d['Pi']*model.s['G'])
    byyear=nominal.reshape(7,4);return byyear/byyear.sum(axis=1)[:,None]


def annual_observables(model,x,initial=None,start=2020):
    H=len(x);d=model.unpack(x);lag0=np.zeros(model.n) if initial is None else initial
    lag=np.vstack([lag0,x[:-1]]);l=model.unpack(lag);v=model.flows(lag,x)
    nominal=np.cumprod(d['Pi']*model.s['G']);gdp=d['y']*nominal
    net=(d['b']+d['Z']*d['bgf']-model.ag)*nominal
    rows=[]
    for j in range(H//4):
        ids=slice(4*j,4*j+4);last=4*j+3;den=sum(gdp[ids])
        rows.append(dict(year=start+j,net_debt=float(net[last]/den),
            primary_deficit=float(sum(v['dp'][ids]*nominal[ids])/den),
            Y=float(np.mean(d['y'][ids])),C=float(np.mean(v['c'][ids])),
            Cg_spending=float(sum(v['pdF'][ids]*d['cg'][ids]*nominal[ids])/den)))
    return rows


def path_check(model,T,x,initial,gap,weight):
    lag=np.vstack([initial,x[:-1]]);lead=np.vstack([x[1:],T@x[-1]])
    r=model.residual(lag,x,lead,gap=gap,feedback_weight=weight)
    accounts={k:float(abs(v).max()) for k,v in model.audit(lag,x).items() if 'writeoff' not in k}
    d,l=model.unpack(x),model.unpack(lag);v=model.flows(lag,x)
    domains={k:float(np.min(v[k])) for k in ['H','Hl','c']}
    domains.update({k:float(np.min(d[k])) for k in ['cg','I','k','q','qD','qF','R']})
    curvature=float(np.max(model.capital_curvature(d['I']/l['I'])))
    return dict(max_residual=float(abs(r).max()),accounts=accounts,domains=domains,
        max_capital_curvature=curvature,
        passed=bool(abs(r).max()<1e-8 and max(accounts.values())<1e-8 and min(domains.values())>0 and curvature<=0))
