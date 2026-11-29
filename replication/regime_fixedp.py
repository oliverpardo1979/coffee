"""Private equilibrium at fixed default probabilities, same target equations."""
import numpy as np
from scipy.sparse import diags
from scipy.sparse.linalg import spsolve
from news_path import to_coordinates,from_coordinates,positive_mask
from long_debt_path import PathFailure


def solve(tree,x,p,tol=1e-9,max_iter=50):
    if getattr(tree.m,'free_disposal',False):
        from regime_disposal import coordinates as to_coordinates,levels as from_coordinates,mask as positive_mask
    else:
        from news_path import to_coordinates,from_coordinates,positive_mask
    z=to_coordinates(tree.m,x);logs=[];mask=positive_mask(tree.m)
    for it in range(max_iter):
        x=from_coordinates(tree.m,z);full,parts=tree.residual(x,p,True);f=full[:-tree.K]
        error=float(abs(f).max());logs.append(dict(iteration=it,private_residual=error))
        print('Fixed probability',p,'iteration',it,error,flush=True)
        if error<tol:return x,logs
        A=tree.jacobian(x,p,parts,states_only=True);chain=np.ones_like(x);chain[:,mask]=1+x[:,mask]
        J=A@diags(chain.ravel(),format='csc');dz=spsolve(J,-f).reshape(x.shape)
        step=1.;merit=np.linalg.norm(f)
        while step>=1/16384:
            zz=z+step*dz
            with np.errstate(invalid='ignore',divide='ignore',over='ignore'):
                trial=tree.residual(from_coordinates(tree.m,zz),p)[:-tree.K]
            if np.isfinite(trial).all() and np.linalg.norm(trial)<merit:break
            step/=2
        if step<1/16384:raise PathFailure('Fixed-p line search',x,logs,full)
        z=zz
    raise PathFailure('Fixed-p iteration limit',x,logs,full)
