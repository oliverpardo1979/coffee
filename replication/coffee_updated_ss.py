"""COFFEE updated g2.6/r3.1 steady state. Conditional completion with general CES final prices.
Derived from coffee_ss.py without modifying the legacy implementation or solutions.
Uses NumPy only. Equilibrium verification is in a separate module.
"""
from pathlib import Path
import csv,json,math
import numpy as np
ROOT=Path(__file__).resolve().parents[1]

def parameters():
    with (ROOT/'replication/parameters.csv').open(encoding='utf-8-sig') as f:
        return {r['symbol']:float(r['value']) for r in csv.DictReader(f) if 'Table3;' in r['source']}

def bisect(fun,a,b,tol=1e-14):
    fa=fun(a); fb=fun(b)
    if fa*fb>0: raise ValueError('Root not bracketed')
    for _ in range(150):
        m=(a+b)/2;fm=fun(m)
        if abs(fm)<tol or b-a<tol:return m
        if fa*fm<=0:b=m
        else:a=m;fa=fm
    raise RuntimeError('Bisection did not converge')

def config(real_rate=.031,growth=.026,reference_prices=True):
    """Own updated scenario. Freeze previously inferred price/oil/remittance closure."""
    old=json.loads((ROOT/'outputs/rates_conventions/published_static_solution.json').read_text(encoding='utf-8'))['state']
    a=dict(real_rate_annual=real_rate,growth_annual=growth,inflation_annual=.03,
        foreign_inflation_annual=.03,premium_annual=.015,oil_value_share=old['oil'] if reference_prices else .04,
        hours=1/3,public_consumption=.14,public_investment=.028,published_exports_reference=.187,
        remittances=old['rem'] if reference_prices else .025,debt_over_annual_GDP=.575,transfers=0,
        private_foreign_assets=0,investment_subsidy=0,
        domestic_final_price=old['pdF'] if reference_prices else 1.,
        imported_final_price=old['pfF'] if reference_prices else 1.,
        real_exchange_rate=1,imported_input_price=1,
        GDP_convention='Goods-expenditure GDP before separate consumption excise; VAT included',
        fiscal_rule='Constant total deficit/GDP implied by fixed debt; all rho48 coefficients zero',
        oil_ownership='Single aggregate endowment; per Ricardian payout divides by 1-f',
        closure_name='frozen_inferred_prices_oil_remittances' if reference_prices else 'legacy_price_parity_oil4_rem2.5',
        reference_input_file='outputs/rates_conventions/published_static_solution.json')
    return a

def decode(z):
    z=np.clip(z,-40,40)
    return np.array([math.exp(z[0]),math.exp(z[1]),1/(1+math.exp(-z[2])),math.exp(z[3]),math.exp(z[4]),math.exp(z[5])])

def encode(x):
    c,y,tk,tv,ta,xport=x
    return np.array([math.log(c),math.log(y),math.log(tk/(1-tk)),math.log(tv),math.log(ta),math.log(xport)])

def core(z,p,a):
    c,yd,tk,tv,ta,x=decode(z)
    G=(1+a['growth_annual'])**.25;RR=(1+a['real_rate_annual'])**.25
    pdF=a['domestic_final_price'];pfF=a['imported_final_price'];pm=a['imported_input_price']
    pi=(p['omega_I']*pdF**(1-p['theta_I'])+(1-p['omega_I'])*pfF**(1-p['theta_I']))**(1/(1-p['theta_I']))
    pd=pdF/(1+tv);pf=pfF/(1+tv);mc=(p['theta_d']-1)/p['theta_d']*pd
    rk=pi*(p['delta']+(RR-1)/(1-tk));klag=p['alpha_k']*mc*yd/rk
    inv=(G-1+p['delta'])*klag
    cd=p['omega_c']*pdF**(-p['theta_c'])*c;cf=(1-p['omega_c'])*pfF**(-p['theta_c'])*c
    Id=p['omega_I']*(pdF/pi)**(-p['theta_I'])*inv;If=(1-p['omega_I'])*(pfF/pi)**(-p['theta_I'])*inv
    cg=a['public_consumption']/pdF;ig=a['public_investment']/pdF;yf=cf+If
    md=p['alpha_Md']*mc*yd/pm;mcf=(p['theta_f']-1)/p['theta_f']*pf/(1+ta)
    Pi=(1+a['inflation_annual'])**.25;e=(1-p['phi_B'])*4*a['debt_over_annual_GDP']
    tb_target=(a['private_foreign_assets']-e)*(1-RR/G)-a['remittances']+a['oil_value_share']*(1-p['omega_oil']/(Pi*G)**4)
    db=pd*yd-mc*yd;base=db+(rk-p['delta']*pi)*klag;imports=mcf*yf+pm*md
    eq=np.array([yd-cd-Id-cg-ig-x,
        c+pi*inv+a['public_consumption']+a['public_investment']+pdF*x+a['oil_value_share']-imports-1,
        (tk*base-.048)/.048,(tv*(pd*yd+pf*yf)-.057)/.057,(ta*mcf*yf-.006)/.006,
        pdF*x+a['oil_value_share']-imports-tb_target])
    return eq,dict(c=c,yd=yd,tau_k=tk,tau_vat=tv,tau_a=ta,G=G,Rreal=RR,pd=pd,pf=pf,mc=mc,rk=rk,
        klag=klag,I=inv,yf=yf,md=md,mcf=mcf,x=x,imports=imports,pdF=pdF,pfF=pfF,pI=pi,q=pi,cd=cd,cf=cf,Id=Id,If=If,cg=cg,ig=ig)

def newton(p,a,start,max_iter=100):
    z=encode(start); history=[]
    for iteration in range(max_iter):
        f,_=core(z,p,a);err=float(np.max(np.abs(f)));history.append(err)
        if err<2e-12:return z,history
        J=np.column_stack([(core(z+np.eye(6)[j]*1e-5,p,a)[0]-core(z-np.eye(6)[j]*1e-5,p,a)[0])/2e-5 for j in range(6)])
        step=np.linalg.lstsq(J,-f,rcond=None)[0]
        if np.linalg.norm(step)>5:step*=5/np.linalg.norm(step)
        accepted=False
        for factor in [2**(-j) for j in range(20)]:
            trial=z+factor*step
            try:norm=float(np.linalg.norm(core(trial,p,a)[0]))
            except (OverflowError,ZeroDivisionError,ValueError):continue
            if np.isfinite(norm) and norm<np.linalg.norm(f):z=trial;accepted=True;break
        if not accepted:raise RuntimeError(f'No descent at {iteration}, residual {err}')
    raise RuntimeError(f'Newton limit {history[-1]}')

def solve(a=None,start=None):
    a=a or config();p=parameters()
    cpi=(p['omega_c']*a['domestic_final_price']**(1-p['theta_c'])+(1-p['omega_c'])*a['imported_final_price']**(1-p['theta_c']))**(1/(1-p['theta_c']))
    if abs(cpi-1)>1e-10:raise ValueError('Relative final prices do not satisfy normalized CPI')
    if a['real_rate_annual']<=-1:raise ValueError('Nonpositive gross return')
    z,hist=newton(p,a,start or [.7,1,.2,.06,.06,.12]);_,v=core(z,p,a)
    G=v['G'];Pi=(1+a['inflation_annual'])**.25;Pistar=(1+a['foreign_inflation_annual'])**.25
    if abs(Pistar-Pi)>1e-14:raise ValueError('This closure requires equal domestic and foreign inflation')
    RR=v['Rreal'];R=RR*Pi;GN=Pi*G
    beta=G**p['sigma']/RR;rho=beta*G**(1-p['sigma'])
    if (not 0<beta<1 or not rho<1) and not a.get('allow_nonadmissible_diagnostic',False):raise ValueError(f'Inadmissible discounting: beta={beta}, utility ratio={rho}')
    v.update(Pi=Pi,Pistar=Pistar,R=R,Rf=R,beta=beta,utility_discount_ratio=rho,
        real_exchange_rate=1,oil=a['oil_value_share'],pOil=1,yoil=a['oil_value_share'],pM=1,
        zI=1,zc=1,zSW=1,N=a['hours'],tl=a['transfers'],bf=a['private_foreign_assets'])
    v['k']=G*v['klag'];v['kg']=G*p['phi']*v['ig']/(G-1+p['delta_g'])
    v['w']=(1-p['alpha_k']-p['alpha_Md'])*v['mc']*v['yd']/v['N']
    v['v']=(p['theta_w']-1)/p['theta_w']*v['w'];v['wt']=v['w'];v['pMt']=1
    v['tau_c']=.001/v['c'];v['tau_N_l']=0;v['tau_I']=0
    f=p['f'];eta=p['eta_o']
    if p['eta_l']!=eta:raise ValueError('Common-eta calibration must be generalized')
    def lf(t):
        aa=(1-t)**(1/eta)
        return v['v']*v['N']*t*(1-f)*aa/((1-f)*aa+f)
    def dsign(t):
        aa=(1-t)**(1/eta)
        return ((1-f)*aa+f)-t*f/(eta*(1-t))
    peak=bisect(dsign,0,1-1e-8)
    if .0107>=lf(peak):raise ValueError('PIT target above labor-tax Laffer maximum')
    tn=bisect(lambda t:lf(t)-.0107,0,peak)
    v['tau_N_o']=tn;v['Nl']=v['N']/((1-f)*(1-tn)**(1/eta)+f);v['No']=(1-tn)**(1/eta)*v['Nl']
    v['zN']=v['v']/((1+v['tau_c'])*v['Nl']**eta)
    v['z']=v['yd']/(v['N']**(1-p['alpha_k']-p['alpha_Md'])*v['klag']**p['alpha_k']*v['md']**p['alpha_Md']*(v['kg']/G)**p['psi'])
    v['ddb']=v['pd']*v['yd']-v['w']*v['N']-v['rk']*v['klag']-v['md']
    v['dda']=(1-v['tau_k'])*v['ddb'];v['dw']=(v['w']-v['v'])*v['N']
    v['dk']=((1-v['tau_k'])*v['rk']+v['tau_k']*p['delta']*v['q'])*v['klag']-v['pI']*v['I']
    v['df']=(v['pf']-(1+v['tau_a'])*v['mcf'])*v['yf'];v['D']=v['dda']+v['dw']+v['dk']+v['df']
    if v['D']<=0:raise ValueError('Nonpositive dividend tax base')
    v['tau_D']=.0003/v['D']
    v['GDP']=1;v['GDP_with_excise']=1+v['tau_c']*v['c']
    v['bt']=4*a['debt_over_annual_GDP'];v['b']=p['phi_B']*v['bt'];v['bgf']=(1-p['phi_B'])*v['bt']
    v['tb']=v['pdF']*v['x']+v['oil']-v['imports'];v['exports']=v['pdF']*v['x']+v['oil']
    v['remutil']=v['oil']-p['omega_oil']*v['oil']/GN**4
    v['rem']=(v['bf']-v['bgf'])*(1-R/GN)-v['tb']+v['remutil']
    v['rec_oil']=p['omega_oil']*p['psi_oil']*v['oil']/GN**4
    v['private_oil']=(1-p['psi_oil'])*p['omega_oil']*v['oil']/GN**4
    v['gb']=((R-1)*v['b']+(R-1)*v['bgf'])/GN
    v['dp']=v['bt']*(1-R/GN);v['dt']=v['dp']+v['gb'];v['gp']=v['pdF']*(v['cg']+v['ig']);v['gsp']=v['gp']+v['tl'];v['gt']=v['gsp']+v['gb']
    v['rec_tax']=v['tau_c']*v['c']+(1-f)*tn*v['v']*v['No']+v['tau_k']*(v['ddb']+v['rk']*v['klag']-p['delta']*v['q']*v['klag'])+v['tau_a']*v['mcf']*v['yf']+v['tau_vat']*(v['pd']*v['yd']+v['pf']*v['yf'])+v['tau_D']*v['D']
    v['to']=v['gsp']-v['rec_tax']-v['rec_oil']-v['dp'];v['rec_total']=v['rec_tax']+v['rec_oil']+v['to']
    v['cl']=(v['v']*v['Nl']+(v['tl']+v['rem'])/f)/(1+v['tau_c'])
    v['co']=(v['c']-f*v['cl'])/(1-f)
    for hh,eta_h in [('o',p['eta_o']),('l',p['eta_l'])]:
        hhH=v['c'+hh]-v['zN']*v['N'+hh]**(1+eta_h)/(1+eta_h)
        if hhH<=0:raise ValueError('GHH domain violation')
        v['H'+hh]=hhH;v['lambda'+hh]=hhH**(-p['sigma'])/(1+v['tau_c'])
    v['premium']=(1+a['premium_annual'])**.25-1;v['zprem']=v['premium']
    v['Rstar']=R/(1+v['premium']);v['Ystar']=v['x']*(v['pdF']/v['real_exchange_rate'])**p['theta_x'];v['Pstar_f_real']=v['mcf'];v['Pstar_M_real']=1
    v['cc']=(v['bf']-v['bgf'])*(1-1/GN)
    v['fiscal_target']=v['dt'];v['policy_annual']=R**4-1;v['wage_inflation_gross']=Pi*G
    v['labor_laffer_peak_tau']=peak;v['labor_laffer_max_revenue']=lf(peak)
    for name in ['c','yd','I','k','kg','md','x','co','cl','Ho','Hl','rem','to']:
        if v[name]<=0:
            raise ValueError(f'Domain: {name}={v[name]}')
    return dict(parameters=p,assumptions=a,state=v,solver=dict(iterations=len(hist)-1,residual_history=hist,max_core_residual=hist[-1],unknowns=['c','yd','tau_k','tau_vat','tau_a','x']))

def dumpcsv(path,rows):
    if not rows:return
    with path.open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)

