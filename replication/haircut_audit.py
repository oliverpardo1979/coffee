"""Independent financial identities using raw states and base real aggregates.
Shares real aggregation with COFFEE; does not call contract() for these balances.
"""
import numpy as np

def audit(model,lagvec,x,hD,hF):
 l=model.unpack(lagvec);d=model.unpack(x);v=model.derive(d,l);s=model.s;p=model.p;G=s['G'];f=p['f']
 oldD=l['b']/(d['Pi']*G);oldF=d['Z']*l['bgf']/(s['Pistar']*G)
 payD=(1-hD)*l['R']*oldD;payF=(1-hF)*l['Rf']*oldF
 primary=v['gp']-v['rec'];interest=(1-hD)*(l['R']-1)*oldD+(1-hF)*(l['Rf']-1)*oldF
 deficit=primary+interest
 # Households' uses of funds minus independently reconstructed after-default receipts.
 ric=(1+s['tau_c'])*(1-f)*d['co']+d['b']+d['Z']*d['bf']+s['to']-((1-s['tau_N_o'])*d['v']*(1-f)*v['No']+payD+l['Rf']*d['Z']*l['bf']/(s['Pistar']*G)+(1-s['tau_D'])*v['D']+v['privateoil'])
 fullcc=v['tb']+s['rem']-v['remutil']+(l['Rf']-1)*d['Z']*(l['bf']-l['bgf'])/(s['Pistar']*G)
 externalstock=d['Z']*(d['bf']-l['bf']/(s['Pistar']*G))-d['Z']*(d['bgf']-l['bgf']/(s['Pistar']*G))
 return dict(government=v['gp']+payD+payF-v['rec']-d['b']-d['Z']*d['bgf'],
  Ricardian_budget=ric,external_stockflow=externalstock-fullcc-hF*l['Rf']*oldF,
  domestic_financing=d['b']-(1-hD)*oldD-p['phi_B']*deficit,
  external_financing=d['Z']*d['bgf']-(1-hF)*oldF-(1-p['phi_B'])*deficit,
  cash_fiscal_rule=deficit/d['y']-s['fiscal_target'])
