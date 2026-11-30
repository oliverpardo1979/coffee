"""Positive-coordinate perfect-foresight Newton solver, unchanged equations."""
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.linalg import spsolve
from long_debt_path import PathFailure


def positive_mask(model):
    linear = getattr(model, 'level_coordinates', ('bf', 'u'))
    return np.array([name not in linear for name in model.names])


def to_coordinates(model,x):
    mask=positive_mask(model)
    if np.min(1+x[:,mask])<=0:raise ValueError('Nonpositive initial variable')
    z=x.copy();z[:,mask]=np.log1p(x[:,mask]);return z


def from_coordinates(model,z):
    x=z.copy();mask=positive_mask(model);x[:,mask]=np.expm1(z[:,mask]);return x


def evaluate(model,T,x,initial,gap=None,weight=None,**inputs):
    lag=np.vstack([initial,x[:-1]]);lead=np.vstack([x[1:],T@x[-1]])
    if gap is not None or weight is not None:
        inputs.update(gap=gap,feedback_weight=weight)
    return model.residual(lag,x,lead,**inputs).T


def jacobian(model,T,x,initial,gap=None,weight=None,**inputs):
    H,n=x.shape;args=[np.vstack([initial,x[:-1]]),x,np.vstack([x[1:],T@x[-1]])]
    if gap is not None or weight is not None:
        inputs.update(gap=gap,feedback_weight=weight)
    J=[]
    for side in range(3):
        a=np.empty((H,n,n))
        for j in range(n):
            aa=[v.astype(complex) for v in args];aa[side][:,j]+=1e-20j
            a[:,:,j]=model.residual(*aa,**inputs).T.imag/1e-20
        J.append(a)
    J[1][-1]+=J[2][-1]@T
    chain=np.ones_like(x);mask=positive_mask(model);chain[:,mask]=1+x[:,mask]
    rr=[];cc=[];vv=[]
    for side,offset in [(0,-1),(1,0),(2,1)]:
        a,b,c=np.nonzero(abs(J[side])>1e-14);col=a+offset;ok=(col>=0)&(col<H)
        a,b,c,col=a[ok],b[ok],c[ok],col[ok]
        rr.append(a*n+b);cc.append(col*n+c);vv.append(J[side][a,b,c]*chain[col,c])
    return coo_matrix((np.concatenate(vv),(np.concatenate(rr),np.concatenate(cc))),shape=(H*n,H*n)).tocsc()


def solve(model,T,initial_path,initial,gap=None,weight=None,cap=np.inf,tol=1e-9,max_iter=50,verbose=False,**inputs):
    if np.isfinite(cap):raise ValueError('This solver has no active issuance cap')
    z=to_coordinates(model,initial_path);logs=[];H,n=z.shape
    for it in range(max_iter):
        x=from_coordinates(model,z);f=evaluate(model,T,x,initial,gap,weight,**inputs);error=float(abs(f).max())
        logs.append(dict(iteration=it,max_scaled_residual=error,merit=float(np.linalg.norm(f))))
        if verbose:print('Positive Newton',H,it,error,flush=True)
        if error<tol:return x,logs
        J=jacobian(model,T,x,initial,gap,weight,**inputs);dz=spsolve(J,-f.ravel()).reshape(H,n)
        step=1.;merit=np.linalg.norm(f)
        while step>=1/16384:
            zz=z+step*dz
            with np.errstate(invalid='ignore',divide='ignore',over='ignore'):
                xx=from_coordinates(model,zz);ff=evaluate(model,T,xx,initial,gap,weight,**inputs)
            if np.isfinite(ff).all() and np.linalg.norm(ff)<merit:break
            step/=2
        if step<1/16384:raise PathFailure('Positive Newton line search failed',x,logs,f)
        z=zz;logs[-1]['step']=step
    raise PathFailure('Positive Newton iteration limit',x,logs,f)
