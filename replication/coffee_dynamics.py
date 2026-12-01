"""COFFEE no-default dynamics around a saved completed BGP.
F(lag,current,lead,innovation)=0. Future terms are linearized under conditional
expectations; nonlinear path evaluations are deterministic-path diagnostics.
The historical closure keeps taxes fixed. Fiscal variants may supply a current VAT.
"""
from pathlib import Path
import sys,json
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'.runtime_deps'))
import numpy as np

NAMES=['co','v','w','yd','md','rk','mc','pd','pf','I','k','q','ig','kg','b','bgf','bf','Z','Pi','R','Rf','pg','pid','pif','piw','oil1','oil2','oil3','oil4','y','y1','y2','y3','y4','F1','F2','F3','u']

class Model:
 def __init__(self,solution=None,rho=.8,Phi=None,growth_bridge='year_on_year',premium_GDP_scale=1.):
  self.solution=solution or json.loads((ROOT/'outputs/steady_state_g26_r31/solution.json').read_text(encoding='utf-8'))
  self.p=self.solution['parameters'].copy();self.s=self.solution['state'].copy();self.a=self.solution['assumptions'].copy()
  if Phi is not None:self.p['Phi']=Phi
  self.rho=rho;self.growth_bridge=growth_bridge;self.premium_GDP_scale=premium_GDP_scale
  if growth_bridge not in ['year_on_year','annualized_quarterly']:raise ValueError(growth_bridge)
  self.names=NAMES;self.n=len(NAMES);s=self.s
  self.ss={k:s[k] for k in NAMES if k in s}
  self.ss.update(Z=s['real_exchange_rate'],pg=1+s['premium'],pid=s['Pi'],pif=s['Pi'],piw=s['Pi']*s['G'],y=s['GDP'],u=0.)
  for j in range(1,5):self.ss['oil'+str(j)]=s['oil']/(s['Pi']*s['G'])**j;self.ss['y'+str(j)]=s['GDP']
  for j in range(1,4):self.ss['F'+str(j)]=s['Pi']
  self.base=np.array([self.ss[k] for k in NAMES]);self.scales=np.array([self.ss[k] if self.ss[k]>0 else 1. for k in NAMES])
  self.index={k:i for i,k in enumerate(NAMES)}
  self.steady_derived=self.derive(self.ss,self.ss)
 def unpack(self,x):return dict(zip(self.names,self.base+self.scales*np.asarray(x)))
 def pack(self,values):return np.array([(values[k]-self.ss[k])/self.scales[j] for j,k in enumerate(self.names)])
 def derive(self,d,lag,*,oil_factor=1.):
  p=self.p;s=self.s;f=p['f'];G=s['G'];sig=p['sigma'];tc=s['tau_c'];tk=s['tau_k'];tv=d.get('tau_vat',s['tau_vat']);ta=s['tau_a']
  no=((1-s['tau_N_o'])*d['v']/((1+tc)*s['zN']))**(1/p['eta_o'])
  nl=((1-s['tau_N_l'])*d['v']/((1+tc)*s['zN']))**(1/p['eta_l'])
  n=(1-f)*no+f*nl;cl=((1-s['tau_N_l'])*d['v']*nl+s['tl']/f+s['rem']/f)/(1+tc)
  c=(1-f)*d['co']+f*cl
  H=d['co']-s['zN']*no**(1+p['eta_o'])/(1+p['eta_o']);Hl=cl-s['zN']*nl**(1+p['eta_l'])/(1+p['eta_l'])
  lam=H**(-sig)/(1+tc)
  pdF=(1+tv)*d['pd'];pfF=(1+tv)*d['pf']
  pI=(p['omega_I']*pdF**(1-p['theta_I'])+(1-p['omega_I'])*pfF**(1-p['theta_I']))**(1/(1-p['theta_I']))
  cd=p['omega_c']*pdF**(-p['theta_c'])*c;cf=(1-p['omega_c'])*pfF**(-p['theta_c'])*c
  Id=p['omega_I']*(pdF/pI)**(-p['theta_I'])*d['I'];If=(1-p['omega_I'])*(pfF/pI)**(-p['theta_I'])*d['I']
  aw=d['piw']/(lag['piw']**p['iota_w']*(s['Pi']*G)**(1-p['iota_w']))
  ad=d['pid']/(lag['pid']**p['iota_d']*s['Pi']**(1-p['iota_d']))
  af=d['pif']/(lag['pif']**p['iota_f']*s['Pi']**(1-p['iota_f']))
  yf=(cf+If)/(1-p['zeta_f']/2*(af-1)**2*d['pf']/pfF)
  nold=(1-f)*((1-s['tau_N_o'])*lag['v']/((1+tc)*s['zN']))**(1/p['eta_o'])+f*((1-s['tau_N_l'])*lag['v']/((1+tc)*s['zN']))**(1/p['eta_l'])
  hn=n/nold;hm=d['md']/lag['md'];hi=d['I']/lag['I']
  pm=d['Z']*s['Pstar_M_real'];mcf=d['Z']*s['Pstar_f_real']
  cn=p['zeta_N']/2*(hn-1)**2*d['w']*n;cm=p['zeta_Md']/2*(hm-1)**2*pm*d['md']
  acd=p['zeta_d']/2*(ad-1)**2*d['pd']*d['yd'];acf=p['zeta_f']/2*(af-1)**2*d['pf']*yf;cw=p['zeta_w']/2*(aw-1)**2*d['w']*n
  klag=lag['k']/G
  ddb=d['pd']*d['yd']-d['w']*n-d['rk']*klag-pm*d['md']-cn-cm-acd
  dda=(1-tk)*ddb;dw=(d['w']-d['v'])*n-cw
  dk=((1-tk)*d['rk']+tk*p['delta']*d['q'])*klag-pI*d['I']
  df=d['pf']*yf-(1+ta)*mcf*yf-acf;div=dda+dw+dk+df
  vat_base=d['pd']*d['yd']+d['pf']*yf
  vat_revenue=tv*vat_base
  tax=tc*c+(1-f)*s['tau_N_o']*d['v']*no+f*s['tau_N_l']*d['v']*nl+tk*(ddb+d['rk']*klag-p['delta']*d['q']*klag)+ta*mcf*yf+vat_revenue+s['tau_D']*div
  oil=d['Z']*s['oil']*oil_factor;recoil=p['omega_oil']*p['psi_oil']*d['oil4'];privateoil=(1-p['psi_oil'])*p['omega_oil']*d['oil4']
  rec=tax+recoil+s['to'];gp=pdF*(s['cg']+d['ig'])+s['tl']
  gb=(lag['R']-1)*lag['b']/(d['Pi']*G)+(lag['Rf']-1)*d['Z']*lag['bgf']/(s['Pistar']*G)
  dp=gp-rec;dt=dp+gb;x=(pdF/d['Z'])**(-p['theta_x'])*s['Ystar'];exports=pdF*x+oil;imports=mcf*yf+pm*d['md']
  yexp=c+pI*d['I']+pdF*(s['cg']+d['ig'])+exports-imports
  return dict(No=no,Nl=nl,N=n,cl=cl,c=c,H=H,Hl=Hl,lam=lam,pdF=pdF,pfF=pfF,pI=pI,cd=cd,cf=cf,Id=Id,If=If,yf=yf,aw=aw,ad=ad,af=af,hn=hn,hm=hm,hi=hi,pm=pm,mcf=mcf,cn=cn,cm=cm,acd=acd,acf=acf,cw=cw,ddb=ddb,dda=dda,dw=dw,dk=dk,df=df,D=div,tax=tax,vat_base=vat_base,vat_revenue=vat_revenue,oil=oil,recoil=recoil,privateoil=privateoil,rec=rec,gp=gp,gb=gb,dp=dp,dt=dt,x=x,exports=exports,imports=imports,tb=exports-imports,yexp=yexp,remutil=oil-p['omega_oil']*d['oil4'])
 def fiscal_conditions(self,add,lag,d,v,program):
  add('fiscal_total_deficit_rule',v['dt']/d['y']-self.s['fiscal_target'],.03,'48_specialization')
 def residual(self,xlag,x,xlead,innovation=0.,details=False,*,program=None):
  lag=self.unpack(xlag);d=self.unpack(x);lead=self.unpack(xlead);p=self.p;s=self.s;G=s['G'];f=p['f']
  v=self.derive(d,lag,oil_factor=getattr(program,'dotacion_petrolera_relativa',1.));vn=self.derive(lead,d)
  M=s['beta']*vn['lam']/(v['lam']*lead['Pi']*G**p['sigma'])
  eq=[];labels=[];sources=[]
  def add(label,value,scale=1.,source='own_auxiliary'):
   labels.append(label);eq.append(value/scale);sources.append(source)
  add('Euler_domestic',v['lam']-s['beta']*d['R']*vn['lam']/(lead['Pi']*G**p['sigma']),s['lambdao'],'3')
  add('Euler_foreign',v['lam']*d['Z']-s['beta']*d['Rf']*vn['lam']*lead['Z']/(s['Pistar']*G**p['sigma']),s['lambdao'],'4')
  ric_l=(1+s['tau_c'])*(1-f)*d['co']+d['b']+d['Z']*d['bf']+s['to']
  ric_r=(1-s['tau_N_o'])*d['v']*(1-f)*v['No']+lag['R']*lag['b']/(d['Pi']*G)+lag['Rf']*d['Z']*lag['bf']/(s['Pistar']*G)+(1-s['tau_D'])*v['D']+v['privateoil']
  add('Ricardian_budget',ric_l-ric_r,1.,'HH_budget')
  cpi=(p['omega_c']*v['pdF']**(1-p['theta_c'])+(1-p['omega_c'])*v['pfF']**(1-p['theta_c']))**(1/(1-p['theta_c']))
  add('CPI',1-cpi,1.,'12')
  add('inflation_domestic',d['pid']-d['Pi']*d['pd']/lag['pd'])
  add('inflation_imported',d['pif']-d['Pi']*d['pf']/lag['pf'])
  add('inflation_wage',d['piw']-d['Pi']*G*d['w']/lag['w'])
  add('Phillips_wage',p['zeta_w']*v['aw']*(v['aw']-1)-(1-p['theta_w']+p['theta_w']*d['v']/d['w']+M*p['zeta_w']*vn['aw']*(vn['aw']-1)*lead['Pi']*G*lead['w']*vn['N']/(d['w']*v['N'])),1.,'13')
  add('Phillips_domestic',p['zeta_d']*v['ad']*(v['ad']-1)-(1-p['theta_d']+p['theta_d']*d['mc']/d['pd']+M*p['zeta_d']*vn['ad']*(vn['ad']-1)*lead['Pi']*G*lead['pd']*lead['yd']/(d['pd']*d['yd'])),1.,'23')
  add('Phillips_imported',p['zeta_f']*v['af']*(v['af']-1)-(1-p['theta_f']+p['theta_f']*(1+s['tau_a'])*v['mcf']/d['pf']+M*p['zeta_f']*vn['af']*(vn['af']-1)*lead['Pi']*G*lead['pf']*vn['yf']/(d['pf']*v['yf'])),1.,'34')
  production=s['z']*v['N']**(1-p['alpha_k']-p['alpha_Md'])*(lag['k']/G)**p['alpha_k']*d['md']**p['alpha_Md']*(lag['kg']/G)**p['psi']
  add('production',d['yd']-production,s['yd'],'16')
  add('capital_rent',d['rk']-p['alpha_k']*d['mc']*d['yd']/(lag['k']/G),s['rk'],'17')
  wt=d['w']*(1+p['zeta_N']/2*(v['hn']-1)**2+p['zeta_N']*v['hn']*(v['hn']-1))-M*p['zeta_N']*lead['Pi']*G*lead['w']*vn['hn']**2*(vn['hn']-1)
  add('labor_input_FOC',wt-(1-p['alpha_k']-p['alpha_Md'])*d['mc']*d['yd']/v['N'],s['w'],'18,20')
  pmt=v['pm']*(1+p['zeta_Md']/2*(v['hm']-1)**2+p['zeta_Md']*v['hm']*(v['hm']-1))-M*p['zeta_Md']*lead['Pi']*vn['pm']*G*vn['hm']**2*(vn['hm']-1)
  add('materials_FOC',pmt-p['alpha_Md']*d['mc']*d['yd']/d['md'],1.,'19,21')
  add('private_capital',d['k']-(1-p['delta'])*lag['k']/G-d['I']*(1-p['zeta_I']/2*(v['hi']-1)**2),s['k'],'26')
  add('capital_Euler',d['q']-M*lead['Pi']*((1-s['tau_k'])*lead['rk']+(s['tau_k']*p['delta']+1-p['delta'])*lead['q']),s['q'],'27')
  add('investment_FOC',v['pI']-d['q']*(1-p['zeta_I']/2*(v['hi']-1)**2-p['zeta_I']*v['hi']*(v['hi']-1))-M*lead['Pi']*lead['q']*p['zeta_I']*G*vn['hi']**2*(vn['hi']-1),s['pI'],'28')
  add('public_capital',d['kg']-(1-p['delta_g'])*lag['kg']/G-p['phi']*d['ig'],s['kg'],'38')
  add('domestic_goods',d['yd']-v['cd']-v['Id']-s['cg']-d['ig']-v['x']-(v['cn']+v['cm']+v['acd']+v['cw'])/v['pdF'],s['yd'],'58')
  self.fiscal_conditions(add,lag,d,v,program)
  add('domestic_debt_flow',d['b']-p['phi_B']*v['dt']-lag['b']/(d['Pi']*G),s['b'],'50_minimal_repair')
  add('foreign_public_debt_flow',d['Z']*d['bgf']-(1-p['phi_B'])*v['dt']-d['Z']*lag['bgf']/(s['Pistar']*G),s['bgf'],'51')
  add('foreign_financing_cost',d['Rf']-s['Rstar']*d['pg'],1.,'52')
  debtgap=d['Z']*(d['bgf']-d['bf'])/d['y']-(s['bgf']-s['bf'])+d['b']/d['y']-s['b']
  add('sovereign_premium',np.log(d['pg']/(1+s['premium']))-p['Phi']*debtgap/self.premium_GDP_scale-d['u'],.01,'53')
  futurepi=lead['Pi']*lead['F1']*lead['F2']*lead['F3']
  outputgrowth=np.log(d['y']/d['y4']) if self.growth_bridge=='year_on_year' else 4*np.log(d['y']/d['y1'])
  rule=4*p['phi_i']*np.log(lag['R'])+(1-p['phi_i'])*(4*np.log(s['R'])+p['phi_pi']*np.log(futurepi/s['Pi']**4)+p['phi_y']*outputgrowth)
  add('Taylor_annual',4*np.log(d['R'])-rule,.03,'36')
  oil_previo=lag['Z']*s['oil']*getattr(program,'dotacion_petrolera_relativa_previa',1.)
  add('oil_nominal_lag1',d['oil1']-oil_previo/(d['Pi']*G),self.ss['oil1'],'42_aux')
  for j in range(2,5):add('oil_nominal_lag'+str(j),d['oil'+str(j)]-lag['oil'+str(j-1)]/(d['Pi']*G),self.ss['oil'+str(j)],'42_aux')
  add('GDP_expenditure',d['y']-v['yexp'],1.,'own_GDP_closure')
  add('GDP_lag1',d['y1']-lag['y'])
  for j in range(2,5):add('GDP_lag'+str(j),d['y'+str(j)]-lag['y'+str(j-1)])
  add('expected_inflation1',d['F1']-lead['Pi'])
  add('expected_inflation2',d['F2']-lead['F1'])
  add('expected_inflation3',d['F3']-lead['F2'])
  add('risk_shock_AR1',d['u']-self.rho*lag['u']-innovation,.01,'own_AR1')
  if len(eq)!=self.n:raise ValueError((len(eq),self.n))
  result=np.asarray(eq)
  return (result,labels,sources,v) if details else result
 def linearize(self,method='complex',step=1e-20):
  n=self.n;zero=np.zeros(n)
  mats=[]
  for where in range(3):
   J=np.empty((n,n))
   for j in range(n):
    args=[zero.copy() for _ in range(3)]
    if method=='complex':
     args[where]=args[where].astype(complex);args[where][j]=step*1j
     J[:,j]=self.residual(*args).imag/step
    else:
     args[where][j]=step;plus=self.residual(*args);args[where][j]=-step
     J[:,j]=(plus-self.residual(*args))/(2*step)
   mats.append(J)
  D=((self.residual(zero,zero,zero,1j*step)).imag/step)[:,None] if method=='complex' else ((self.residual(zero,zero,zero,step)-self.residual(zero,zero,zero,-step))/(2*step))[:,None]
  C,B,A=mats
  return A,B,C,D
 def accounting(self,lagvec,vec,*,oil_factor=1.):
  lag=self.unpack(lagvec);d=self.unpack(vec);v=self.derive(d,lag,oil_factor=oil_factor);s=self.s;G=s['G'];p=self.p
  gov=v['gp']+lag['R']*lag['b']/(d['Pi']*G)+lag['Rf']*d['Z']*lag['bgf']/(s['Pistar']*G)-v['rec']-d['b']-d['Z']*d['bgf']
  cc=v['tb']+s['rem']-v['remutil']+(lag['Rf']-1)*d['Z']*(lag['bf']-lag['bgf'])/(s['Pistar']*G)
  bop=d['Z']*(d['bf']-lag['bf']/(s['Pistar']*G))-d['Z']*(d['bgf']-lag['bgf']/(s['Pistar']*G))-cc
  return dict(government_budget=gov,balance_of_payments=bop,cl=v['cl'],No=v['No'],Nl=v['Nl'],H=v['H'],Hl=v['Hl'],N=v['N'],private_investment_expenditure=v['pI']*d['I'],public_investment_expenditure=v['pdF']*d['ig'],total_deficit_ratio=v['dt']/d['y'],primary_balance_ratio=-v['dp']/d['y'],public_debt_annual_GDP=(d['b']+d['Z']*d['bgf'])/(4*d['y']),C=v['c'],Y=d['y'],I=d['I'],Ig=d['ig'],inflation_annual=d['Pi']**4-1,policy_annual=d['R']**4-1,premium_annual=d['pg']**4-1,real_exchange_rate=d['Z'],exports=v['exports'],imports=v['imports'],current_account=cc)
