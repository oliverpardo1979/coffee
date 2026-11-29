"""Finite event-tree equilibrium with a sovereign optimal-stopping option.

At each listed review date, an iid positive enforcement cost is observed. The
government chooses repayment or one restructuring episode. After that episode
there is a fixed exclusion spell and reentry, but no repeat default. Default
dates and probabilities are not imposed. The finite review window and the
one-episode restriction are explicit approximations, not a global Markov solve.
"""
import numpy as np
from scipy.sparse import coo_matrix, bmat, eye
from scipy.sparse.linalg import spsolve,splu
from long_debt_path import program, PathFailure


def enforcement(gain, scale):
    """E[max(VR,VD-nu)], nu exponential with positive mean scale."""
    positive = gain.real > 0
    excess = np.where(positive, gain, 0.)
    p = -np.expm1(-excess/scale)
    option = excess-scale*p
    derivative = np.where(positive, (1-p)/scale, 0.)
    return p, option, derivative


def bordered_step(J,f,K):
    """Eliminate the large private block before the small decision border.

    This changes linear algebra only. A residual check tests the complete
    Newton system, so an inaccurate Schur solve cannot silently be accepted.
    """
    nn=len(f)-K;A=J[:nn,:nn].tocsc();B=J[:nn,nn:].toarray()
    C=J[nn:,:nn];D=J[nn:,nn:].toarray()
    lu=splu(A);a=lu.solve(-f[:nn]);W=lu.solve(B)
    S=D-C@W;dp=np.linalg.solve(S,-f[nn:]-C@a)
    step=np.r_[a-W@dp,dp]
    error=float(abs(J@step+f).max())
    if error>1e-6*max(1.,float(abs(f).max())):
        step=spsolve(J,-f)
    return step


class DefaultTree:
    def __init__(self, model, T, common, H=320, dates=(4,8,12,16), delay=0,
                 incidence='external', haircut=.5, exclusion=8, tfp_loss=.02,
                 enforcement_scale=.25, fixed_cost=0., availability=None):
        self.m,self.T,self.common=model,T,common
        self.H,self.dates,self.delay=H,np.array(dates,dtype=int),delay
        self.K=len(dates);self.n=model.n
        self.availability=np.ones(self.K) if availability is None else np.array(availability,dtype=float)
        if len(self.availability)!=self.K or np.any(self.availability<0) or np.any(self.availability>1):raise ValueError('Invalid opportunity availability')
        if any(self.dates<1) or any(self.dates>=H-2) or len(set(dates))!=len(dates):
            raise ValueError('Invalid review dates')
        self.incidence,self.haircut=incidence,haircut
        self.exclusion,self.tfp_loss=exclusion,tfp_loss
        self.enforcement_scale,self.fixed_cost=enforcement_scale,fixed_cost
        self.starts=[];self.ends=[];self.branch=[]
        count=H
        for t in self.dates:
            self.starts.append(count);ids=np.arange(count,count+H-t)
            self.branch.append(ids);self.ends.append(ids[-1]);count+=H-t
        self.N=count
        self.parent=np.arange(count)-1;self.succ=np.arange(count)+1
        self.time=np.arange(H).tolist();self.last=[H-1]
        for t,ids in zip(self.dates,self.branch):
            self.parent[ids[0]]=t-1;self.succ[ids[-1]]=ids[-1]
            self.time.extend(range(t,H));self.last.append(ids[-1])
        self.succ[H-1]=H-1;self.time=np.array(self.time)
        self.last=np.array(self.last);self.forks=self.dates-1
        g,w=program(model,H,delay=delay)
        self.gap,self.weight=g[self.time],w[self.time]
        z=np.zeros(self.n);gu=np.zeros(self.n);gl=np.zeros(self.n)
        for j in range(self.n):
            a=z.astype(complex);a[j]=1e-20j
            gu[j]=model.utility(z,a).imag/1e-20
            gl[j]=model.utility(a,z).imag/1e-20
        self.tail_gradient=np.linalg.solve((np.eye(self.n)-model.gov_discount*T).T,
                                           gl+gu@T)
        self.intensity=1.

    def kwargs(self):
        hD=np.zeros(self.N);hF=hD.copy();closed=hD.copy();loss=hD.copy()
        for ids in self.branch:
            if self.incidence in ['domestic','joint']:hD[ids[0]]=self.intensity*self.haircut
            if self.incidence in ['external','joint']:hF[ids[0]]=self.intensity*self.haircut
            span=ids[:self.exclusion]
            closed[span]=self.intensity;loss[span]=self.intensity*self.tfp_loss
        return dict(gap=self.gap,feedback_weight=self.weight,hD=hD,hF=hF,
                    closed=closed,tfp_loss=loss)

    def arrays(self,x):
        lag=x[self.parent].copy();lag[0]=self.common
        lead=x[self.succ].copy();lead[self.last]=x[self.last]@self.T.T
        return lag,lead

    def values(self,x,with_gradient=False):
        lag,_=self.arrays(x);delta=self.m.gov_discount
        flow=self.m.utility(lag,x)-self.m.utility_ss
        tail=x[self.last]@self.tail_gradient
        valsD=[];weightsD=[]
        for j,ids in enumerate(self.branch):
            powers=delta**np.arange(len(ids))
            valsD.append(powers@flow[ids]+delta**len(ids)*tail[j+1]-self.fixed_cost)
            if with_gradient:
                weights=np.zeros(self.N+self.K+1)
                weights[ids]=powers;weights[self.N+j+1]=delta**len(ids)
                weightsD.append(weights)
        gains=np.zeros(self.K,dtype=x.dtype);pstar=gains.copy();value=tail[0]
        gain_gradient=np.zeros((self.K,self.N+self.K+1)) if with_gradient else None
        weight=np.zeros(self.N+self.K+1)
        if with_gradient:weight[self.N]=1.
        mapping={int(t):j for j,t in enumerate(self.dates)}
        repayment_values=np.zeros(self.K,dtype=x.dtype)
        for t in range(self.H-1,-1,-1):
            value=flow[t]+delta*value
            if with_gradient:weight*=delta;weight[t]+=1
            if t in mapping:
                j=mapping[t];repayment_values[j]=value;gains[j]=valsD[j]-value
                prob,option,_=enforcement(gains[j],self.enforcement_scale)
                prob*=self.availability[j];option*=self.availability[j]
                pstar[j]=prob
                if with_gradient:
                    gain_gradient[j]=weightsD[j]-weight
                    weight=(1-float(prob))*weight+float(prob)*weightsD[j]
                value+=option
        return dict(gain=gains,pstar=pstar,value=value,flow=flow,
                    value_default=np.array(valsD),value_repay=repayment_values,
                    gain_gradient=gain_gradient)

    def residual(self,x,p,with_parts=False):
        lag,lead=self.arrays(x);kw=self.kwargs()
        nextD,nextF=kw['hD'][self.succ],kw['hF'][self.succ]
        r=self.m.residual(lag,x,lead,next_hD=nextD,next_hF=nextF,**kw).T
        main=r[self.forks].copy()
        altkw={k:v[self.forks] for k,v in kw.items()}
        alt=self.m.residual(lag[self.forks],x[self.forks],x[self.starts],
                            next_hD=kw['hD'][self.starts],next_hF=kw['hF'][self.starts],**altkw).T
        r[self.forks]+=p[:,None]*(alt-main)
        values=self.values(x)
        result=np.r_[r.ravel(),p-values['pstar']]
        return (result,(lag,lead,kw,main,alt,values)) if with_parts else result

    def jacobian(self,x,p,parts,hazard=False,states_only=False):
        lag,lead,kw,main,alt,values=parts
        n,N,K=self.n,self.N,self.K
        allargs=[lag,x,lead]
        nextkw=dict(next_hD=kw['hD'][self.succ],next_hF=kw['hF'][self.succ])
        forkargs=[lag[self.forks],x[self.forks],x[self.starts]]
        fkw={k:v[self.forks] for k,v in kw.items()}
        fkw.update(next_hD=kw['hD'][self.starts],next_hF=kw['hF'][self.starts])
        J=[];Jalt=[]
        for side in range(3):
            a=np.empty((N,n,n));b=np.empty((K,n,n))
            for j in range(n):
                aa=[v.astype(complex) for v in allargs];aa[side][:,j]+=1e-20j
                a[:,:,j]=self.m.residual(*aa,**kw,**nextkw).T.imag/1e-20
                bb=[v.astype(complex) for v in forkargs];bb[side][:,j]+=1e-20j
                b[:,:,j]=self.m.residual(*bb,**fkw).T.imag/1e-20
            J.append(a);Jalt.append(b)
        for side in [0,1]:J[side][self.forks]=(1-p[:,None,None])*J[side][self.forks]+p[:,None,None]*Jalt[side]
        J[2][self.forks]*=(1-p[:,None,None])
        J[1][self.last]+=J[2][self.last]@self.T
        rr=[];cc=[];vv=[]
        def blocks(data,row_nodes,col_nodes):
            a,b,c=np.nonzero(abs(data)>1e-14)
            valid=col_nodes[a]>=0
            rr.append(row_nodes[a[valid]]*n+b[valid]);cc.append(col_nodes[a[valid]]*n+c[valid]);vv.append(data[a[valid],b[valid],c[valid]])
        ids=np.arange(N)
        blocks(J[0],ids,self.parent);blocks(J[1],ids,ids)
        successor=self.succ.copy();successor[self.last]=-1
        blocks(J[2],ids,successor)
        blocks(p[:,None,None]*Jalt[2],self.forks,np.array(self.starts))
        A=coo_matrix((np.concatenate(vv),(np.concatenate(rr),np.concatenate(cc))),shape=(N*n,N*n)).tocsc()
        if states_only:return A
        a,b=np.nonzero(abs(alt-main)>1e-14)
        probability_derivative=(1-p) if hazard else np.ones(K)
        B=coo_matrix(((alt-main)[a,b]*probability_derivative[a],(self.forks[a]*n+b,a)),shape=(N*n,K)).tocsc()
        vg=self.values(x,with_gradient=True)
        flowgrad=np.empty((N,n))
        for j in range(n):
            aa=x.astype(complex);aa[:,j]+=1e-20j
            flowgrad[:,j]=self.m.utility(lag,aa).imag/1e-20
        slope=(self.hazard_target(vg['gain'])[1] if hazard
               else self.availability*enforcement(vg['gain'],self.enforcement_scale)[2])
        rlow=[];clow=[];vlow=[]
        for j in range(K):
            gradient=-slope[j]*vg['gain_gradient'][j,:N,None]*flowgrad
            gradient[self.last]+=-slope[j]*vg['gain_gradient'][j,N:,None]*self.tail_gradient
            a,b=np.nonzero(abs(gradient)>1e-14)
            rlow.append(np.full(len(a),j));clow.append(a*n+b);vlow.append(gradient[a,b])
        C=coo_matrix((np.concatenate(vlow),(np.concatenate(rlow),np.concatenate(clow))),shape=(K,N*n)).tocsc()
        return bmat([[A,B],[C,eye(K,format='csc')]],format='csc')

    def seed(self,repayment_path):
        x=np.vstack([repayment_path]+[repayment_path[t:] for t in self.dates])
        return x,np.zeros(self.K)

    def hazard_target(self,gain):
        base,option,derivative=enforcement(gain,self.enforcement_scale)
        target=np.zeros(self.K,dtype=gain.dtype);slope=target.copy()
        for j,a in enumerate(self.availability):
            if a==1:
                target[j]=(gain[j] if gain[j].real>0 else 0.)/self.enforcement_scale
                slope[j]=1/self.enforcement_scale if gain[j].real>0 else 0.
            else:
                target[j]=-np.log1p(-a*base[j])
                slope[j]=a*derivative[j]/(1-a*base[j])
        return target,slope

    def solve(self,x,p,tol=1e-8,max_iter=35,verbose=True,merit='linf'):
        x,p=x.copy(),p.copy();logs=[]
        for it in range(max_iter):
            f,parts=self.residual(x,p,with_parts=True);error=float(abs(f).max())
            merit_value=float(np.linalg.norm(f)) if merit=='l2' else error
            logs.append(dict(iteration=it,residual=error,p=p.tolist()))
            if verbose:print('Tree Newton',self.N,it,error,'p',p,flush=True)
            if error<tol:return x,p,logs
            J=self.jacobian(x,p,parts)
            step=bordered_step(J,f,self.K);dx=step[:-self.K].reshape(self.N,self.n);dp=step[-self.K:]
            alpha=1.
            while alpha>=1/8192:
                xx,pp=x+alpha*dx,np.clip(p+alpha*dp,0.,1.)
                with np.errstate(invalid='ignore',divide='ignore',over='ignore'):
                    ff=self.residual(xx,pp)
                trial_merit=float(np.linalg.norm(ff)) if merit=='l2' else float(abs(ff).max())
                if np.isfinite(ff).all() and trial_merit<merit_value:break
                alpha/=2
            if alpha<1/8192:raise PathFailure('Tree Newton line search failed',x,logs,f)
            x,p=xx,pp;logs[-1]['step']=alpha
        raise PathFailure('Tree Newton iteration limit',x,logs,self.residual(x,p))

    def solve_hazard(self,x,p,tol=1e-8,max_iter=60,verbose=True):
        """Equivalent coordinates q=-log(1-p), avoiding an upper p boundary."""
        x=x.copy();q=-np.log1p(-np.clip(p,0.,1-1e-14));logs=[]
        def residual(xx,qq,parts=False):
            pp=-np.expm1(-qq);ff,aux=self.residual(xx,pp,True)
            gain=aux[-1]['gain'];ff[-self.K:]=qq-self.hazard_target(gain)[0]
            return (ff,aux,pp) if parts else ff
        for it in range(max_iter):
            f,parts,p=residual(x,q,True);error=float(abs(f).max())
            economic_error=float(abs(self.residual(x,p)).max())
            logs.append(dict(iteration=it,residual=error,economic_residual=economic_error,p=p.tolist(),hazard=q.tolist()))
            if verbose:print('Hazard Newton',self.N,it,error,'p',p,flush=True)
            if economic_error<tol:return x,p,logs
            J=self.jacobian(x,p,parts,hazard=True);step=bordered_step(J,f,self.K)
            dx=step[:-self.K].reshape(self.N,self.n);dq=step[-self.K:]
            alpha=1.;merit=float(np.linalg.norm(f))
            while alpha>=1/16384:
                xx=x+alpha*dx;qq=np.maximum(q+alpha*dq,0.)
                with np.errstate(invalid='ignore',divide='ignore',over='ignore'):
                    ff=residual(xx,qq)
                if np.isfinite(ff).all() and np.linalg.norm(ff)<merit:break
                alpha/=2
            if alpha<1/16384:raise PathFailure('Hazard Newton line search failed',x,logs,f)
            x,q=xx,qq;logs[-1]['step']=alpha
        raise PathFailure('Hazard Newton iteration limit',x,logs,residual(x,q))
