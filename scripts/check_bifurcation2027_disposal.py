"""Free-disposal KKT, first-order bridge and directional derivative checks."""
from pathlib import Path
import sys,json
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'replication'))
from coffee_global_investment import GlobalInvestmentModel
from regime_disposal import DisposalModel,DisposalTree,coordinates,levels,mask
from news_program import path_check
import numpy as np
from scipy.sparse import diags
OUT=ROOT/'outputs/bifurcation2027';m=DisposalModel();old=GlobalInvestmentModel();zero=np.zeros(m.n);tests=[]
def check(name,error,tol=1e-9):tests.append(dict(name=name,error=float(error),tolerance=tol,passed=bool(error<tol)))
check('stationary_residual',abs(m.residual(zero,zero,zero)).max())
for j,(a,b) in enumerate(zip(m.linearize(),old.linearize())):check('first_order_matrix_'+str(j),abs(a-b).max(),1e-10)
row=m.row['production'];d=m.ss.copy();d['yd']*=.95;d['mc']=0.;d['rk']=0.;idle=m.pack(d)
check('zero_shadow_value_permits_slack',abs(m.residual(zero,idle,zero)[row]))
check('positive_shadow_value_rejects_slack',abs(m.residual(zero,m.pack({**d,'mc':m.ss['mc']}),zero)[row]+.05))
check('negative_shadow_value_rejected',abs(m.residual(zero,m.pack({**d,'mc':-.01*m.ss['mc']}),zero)[row]-.01))
d=m.ss.copy();d['yd']*=1.05;check('excess_output_rejected',abs(m.residual(zero,m.pack(d),zero)[row]-.05))
rr=m.residual(zero,idle,zero);previous=old.residual(zero,idle,zero);rr[row]=previous[row]
check('other40_equations_unchanged',abs(rr-previous).max())
raw=np.load(OUT/'compliance_640.npz');T=raw['T'];history=raw['x'];diag=path_check(m,T,history,zero,raw['gap'],raw['weight']);check('announced_history_unchanged',diag['max_residual'],1e-8)
pay=np.load(OUT/'postponement_fullpayment_640.npz');pd=path_check(m,T,pay['x'],raw['common'],pay['gap'],pay['weight']);check('fullpayment_control_unchanged',pd['max_residual'],1e-8)
tree=DisposalTree(m,T,zero,H=24,dates=(1,5),fixed_cost=-.1);tree.intensity=.3
rng=np.random.default_rng(20261128);x=rng.normal(0,1e-4,(tree.N,m.n));x[tree.starts[0]]=idle
z=coordinates(m,x);eta=np.array([.2,.3]);p=-np.expm1(-eta);f,parts=tree.residual(x,p,True)
J=tree.jacobian(x,p,parts,hazard=True);chain=np.ones_like(x);positive=mask(m);chain[:,positive]=1+x[:,positive]
J=J@diags(np.r_[chain.ravel(),np.ones(tree.K)],format='csc');direction=rng.normal(0,1e-2,J.shape[1]);step=1e-5
def evaluate(z,eta):
    xx=levels(m,z);pp=-np.expm1(-eta);r=tree.residual(xx,pp);r[-tree.K:]=eta-tree.hazard_target(tree.values(xx)['gain'])[0];return r
dz=direction[:-tree.K].reshape(z.shape);de=direction[-tree.K:]
numeric=(evaluate(z+step*dz,eta+step*de)-evaluate(z-step*dz,eta-step*de))/(2*step)
check('joint_tree_Jacobian_with_idle_node',abs(numeric-J@direction).max(),2e-6)
result=dict(status='PASS' if all(t['passed'] for t in tests) else 'FAIL',count=len(tests),tests=tests,
    scope='Own free-disposal completion, exact normal-regime bridge. No theorem of global uniqueness or global optimality of every price/input decision.')
(OUT/'disposal_contract_checks.json').write_text(json.dumps(result,indent=2),encoding='utf-8');print(json.dumps(result,indent=2),flush=True);assert result['status']=='PASS'
