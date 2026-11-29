"""Explicit globally concave completion of COFFEE's investment technology.

In trend-adjusted units L=I[t-1], h=I/L. Original: L*h*(1-zeta/2*(h-1)^2).
Completion: I-zeta/2*(I-L)^2/L. Values and first two derivatives in h coincide
at h=1. Hence stationary conditions and first-order dynamics are unchanged.
The exact nonlinear function is our extension, not an erratum attributed to
the authors. The original implementation and its outputs remain untouched.
"""
from coffee_default import DefaultModel
import numpy as np


class GlobalInvestmentModel(DefaultModel):
    def __init__(self,completion=1.,**kwargs):
        if not 0<=completion<=1:raise ValueError('completion outside [0,1]')
        self.completion=completion
        super().__init__(**kwargs)

    def technology(self,I,L):
        """Formation and its derivatives in current and lagged investment."""
        z=self.p['zeta_I'];h=I/L;a=self.completion
        g0=h*(1-z/2*(h-1)**2);g1=h-z/2*(h-1)**2
        g0prime=1-z/2*(h-1)**2-z*h*(h-1)
        g1prime=1-z*(h-1)
        g=(1-a)*g0+a*g1;gp=(1-a)*g0prime+a*g1prime
        return L*g,gp,g-h*gp

    def capital_curvature(self,h):
        return self.p['zeta_I']*((1-self.completion)*(2-3*h)-self.completion)

    def residual(self,lag,x,lead,*args,**kwargs):
        r=super().residual(lag,x,lead,*args,**kwargs)
        if self.completion==0:return r
        l,d,n=self.unpack(lag),self.unpack(x),self.unpack(lead)
        v=self.core.derive(d,l);vn=self.core.derive(n,d)
        formation,current_derivative,_=self.technology(d['I'],l['I'])
        _,_,next_lag_derivative=self.technology(n['I'],d['I'])
        # D discounts trend-adjusted real dividends, unlike the nominal SDF
        # used for sovereign payoffs. The G factor follows original eq. (28).
        D=self.gov_discount*vn['lam']/v['lam']
        r[self.row['private_capital']]=(d['k']-(1-self.p['delta'])*l['k']/self.s['G']-formation)/self.s['k']
        r[self.row['investment_FOC']]=(v['pI']-d['q']*current_derivative-D*n['q']*next_lag_derivative)/self.s['pI']
        return r
