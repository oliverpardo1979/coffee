"""Ordered-QZ stable-subspace solution for A E[x+]+B x+C x-+D shocks=0.
The companion includes zero/infinite roots from static blocks. Full projection
rank and a regular pencil are checked, not just a root count.
"""
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'.runtime_deps'))
import numpy as np
from scipy.linalg import ordqz

def solve_qz(A,B,C,D,tol=1e-7):
 n=B.shape[0];eye=np.eye(n);zero=np.zeros((n,n))
 H=np.block([[-B,-C],[eye,zero]]);J=np.block([[A,zero],[zero,eye]])
 AA,BB,alpha,beta,Q,Z=ordqz(H,J,sort='iuc',output='complex')
 eps=1e-11
 deg=(abs(alpha)<eps)&(abs(beta)<eps)
 vals=np.divide(alpha,beta,out=np.full(alpha.shape,np.inf+0j),where=abs(beta)>eps)
 mods=abs(vals);stable=mods<1-tol;unit=np.isfinite(mods)&(abs(mods-1)<=tol)
 count=int(stable.sum())
 info=dict(n=n,pencil_dimension=2*n,stable_roots=count,unstable_roots=int((mods>1+tol).sum()),unit_roots=int(unit.sum()),degenerate_pairs=int(deg.sum()),infinite_roots=int((~np.isfinite(mods)).sum()),tolerance=tol,eigenvalues=[dict(real=float(z.real) if np.isfinite(z.real) else None,imag=float(z.imag) if np.isfinite(z.imag) else None,modulus=float(abs(z)) if np.isfinite(abs(z)) else None) for z in vals],status='UNDETERMINED')
 if deg.any():info['status']='SINGULAR_PENCIL';return info,None,None
 if unit.any():info['status']='UNIT_ROOT_OR_BOUNDARY';return info,None,None
 if count>n:info['status']='INDETERMINATE_STABLE_SUBSPACE';return info,None,None
 if count<n:info['status']='NO_STABLE_SOLUTION_FOR_GENERIC_INITIAL_HISTORY';return info,None,None
 Zu=Z[:n,:n];Zl=Z[n:,:n];sing=np.linalg.svd(Zl,compute_uv=False);rank=np.linalg.matrix_rank(Zl,tol=1e-9)
 info.update(projection_rank=int(rank),projection_min_singular=float(sing.min()),projection_condition=float(sing.max()/sing.min()))
 if rank<n:info['status']='STABLE_PROJECTION_RANK_FAILURE';return info,None,None
 T=np.linalg.solve(Zl.T,Zu.T).T
 info['policy_imaginary_max']=float(abs(T.imag).max());T=T.real
 M=A@T+B
 try:R=np.linalg.solve(M,-D)
 except np.linalg.LinAlgError:info['status']='SINGULAR_SHOCK_MAPPING';return info,None,None
 poly=A@T@T+B@T+C
 info.update(status='UNIQUE_STABLE_LOCAL_SOLUTION',spectral_radius=float(max(abs(np.linalg.eigvals(T)))),quadratic_policy_residual=float(abs(poly).max()),shock_mapping_residual=float(abs(M@R+D).max()),stable_max_modulus=float(mods[stable].max()),unstable_min_finite_modulus=float(mods[(mods>1+tol)&np.isfinite(mods)].min()) if np.any((mods>1+tol)&np.isfinite(mods)) else None)
 if info['policy_imaginary_max']>1e-7 or info['quadratic_policy_residual']>1e-7 or info['shock_mapping_residual']>1e-7 or info['spectral_radius']>=1-tol:
  info['status']='NUMERICAL_POLICY_CHECK_FAILED';return info,None,None
 return info,T,R
