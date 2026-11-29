"""Independent financial balances using raw states, without LongDebt.flows()."""
import numpy as np

def audit(m,lag,x):
 l=m.unpack(lag);d=m.unpack(x);s=m.s;p=m.p;v=m.core.derive(d,l);G=s['G']
 oldD=l['b']/(d['Pi']*G);oldF=d['Z']*l['bgf']/(s['Pistar']*G);oldA=m.ag/(d['Pi']*G)
 newD=d['qD']*(d['b']-m.survD*oldD)
 newF=d['Z']*d['qF']*(d['bgf']-m.survF*l['bgf']/(s['Pistar']*G))
 gp=v['pdF']*(d['cg']+d['ig'])+s['tl']
 gov=gp+m.payD*oldD+m.payF*oldF-v['rec']-newD-newF-l['R']*oldA+m.ag
 hh=(1+s['tau_c'])*(1-p['f'])*d['co']+d['qD']*d['b']-m.ag+d['Z']*d['bf']+s['to']-((1-s['tau_N_o'])*d['v']*(1-p['f'])*v['No']+(m.payD+m.survD*d['qD'])*oldD-l['R']*oldA+l['Rf']*d['Z']*l['bf']/(s['Pistar']*G)+(1-s['tau_D'])*v['D']+v['privateoil'])
 cc=v['tb']+s['rem']-v['remutil']+(l['Rf']-1)*d['Z']*l['bf']/(s['Pistar']*G)-(m.payF-m.deltaF)*oldF
 bop=d['Z']*(d['bf']-l['bf']/(s['Pistar']*G))-(newF-m.deltaF*oldF)-cc
 return dict(government=gov,household=hh,external_balance=bop,
  financing_ledger=newD+newF+l['R']*oldA-m.ag-(gp-v['rec']+m.payD*oldD+m.payF*oldF))
