"""Nonlinear perfect-foresight transition with fiscal programs and market limits."""
import numpy as np
from scipy.sparse import bmat,csc_matrix
from scipy.sparse.linalg import spsolve

class PathFailure(RuntimeError):
 def __init__(self,message,x,logs,residual):
  super().__init__(message);self.x=x;self.logs=logs;self.residual=residual

def solve(model,T,initial,lag0,gap,weight,cap=np.inf,tol=1e-9,max_iter=35,verbose=False):
 x=initial.copy();H,n=x.shape;history=lag0[None,:];logs=[]
 def args(path):return [np.vstack([history,path[:-1]]),path,np.vstack([path[1:],T@path[-1]])]
 def residual(path):return model.residual(*args(path),gap=gap,feedback_weight=weight,cap=cap).T
 for it in range(max_iter):
  f=residual(x);err=float(abs(f).max());logs.append(dict(iteration=it,max_scaled_residual=err))
  if verbose:print('Newton',H,it,err,flush=True)
  if err<tol:return x,logs
  aa=args(x);der=[]
  for side in range(3):
   J=np.empty((H,n,n))
   for j in range(n):
    a=[v.astype(complex) for v in aa];a[side][:,j]+=1e-20j
    J[:,:,j]=model.residual(*a,gap=gap,feedback_weight=weight,cap=cap).T.imag/1e-20
   der.append(J)
  blocks=[[None]*H for _ in range(H)]
  for t in range(H):
   if t:blocks[t][t-1]=csc_matrix(der[0][t])
   blocks[t][t]=csc_matrix(der[1][t]+(der[2][t]@T if t==H-1 else 0))
   if t<H-1:blocks[t][t+1]=csc_matrix(der[2][t])
  dx=spsolve(bmat(blocks,format='csc'),-f.ravel()).reshape(H,n);alpha=1.
  while alpha>=1/1024:
   trial=x+alpha*dx
   with np.errstate(invalid='ignore',divide='ignore',over='ignore'):
    ff=residual(trial)
   if np.isfinite(ff).all() and abs(ff).max()<err:break
   alpha/=2
  if alpha<1/1024:raise PathFailure('Newton line search failed',x,logs,f)
  x=trial;logs[-1]['step']=alpha
 raise PathFailure('Newton iteration limit',x,logs,residual(x))

def program(model,H,delay=0,half_life=8.):
 t=np.arange(H);gap0=.045-model.dp_ss
 # All four quarters of 2027 have exactly the same primary-deficit target.
 elapsed=np.maximum(t-3-delay,0);gap=gap0*2.**(-elapsed/half_life)
 weight=np.where(t<4+delay,0.,1.)
 return gap,weight

def initial_history(model,net_ratio=.602):
 d=model.ss.copy()
 # Data ratio uses the sum of four nominal quarters, not four times the latest.
 annual_GDP=sum((model.s['Pi']*model.s['G'])**(-j) for j in range(4))
 extra=annual_GDP*net_ratio-4*model.net_debt_anchor
 d['b']+=model.p['phi_B']*extra;d['bgf']+=(1-model.p['phi_B'])*extra
 return model.pack(d)
