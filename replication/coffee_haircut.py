"""One unexpected haircut of inherited one-quarter public debt.

No future default, exclusion or extra output penalty is priced. New proceeds b,
bgf and private assets bf retain the original units. The no-default implementation
is imported, never edited. Batch rows enable sparse nonlinear path solution.
"""
from dataclasses import dataclass
import numpy as np
from coffee_dynamics import Model

@dataclass(frozen=True)
class Haircut:
 incidence: str='joint'
 size: float=0.
 normalization: str='proportional'
 def __post_init__(self):
  if self.incidence not in ['external','domestic','joint']:raise ValueError('Unknown incidence')
  if self.normalization not in ['proportional','relief_current_GDP']:raise ValueError('Unknown normalization')
  if self.size<0 or (self.normalization=='proportional' and self.size>1):raise ValueError('Invalid haircut size')

class HaircutModel(Model):
 def __init__(self,haircut=None,**kwargs):
  self.haircut=haircut or Haircut()
  super().__init__(**kwargs)
 def unpack(self,x):
  a=np.asarray(x)
  if a.ndim==2:return dict(zip(self.names,(self.base+self.scales*a).T))
  return super().unpack(x)
 def contract(self,lag,d,event=0.):
  s=self.s;p=self.p;G=s['G'];spec=self.haircut
  principalD=lag['b']/(d['Pi']*G)
  principalF=d['Z']*lag['bgf']/(s['Pistar']*G)
  dueD=lag['R']*principalD;dueF=lag['Rf']*principalF
  selectD=float(spec.incidence in ['domestic','joint']);selectF=float(spec.incidence in ['external','joint'])
  eligible=selectD*dueD+selectF*dueF
  h=spec.size*event if spec.normalization=='proportional' else spec.size*event*d['y']/eligible
  hD=selectD*h;hF=selectF*h
  lossD=hD*dueD;lossF=hF*dueF
  principal_lossD=hD*principalD;principal_lossF=hF*principalF
  interestD=(lag['R']-1)*principalD;interestF=(lag['Rf']-1)*principalF
  interest_lossD=hD*interestD;interest_lossF=hF*interestF
  return dict(hD=hD,hF=hF,principalD=principalD,principalF=principalF,dueD=dueD,dueF=dueF,
   paidD=(1-hD)*dueD,paidF=(1-hF)*dueF,lossD=lossD,lossF=lossF,
   principal_lossD=principal_lossD,principal_lossF=principal_lossF,
   interest_lossD=interest_lossD,interest_lossF=interest_lossF,
   cash_interest=(1-hD)*interestD+(1-hF)*interestF,
   relief=lossD+lossF,relief_ratio=(lossD+lossF)/d['y'],
   price_new_D=1/d['R'],price_new_F=1/d['Rf'],
   face_new_D=d['R']*d['b'],face_new_F_foreign=d['Rf']*d['bgf'])
 def residual(self,xlag,x,xlead,innovation=0.,details=False,event=0.):
  r,labels,sources,v=super().residual(xlag,x,xlead,innovation,details=True)
  lag=self.unpack(xlag);d=self.unpack(x);terms=self.contract(lag,d,event)
  dcash=v['dp']+terms['cash_interest'];p=self.p;s=self.s
  row={k:i for i,k in enumerate(labels)}
  r[row['Ricardian_budget']]+=terms['lossD']
  r[row['fiscal_total_deficit_rule']]=(dcash/d['y']-s['fiscal_target'])/.03
  r[row['domestic_debt_flow']]=(d['b']-(1-terms['hD'])*terms['principalD']-p['phi_B']*dcash)/s['b']
  r[row['foreign_public_debt_flow']]=(d['Z']*d['bgf']-(1-terms['hF'])*terms['principalF']-(1-p['phi_B'])*dcash)/s['bgf']
  if details:return r,labels,sources,dict(v,**terms,cash_deficit=dcash)
  return r
 def accounting(self,lagvec,vec,event=0.):
  a=super().accounting(lagvec,vec);lag=self.unpack(lagvec);d=self.unpack(vec);v=self.derive(d,lag)
  t=self.contract(lag,d,event);s=self.s
  a['government_budget']=v['gp']+t['paidD']+t['paidF']-v['rec']-d['b']-d['Z']*d['bgf']
  # Operational cash current account. Principal cancellation is a separate stock-flow adjustment.
  cc=a['current_account']+t['interest_lossF']
  stockflow=t['principal_lossF']
  asset_change=d['Z']*(d['bf']-lag['bf']/(s['Pistar']*s['G']))
  liability_change=d['Z']*(d['bgf']-lag['bgf']/(s['Pistar']*s['G']))
  a['balance_of_payments']=asset_change-liability_change-cc-stockflow
  a['current_account']=cc
  a['total_deficit_ratio']=(v['dp']+t['cash_interest'])/d['y']
  a.update(t)
  a.update(contractual_deficit_ratio=v['dt']/d['y'],cash_interest=t['cash_interest'],
   foreign_principal_stockflow_adjustment=stockflow,ricardian_consumption=d['co'],
   nonricardian_consumption=v['cl'],private_foreign_assets=d['bf'],
   new_domestic_proceeds=d['b'],new_external_proceeds_domestic=d['Z']*d['bgf'],
   government_relief=t['relief'],domestic_creditor_loss=t['lossD'],foreign_creditor_loss=t['lossF'])
  return a
