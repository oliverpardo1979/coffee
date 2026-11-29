"""Batched sparse Newton, one surprise event at t=0 and no future default.
Terminal x[H]=T*x[H-1] is the unchanged local no-default stable manifold.
"""
import numpy as np
from scipy.sparse import bmat,csc_matrix
from scipy.sparse.linalg import spsolve

def solve_path(model,T,initial,innovation=0.,tol=1e-10,max_iter=12,verbose=False):
 x=initial.copy();H,n=x.shape;zero=np.zeros((1,n));eps=np.zeros(H);eps[0]=innovation
 event=np.zeros(H);event[0]=1.;logs=[]
 def arguments(path):return [np.vstack([zero,path[:-1]]),path,np.vstack([path[1:],T@path[-1]])]
 def residual(path):return model.residual(*arguments(path),eps,event=event).T
 for it in range(max_iter):
  f=residual(x);err=float(abs(f).max());logs.append(dict(iteration=it,max_scaled_residual=err))
  if verbose:print('Newton',H,it,err,flush=True)
  if err<tol:return x,logs
  args=arguments(x);der=[]
  for side in range(3):
   J=np.empty((H,n,n))
   for j in range(n):
    a=[v.astype(complex) for v in args];a[side][:,j]+=1e-20j
    J[:,:,j]=model.residual(*a,eps,event=event).T.imag/1e-20
   der.append(J)
  blocks=[[None for _ in range(H)] for _ in range(H)]
  for t in range(H):
   if t:blocks[t][t-1]=csc_matrix(der[0][t])
   blocks[t][t]=csc_matrix(der[1][t]+(der[2][t]@T if t==H-1 else 0))
   if t<H-1:blocks[t][t+1]=csc_matrix(der[2][t])
  delta=spsolve(bmat(blocks,format='csc'),-f.ravel()).reshape(H,n)
  alpha=1.
  while alpha>=1/256:
   trial=x+alpha*delta
   with np.errstate(invalid='ignore',divide='ignore',over='ignore'):
    ff=residual(trial)
   if np.isfinite(ff).all() and abs(ff).max()<err:break
   alpha/=2
  if alpha<1/256:raise RuntimeError('Nonlinear line search failed')
  x=trial;logs[-1]['step']=alpha
 raise RuntimeError('Nonlinear convergence tolerance not reached')
