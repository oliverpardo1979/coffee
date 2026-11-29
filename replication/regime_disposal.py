"""Explicit crisis extension: free disposal of potential domestic output.

Technology is yd<=F, mc>=0, mc*(F-yd)=0. Existing factor FOCs remain equivalent:
when binding F=yd, when slack mc=0. This is an own KKT completion, not an
equation attributed to COFFEE. No new numerical parameter is introduced.
"""
from coffee_global_investment import GlobalInvestmentModel
import numpy as np
from scipy.sparse import diags
from regime2027 import RegimeTree
from default_tree import bordered_step
from long_debt_path import PathFailure
from news_diagnostics import inspect as interior_inspect


class DisposalModel(GlobalInvestmentModel):
    free_disposal=True
    def residual(self,lag,x,lead,*args,**kwargs):
        r=super().residual(lag,x,lead,*args,**kwargs);row=self.row['production']
        slack=-r[row];mc=self.unpack(x)['mc']/self.ss['mc']
        r[row]=-np.where(slack.real<=mc.real,slack,mc)
        return r

    def capacity_slack(self,lag,x,tfp_loss=0.):
        l,d=self.unpack(lag),self.unpack(x);v=self.core.derive(d,l);p,s=self.p,self.s
        capacity=s['z']*v['N']**(1-p['alpha_k']-p['alpha_Md'])*(l['k']/s['G'])**p['alpha_k']*d['md']**p['alpha_Md']*(l['kg']/s['G'])**p['psi']*np.exp(-tfp_loss)
        return (capacity-d['yd'])/s['yd']


def mask(model):return np.array([name not in ['bf','u','mc','rk'] for name in model.names])
def coordinates(model,x):
    z=x.copy();positive=mask(model);z[:,positive]=np.log1p(z[:,positive]);return z
def levels(model,z):
    x=z.copy();positive=mask(model);x[:,positive]=np.expm1(x[:,positive]);return x


class DisposalTree(RegimeTree):
    def __init__(self,*args,domestic_multiplier=1.,**kwargs):
        self.domestic_multiplier=domestic_multiplier
        super().__init__(*args,**kwargs)
    def kwargs(self):
        kw=super().kwargs();kw['hD']*=self.domestic_multiplier;return kw
    def solve_hazard(self,x,p,tol=1e-8,max_iter=60,verbose=True):
        m=self.m;positive=mask(m);z=coordinates(m,x);eta=-np.log1p(-np.clip(p,0,1-1e-14));logs=[]
        def evaluate(zz,ee,parts=False):
            xx=levels(m,zz);pp=-np.expm1(-ee);ff,aux=self.residual(xx,pp,True)
            ff[-self.K:]=ee-self.hazard_target(aux[-1]['gain'])[0]
            return (ff,aux,xx,pp) if parts else ff
        for it in range(max_iter):
            f,parts,x,p=evaluate(z,eta,True);error=float(abs(self.residual(x,p)).max())
            logs.append(dict(iteration=it,residual=float(abs(f).max()),economic_residual=error,p=p.tolist()))
            if verbose:print('Disposal tree',self.N,it,error,'p',p,flush=True)
            if error<tol:return x,p,logs
            J=self.jacobian(x,p,parts,hazard=True);chain=np.ones_like(x);chain[:,positive]=1+x[:,positive]
            J=J@diags(np.r_[chain.ravel(),np.ones(self.K)],format='csc');step=bordered_step(J,f,self.K)
            dz=step[:-self.K].reshape(x.shape);de=step[-self.K:];alpha=1.;merit=np.linalg.norm(f)
            while alpha>=1/16384:
                zz=z+alpha*dz;ee=np.maximum(eta+alpha*de,0.)
                with np.errstate(invalid='ignore',divide='ignore',over='ignore'):ff=evaluate(zz,ee)
                if np.isfinite(ff).all() and np.linalg.norm(ff)<merit:break
                alpha/=2
            if alpha<1/16384:raise PathFailure('Disposal line search',x,logs,f)
            z,eta=zz,ee;logs[-1]['step']=alpha
        raise PathFailure('Disposal iteration limit',x,logs,f)


def inspect(tree,x,p):
    d=interior_inspect(tree,x,p);m=tree.m;lag,_=tree.arrays(x);kw=tree.kwargs();state=m.unpack(x)
    slack=m.capacity_slack(lag,x,kw['tfp_loss']);mc=state['mc']/m.ss['mc'];rk=state['rk']
    nonnegative={name:d['raw_positive_domains'].pop(name) for name in ['mc','rk']}
    comp=float(abs(slack*mc).max())
    d.update(raw_nonnegative_domains=nonnegative,minimum_capacity_slack=float(min(slack)),
        maximum_capacity_slack=float(max(slack)),production_complementarity_error=comp,
        idle_nodes=int(sum(slack>1e-7)),production_closure='OWN_FREE_DISPOSAL_KKT_COMPLETION')
    d['equations_and_accounts_passed']=bool(d['max_residual']<2e-8 and max(d['financial_balances'].values())<1e-8
        and min(d['domains'].values())>0 and min(d['raw_positive_domains'].values())>0
        and min(nonnegative.values())>=-1e-10 and min(slack)>=-1e-8 and comp<1e-8
        and d['exclusion_new_funds']<1e-8 and d['welfare_accounting_error']<1e-7 and min(p)>=0 and max(p)<=1)
    d['passed']=d['equations_and_accounts_passed'] and d['concave_investment_passed'];return d
