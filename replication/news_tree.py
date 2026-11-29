"""Same finite default game with Newton in positive state coordinates."""
import numpy as np
from scipy.sparse import diags
from default_tree import DefaultTree,bordered_step
from news_path import to_coordinates,from_coordinates,positive_mask
from long_debt_path import PathFailure


class NewsTree(DefaultTree):
    def solve_hazard(self,x,p,tol=1e-8,max_iter=60,verbose=True):
        z=to_coordinates(self.m,x);eta=-np.log1p(-np.clip(p,0,1-1e-14));logs=[]
        def evaluate(zz,ee,parts=False):
            xx=from_coordinates(self.m,zz);pp=-np.expm1(-ee)
            ff,aux=self.residual(xx,pp,True)
            ff[-self.K:]=ee-self.hazard_target(aux[-1]['gain'])[0]
            return (ff,aux,xx,pp) if parts else ff
        for it in range(max_iter):
            f,parts,x,p=evaluate(z,eta,True);error=float(abs(self.residual(x,p)).max())
            logs.append(dict(iteration=it,residual=float(abs(f).max()),economic_residual=error,
                p=p.tolist(),hazard=eta.tolist()))
            if verbose:print('Positive tree',self.N,it,error,'p',p,flush=True)
            if error<tol:return x,p,logs
            J=self.jacobian(x,p,parts,hazard=True)
            chain=np.ones_like(x);mask=positive_mask(self.m);chain[:,mask]=1+x[:,mask]
            J=J@diags(np.r_[chain.ravel(),np.ones(self.K)],format='csc')
            step=bordered_step(J,f,self.K);dz=step[:-self.K].reshape(self.N,self.n);de=step[-self.K:]
            alpha=1.;merit=np.linalg.norm(f)
            while alpha>=1/16384:
                zz=z+alpha*dz;ee=np.maximum(eta+alpha*de,0.)
                with np.errstate(invalid='ignore',divide='ignore',over='ignore'):
                    ff=evaluate(zz,ee)
                if np.isfinite(ff).all() and np.linalg.norm(ff)<merit:break
                alpha/=2
            if alpha<1/16384:raise PathFailure('Positive tree line search failed',x,logs,f)
            z,eta=zz,ee;logs[-1]['step']=alpha
        raise PathFailure('Positive tree iteration limit',x,logs,f)
