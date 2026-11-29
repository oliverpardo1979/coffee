"""Long-debt contracts with anticipated restructuring and market exclusion.

The old modules are preserved. This module separates private foreign funding
from sovereign losses. The fiscal program governs repayment; during exclusion
the government budget determines consumption, with no new sovereign issues.
"""
from coffee_long_debt import LongDebt
import numpy as np


class DefaultModel(LongDebt):
    def __init__(self, private_phi=.01, public_weight=1., separation=1., closed_market='all', **kwargs):
        super().__init__(**kwargs)
        self.private_phi = private_phi
        self.separation = separation
        if closed_market not in ['all','external','domestic']:raise ValueError(closed_market)
        self.closed_market = closed_market
        self.funding_rate = self.s['Rf']
        self.gov_discount = self.s['beta'] * self.s['G']**(1-self.p['sigma'])
        ss = self.core.derive(self.ss, self.ss)
        mu = ((1-self.p['f'])*ss['H']**(-self.p['sigma'])
              + self.p['f']*ss['Hl']**(-self.p['sigma']))
        self.chi_g = public_weight * mu * ss['pdF'] * self.s['cg']**self.p['sigma']
        self.public_weight = public_weight
        self.utility_ss = self.utility(np.zeros(self.n), np.zeros(self.n))

    def default_flows(self, lag, x, hD=0., hF=0.):
        v = self.flows(lag, x)
        d, l = self.unpack(x), self.unpack(lag)
        originalD, originalF = v['oldD'], v['oldF']
        v['writeoffD'], v['writeoffF'] = hD*originalD, hF*originalF
        v['oldD'], v['oldF'] = (1-hD)*originalD, (1-hF)*originalF
        v['issueD'] = d['b']-self.survD*v['oldD']
        v['issueF'] = d['bgf']-self.survF*(1-hF)*l['bgf']/(self.s['Pistar']*self.s['G'])
        v['fundsD'], v['fundsF'] = d['qD']*v['issueD'], d['Z']*d['qF']*v['issueF']
        for k, pay, delta in [('D',self.payD,self.deltaD),('F',self.payF,self.deltaF)]:
            v['coupon'+k] = (pay-delta)*v['old'+k]
            v['service'+k], v['amort'+k] = pay*v['old'+k], delta*v['old'+k]
        v['dt'] = v['dp']+v['couponD']+v['couponF']-v['asset_interest']
        return v

    def residual(self, lag, x, lead, innovation=0., gap=0., feedback_weight=1.,
                 cap=None, hD=0., hF=0., closed=0., tfp_loss=0.,
                 next_hD=0., next_hF=0.):
        # Start from the exact original long-debt equations, then amend only
        # financial payoffs, production and the funding/exclusion closure.
        r = super().residual(lag,x,lead,innovation,gap,feedback_weight,cap=np.inf)
        d, l, n = self.unpack(x), self.unpack(lag), self.unpack(lead)
        old = self.flows(lag,x)
        v = self.default_flows(lag,x,hD,hF)
        vn = self.flows(x,lead)
        r[self.row['Ricardian_budget']] += hD*(self.payD+self.survD*d['qD'])*old['oldD']
        original_production = (d['yd']-r[self.row['production']]*self.s['yd'])
        r[self.row['production']] += original_production*(1-np.exp(-tfp_loss))/self.s['yd']
        # SGU-style private-asset closure. No sovereign balance sheet in this
        # wedge: sovereign expected losses enter bond prices below instead.
        private_exposure = -d['Z']*d['bf']/d['y']
        r[self.row['sovereign_premium']] = ((1-self.separation)*r[self.row['sovereign_premium']]
                +self.separation*(np.log(d['pg']/(1+self.s['premium']))
                                 -self.private_phi*private_exposure-d['u'])/.01)
        allocD = (v['fundsD']-v['amortD']-(self.ag-v['oldA'])-self.p['phi_B']*v['dt'])/self.s['b']
        allocF = (v['fundsF']-v['amortF']-(1-self.p['phi_B'])*v['dt'])/self.s['bgf']
        budget = v['gp']+v['serviceD']+v['serviceF']-v['rec']-v['fundsD']-v['fundsF']-v['asset_netflow']
        limit=self.cap if cap is None else cap
        fiscal_slack=self.target(lag,gap,feedback_weight)-v['dp']/d['y']
        normal_fiscal=-fiscal_slack/.03
        if not np.all(np.isinf(limit)):
            gross=np.where(v['fundsD'].real>0,v['fundsD'],0.)+np.where(v['fundsF'].real>0,v['fundsF'],0.)
            access_slack=limit-gross/d['y']
            normal_fiscal=-np.where(fiscal_slack.real<access_slack.real,fiscal_slack,access_slack)/.03
        r[-1]=normal_fiscal
        r[self.row['domestic_debt_flow']] = (1-closed)*allocD+closed*v['fundsD']/self.s['b']
        # Explicit budget even during numerical continuation. At full access
        # it is equivalent to the second portfolio-allocation equation; at
        # exclusion both issues are zero and spending clears this budget.
        r[self.row['foreign_public_debt_flow']] = budget/.03
        r[-1] = (1-closed)*r[-1]+closed*v['fundsF']/self.s['bgf']
        if self.closed_market == 'external':
            # Opposite row orientation avoids an artificial interpolation pole:
            # with the budget imposed, raising foreign funds lowers allocD.
            r[self.row['domestic_debt_flow']] = (1-closed)*allocD-closed*v['fundsF']/self.s['bgf']
            r[-1] = normal_fiscal
        elif self.closed_market == 'domestic':
            r[-1] = normal_fiscal
        if self.separation == 0 and np.all(np.asarray(closed)==0):
            r[self.row['foreign_public_debt_flow']] = allocF
        M = self.s['beta']*vn['lam']/(v['lam']*n['Pi']*self.s['G']**self.p['sigma'])
        r[-3] = d['qD']-M*(1-next_hD)*(self.payD+self.survD*n['qD'])
        funding=(1-self.separation)*d['Rf']+self.separation*self.funding_rate
        r[-2] = d['qF']-(1-next_hF)*(self.payF+self.survF*n['qF'])/funding
        return r

    def utility(self, lag, x):
        d, l = self.unpack(x), self.unpack(lag)
        v = self.core.derive(d,l)
        sig, f = self.p['sigma'], self.p['f']
        def u(c):
            return np.log(c) if sig == 1 else c**(1-sig)/(1-sig)
        return (1-f)*u(v['H'])+f*u(v['Hl'])+self.chi_g*u(d['cg'])

    def audit(self, lag, x, hD=0., hF=0.):
        """Raw-state financial reconstruction, without default_flows()."""
        l,d=self.unpack(lag),self.unpack(x);s,p=self.s,self.p
        v=self.core.derive(d,l);G=s['G']
        oldD=(1-hD)*l['b']/(d['Pi']*G)
        oldF=(1-hF)*d['Z']*l['bgf']/(s['Pistar']*G)
        oldA=self.ag/(d['Pi']*G)
        fundsD=d['qD']*(d['b']-self.survD*oldD)
        fundsF=d['Z']*d['qF']*(d['bgf']-self.survF*(1-hF)*l['bgf']/(s['Pistar']*G))
        gov=v['pdF']*(d['cg']+d['ig'])+s['tl']+self.payD*oldD+self.payF*oldF-v['rec']-fundsD-fundsF-l['R']*oldA+self.ag
        hh=(1+s['tau_c'])*(1-p['f'])*d['co']+d['qD']*d['b']-self.ag+d['Z']*d['bf']+s['to']-((1-s['tau_N_o'])*d['v']*(1-p['f'])*v['No']+(self.payD+self.survD*d['qD'])*oldD-l['R']*oldA+l['Rf']*d['Z']*l['bf']/(s['Pistar']*G)+(1-s['tau_D'])*v['D']+v['privateoil'])
        cc=v['tb']+s['rem']-v['remutil']+(l['Rf']-1)*d['Z']*l['bf']/(s['Pistar']*G)-(self.payF-self.deltaF)*oldF
        bop=d['Z']*(d['bf']-l['bf']/(s['Pistar']*G))-(fundsF-self.deltaF*oldF)-cc
        return dict(government=gov,household=hh,external_balance=bop,
                    external_principal_writeoff=hF*d['Z']*l['bgf']/(s['Pistar']*G),
                    domestic_principal_writeoff=hD*l['b']/(d['Pi']*G))
