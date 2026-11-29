"""Geometrically amortizing fixed-coupon debt, fiscal programs and issuance caps.
This prototype pays contracts fully. Funding quotes retain COFFEE's reduced-form
country wedge, not an endogenous expected-default-loss premium.
"""
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'.runtime_deps'))
import numpy as np
from coffee_dynamics import Model,NAMES

class BatchCore(Model):
 def unpack(self,x):
  a=np.asarray(x)
  if a.ndim==2:return dict(zip(self.names,(self.base+self.scales*a).T))
  return super().unpack(x)

class LongDebt:
 def __init__(self,yearsD=10.,yearsF=10.,assets_ratio=.03,debt_feedback=.08,cap=np.inf):
  self.core=BatchCore();self.s=self.core.s;self.p=self.core.p;self.a=self.core.a
  self.names=NAMES+['qD','qF','cg'];self.n=len(self.names);self.index={k:i for i,k in enumerate(self.names)}
  if min(yearsD,yearsF)<.25:raise ValueError('Maturity below one quarter')
  self.deltaD=1/(4*yearsD);self.deltaF=1/(4*yearsF);self.survD=1-self.deltaD;self.survF=1-self.deltaF
  self.payD=self.s['R']-self.survD;self.payF=self.s['Rf']-self.survF
  self.ag=4*assets_ratio;self.assets_ratio=assets_ratio;self.debt_feedback=debt_feedback;self.cap=cap
  self.base=np.r_[self.core.base,[1.,1.,self.s['cg']]];self.base[self.index['b']]+=self.ag
  self.scales=np.where(self.base>0,self.base,1.);self.ss=self.unpack(np.zeros(self.n))
  self.net_debt_anchor=(self.s['b']+self.s['bgf'])/4
  self.dp_ss=self.core.steady_derived['dp'];self.row={k:i for i,k in enumerate(self.core.residual(np.zeros(38),np.zeros(38),np.zeros(38),details=True)[1])}
 def unpack(self,x):
  a=np.asarray(x);v=self.base+self.scales*a
  return dict(zip(self.names,v.T if a.ndim==2 else v))
 def pack(self,d):return (np.array([d[k] for k in self.names])-self.base)/self.scales
 def to_core(self,x):return (self.base[:38]+self.scales[:38]*np.asarray(x)[...,:38]-self.core.base)/self.core.scales
 def flows(self,lag,x):
  l=self.unpack(lag);d=self.unpack(x);v=self.core.derive(d,l).copy();G=self.s['G']
  v['gp']+=v['pdF']*(d['cg']-self.s['cg']);v['dp']=v['gp']-v['rec'];v['yexp']+=v['pdF']*(d['cg']-self.s['cg'])
  oldD=l['b']/(d['Pi']*G);oldF=d['Z']*l['bgf']/(self.s['Pistar']*G);oldA=self.ag/(d['Pi']*G)
  issueD=d['b']-self.survD*oldD;issueF=d['bgf']-self.survF*l['bgf']/(self.s['Pistar']*G)
  fundsD=d['qD']*issueD;fundsF=d['Z']*d['qF']*issueF
  couponD=(self.payD-self.deltaD)*oldD;couponF=(self.payF-self.deltaF)*oldF
  asset_interest=(l['R']-1)*oldA;asset_netflow=l['R']*oldA-self.ag
  dt=v['dp']+couponD+couponF-asset_interest
  gross=np.where(fundsD.real>0,fundsD,0.)+np.where(fundsF.real>0,fundsF,0.)
  return dict(v,oldD=oldD,oldF=oldF,oldA=oldA,issueD=issueD,issueF=issueF,fundsD=fundsD,fundsF=fundsF,
   couponD=couponD,couponF=couponF,serviceD=self.payD*oldD,serviceF=self.payF*oldF,
   amortD=self.deltaD*oldD,amortF=self.deltaF*oldF,asset_interest=asset_interest,asset_netflow=asset_netflow,
   dt=dt,gross=gross,net_face_ratio=(d['b']+d['Z']*d['bgf']-self.ag)/(4*d['y']),
   net_market_ratio=(d['qD']*d['b']+d['Z']*d['qF']*d['bgf']-self.ag)/(4*d['y']))
 def target(self,lag,gap,feedback_weight=1.):
  l=self.unpack(lag);net=(l['b']+l['Z']*l['bgf']-self.ag)/(4*l['y'])
  return self.dp_ss+gap-feedback_weight*self.debt_feedback*(net-self.net_debt_anchor)
 def residual(self,lag,x,lead,innovation=0.,gap=0.,feedback_weight=1.,cap=None):
  r=self.core.residual(self.to_core(lag),self.to_core(x),self.to_core(lead),innovation)
  d=self.unpack(x);l=self.unpack(lag);n=self.unpack(lead);v=self.flows(lag,x);vn=self.flows(x,lead);s=self.s;p=self.p
  oldincome=l['R']*v['oldD'];newincome=(self.payD+self.survD*d['qD'])*v['oldD']-l['R']*v['oldA']
  r[self.row['Ricardian_budget']]+=(d['qD']-1)*d['b']-self.ag-(newincome-oldincome)
  r[self.row['domestic_goods']]-=(d['cg']-s['cg'])/s['yd']
  r[self.row['GDP_expenditure']]-=v['pdF']*(d['cg']-s['cg'])
  r[self.row['fiscal_total_deficit_rule']]=(d['ig']-s['ig'])/s['ig']
  r[self.row['domestic_debt_flow']]=(v['fundsD']-v['amortD']-(self.ag-v['oldA'])-p['phi_B']*v['dt'])/s['b']
  r[self.row['foreign_public_debt_flow']]=(v['fundsF']-v['amortF']-(1-p['phi_B'])*v['dt'])/s['bgf']
  # Funding wedge uses contractual debt, not a debt value mechanically reduced
  # by a fall in its own price. Market and book valuations are reported apart.
  debtgap=(d['b']-self.ag+d['Z']*(d['bgf']-d['bf']))/d['y']-(s['b']+s['bgf']-s['bf'])
  r[self.row['sovereign_premium']]=(np.log(d['pg']/(1+s['premium']))-p['Phi']*debtgap-d['u'])/.01
  M=s['beta']*vn['lam']/(v['lam']*n['Pi']*s['G']**p['sigma'])
  priceD=d['qD']-M*(self.payD+self.survD*n['qD'])
  priceF=d['qF']-(self.payF+self.survF*n['qF'])/d['Rf']
  fiscal_slack=self.target(lag,gap,feedback_weight)-v['dp']/d['y']
  limit=self.cap if cap is None else cap
  if np.all(np.isinf(limit)):
   fiscal=-fiscal_slack/.03
  else:
   access_slack=limit-v['gross']/d['y']
   fiscal=-np.where(fiscal_slack.real<access_slack.real,fiscal_slack,access_slack)/.03
  return np.concatenate([r,np.array([priceD,priceF,fiscal])],axis=0)
 def linearize(self):
  z=np.zeros(self.n);J=[]
  for side in range(3):
   a=np.zeros((self.n,self.n))
   for j in range(self.n):
    args=[z.astype(complex) for _ in range(3)];args[side][j]=1e-20j;a[:,j]=self.residual(*args).imag/1e-20
   J.append(a)
  D=self.residual(z,z,z,innovation=1e-20j).imag[:,None]/1e-20
  return J[2],J[1],J[0],D
 def accounting(self,lag,x,gap=0.,feedback_weight=1.,cap=None):
  d=self.unpack(x);l=self.unpack(lag);v=self.flows(lag,x);s=self.s
  ric=(1+s['tau_c'])*(1-self.p['f'])*d['co']+d['qD']*d['b']-self.ag+d['Z']*d['bf']+s['to']-((1-s['tau_N_o'])*d['v']*(1-self.p['f'])*v['No']+(self.payD+self.survD*d['qD'])*v['oldD']-l['R']*v['oldA']+l['Rf']*d['Z']*l['bf']/(s['Pistar']*s['G'])+(1-s['tau_D'])*v['D']+v['privateoil'])
  gov=v['gp']+v['serviceD']+v['serviceF']-v['rec']-v['fundsD']-v['fundsF']-v['asset_netflow']
  cc=v['tb']+s['rem']-v['remutil']+(l['Rf']-1)*d['Z']*l['bf']/(s['Pistar']*s['G'])-v['couponF']
  private_change=d['Z']*(d['bf']-l['bf']/(s['Pistar']*s['G']))
  external_balance=private_change-(v['fundsF']-v['amortF'])-cc
  limit=self.cap if cap is None else cap
  target=self.target(lag,gap,feedback_weight);actual=v['dp']/d['y'];slack=limit-v['gross']/d['y']
  return dict(Y=d['y'],C=v['c'],Co=d['co'],Cl=v['cl'],I=d['I'],Ig=d['ig'],Cg=d['cg'],H=v['H'],Hl=v['Hl'],qD=d['qD'],qF=d['qF'],
   primary_deficit_ratio=actual,primary_target=target,total_deficit_ratio=v['dt']/d['y'],
   gross_face_debt_ratio=(d['b']+d['Z']*d['bgf'])/(4*d['y']),net_face_debt_ratio=v['net_face_ratio'],net_market_debt_ratio=v['net_market_ratio'],
   government_assets_ratio=self.ag/(4*d['y']),gross_financing_ratio=v['gross']/d['y'],access_slack=slack,fiscal_slack=target-actual,
   binding_access=np.where(slack.real<1e-7,1.,0.),government_budget=gov,household_budget=ric,external_balance=external_balance,
   policy_annual=d['R']**4-1,foreign_quote_annual=d['Rf']**4-1,domestic_yield_annual=(self.payD/d['qD']+self.survD)**4-1,
   external_yield_annual=(self.payF/d['qF']+self.survF)**4-1,inflation_annual=d['Pi']**4-1,Z=d['Z'],
   financingD=v['fundsD'],financingF=v['fundsF'],couponD=v['couponD'],couponF=v['couponF'],amortD=v['amortD'],amortF=v['amortF'],
   asset_netflow=v['asset_netflow'],public_consumption_expenditure=v['pdF']*d['cg'],public_investment_expenditure=v['pdF']*d['ig'])
