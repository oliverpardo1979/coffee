"""Re-evaluate the plotted paths and test feasible firm deviations before the review."""
import json
from pathlib import Path
import sys
import numpy as np
from scipy.optimize import minimize
from scipy.optimize._numdiff import approx_derivative
from types import SimpleNamespace

root = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/"replication"))
from regime_disposal import DisposalModel, DisposalTree, inspect
from news_program import path_check
from news_diagnostics import capital_profits

out=root/"outputs/bifurcation2027"
m=DisposalModel()
def deviations(x, common, length=7):
    # Perturb dates 0..length-1. Date length includes the last adjustment cost.
    # Domestic firm chooses labor, materials and price. Rent the exact capital
    # needed to meet CES demand, using homogeneity in the three private inputs.
    d=m.unpack(x[:length+1]); lag=m.unpack(np.vstack([common,x[:length]]))
    v=m.core.derive(d,lag); p=m.p
    D=m.gov_discount**np.arange(length+1)*v['lam']/v['lam'][0]
    def profit(z,sector):
        h=np.exp(np.pad(z.reshape(-1,length),((0,0),(0,1))))
        prior=np.column_stack([np.ones(len(h)),h[:,:-1]])
        price=h[0]
        if sector=='domestic':
            _,n,md=h
            y=price**(-p['theta_d'])
            k=(y/n**(1-p['alpha_k']-p['alpha_Md'])/md**p['alpha_Md'])**(1/p['alpha_k'])
            labor=d['w']*v['N']*n*(1+p['zeta_N']/2*(v['hn']*n/prior[1]-1)**2)
            materials=v['pm']*d['md']*md*(1+p['zeta_Md']/2*(v['hm']*md/prior[2]-1)**2)
            revenue=d['pd']*d['yd']
            return D@((1-m.s['tau_k'])*(revenue*(price*y-p['zeta_d']/2*(v['ad']*price/prior[0]-1)**2)
                -labor-materials-d['rk']*lag['k']/m.s['G']*k))
        if sector=='imports':
            q=v['yf']*price**(-p['theta_f'])
            cash=(price*d['pf']-(1+m.s['tau_a'])*v['mcf'])*q
            cost=p['zeta_f']/2*d['pf']*v['yf']*(v['af']*price/prior[0]-1)**2
        else:
            q=v['N']*price**(-p['theta_w'])
            cash=(price*d['w']-d['v'])*q
            cost=p['zeta_w']/2*d['w']*v['N']*(v['aw']*price/prior[0]-1)**2
        return D@(cash-cost)
    result={}
    for sector in ('domestic','imports','wages'):
        z=np.zeros(length*(3 if sector=='domestic' else 1))
        fun=lambda u:profit(u,sector)
        grad=lambda u:approx_derivative(fun,u,method='3-point').ravel()
        g=grad(z); H=approx_derivative(grad,z,abs_step=1e-4)
        eigen,V=np.linalg.eigh((H+H.T)/2)
        rng=np.random.default_rng(42)
        starts=[a*V[:,-1] for a in (-.1,.1)]+[rng.uniform(-.25,.25,len(z)) for _ in range(3)]
        gain=0.; best=z
        for start in starts:
            opt=minimize(lambda u:-fun(u),start,method='L-BFGS-B',bounds=[(-.7,.7)]*len(z),
                         options={'ftol':1e-14,'gtol':1e-8,'maxiter':350})
            if fun(opt.x)-fun(z)>gain:
                gain=float(fun(opt.x)-fun(z));best=opt.x
        result[sector]=dict(max_gradient=float(np.max(abs(g))),largest_hessian_eigenvalue=float(eigen[-1]),
                            best_profit_gain=gain,log_deviation=best.tolist() if gain>1e-7 else [])
    return result

results={}
for key in ('compliance','postponement_fullpayment'):
    a=np.load(out/f'{key}_640.npz');x=a['x']; initial=np.zeros(m.n) if key=='compliance' else a['common']
    audit=path_check(m,a['T'],x,initial,a['gap'],a['weight'])
    game=SimpleNamespace(m=m,H=len(x),T=a['T'],common=initial,dates=[],branch=[])
    results[key]=dict(path=audit,capital=capital_profits(game,x,[])['status'],
        firm_tests=deviations(x[28:] if key=='compliance' else x,a['common']))
for key in ('joint_resumed','joint_three_reviews'):
    a=np.load(out/f'{key}_640.npz');x,p=a['x'],a['p']
    tr=DisposalTree(m,a['T'],a['common'],H=640,dates=a['dates'],delay=8,incidence='joint')
    results[key]=dict(path=inspect(tr,x,p),capital=capital_profits(tr,x,p)['status'],
                      firm_tests=deviations(x,a['common'],min(7,int(a['dates'][0])-1)))
    # All first-default branches and the payment continuation after the final review.
    post_review={}
    for date,branch in zip(tr.dates,tr.branch):
        post_review[f"default_at_{date}"]=deviations(x[branch],x[date-1])
    post_review["continued_payment"]=deviations(x[tr.dates[-1]:640],x[tr.dates[-1]-1])
    results[key]["post_review_tests"]=post_review
    b=np.load(out/f'{key}_320.npz')
    shorter=DisposalTree(m,b['T'],b['common'],H=320,dates=b['dates'],delay=8,incidence='joint')
    np.testing.assert_array_equal(tr.common,shorter.common)
    results[key]["horizon_320_640_max_state_difference_first_80_each_branch"]=float(max(
        np.max(np.abs(x[i[:80]]-b['x'][j[:80]])) for i,j in zip(
            [np.arange(640),*tr.branch],[np.arange(320),*shorter.branch])))
for key,res in results.items():
    print(key,res['path']['max_residual'],res['capital'],[(s,round(k['max_gradient'],7),round(k['largest_hessian_eigenvalue'],5),round(k['best_profit_gain'],6)) for s,k in res['firm_tests'].items()])
(out/'equilibrium_recheck.json').write_text(json.dumps(results,indent=2)+'\n',encoding='utf-8')
