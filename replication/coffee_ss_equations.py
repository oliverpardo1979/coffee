"""Evaluate original COFFEE nominal equations on the completed balanced-growth path.
No root solving or calibration is performed here. Eq50 uses documented public-debt repair.
"""
from pathlib import Path
import json,math,csv
ROOT=Path(__file__).resolve().parents[1]

def evaluate(solution,t=0,tolerance=1e-10):
    v=solution['state'];p=solution['parameters'];a=solution['assumptions'];G=v['G'];Pi=v['Pi'];f=p['f']
    def period(t):
        A=G**t;P=Pi**t;PA=A*P
        d={'A':A,'P':P,'S':1.,'Pstar':P,'N':v['N'],'No':v['No'],'Nl':v['Nl']}
        for src,dst in [('c','C'),('co','Co'),('cl','Cl'),('cd','Cd'),('cf','Cf'),('yd','Yd'),('yf','Yf'),('I','I'),('Id','Id'),('If','If'),('k','K'),('kg','Kg'),('md','Md'),('x','X'),('cg','Cg'),('ig','Ig'),('yoil','Yoil'),('Ystar','Ystar')]:d[dst]=v[src]*A
        for src,dst in [('pd','Pd'),('pf','Pf'),('pdF','PdF'),('pfF','PfF'),('pI','PI'),('q','Q'),('mc','MC'),('rk','Rk'),('mcf','MCf'),('pM','PM'),('pOil','Poil'),('wt','Wt'),('pMt','PMt')]:
            d[dst]=v[src]*P*(A if src=='wt' else 1)
        d['Pfstar']=v['Pstar_f_real']*P
        for src,dst in [('w','W'),('v','V'),('b','B'),('bgf','Bgf'),('bf','Bf'),('bt','BT'),('ddb','Ddb'),('dda','Dda'),('dw','Dw'),('dk','Dk'),('df','Df'),('D','D'),('to','To'),('tl','Tl'),('rem','REM'),('rec_tax','RecTax'),('rec_oil','RecOil'),('rec_total','RecTotal'),('gp','Gp'),('gsp','Gsp'),('gt','GT'),('gb','Gb'),('dp','DP'),('dt','DT'),('exports','EXP'),('imports','IMP'),('tb','TB'),('cc','CC'),('GDP','GDP')]:d[dst]=v[src]*PA
        d['Lo']=v['lambdao']/(P*A**p['sigma']);d['Ll']=v['lambdal']/(P*A**p['sigma'])
        return d
    d=period(t);old=period(t-1);nxt=period(t+1);lag4=period(t-4)
    M=v['beta']*nxt['Lo']/d['Lo'];R=v['R'];Rf=v['Rf'];tc=v['tau_c'];tk=v['tau_k'];tv=v['tau_vat'];ta=v['tau_a'];tD=v['tau_D'];tI=v['tau_I'];to=v['tau_N_o'];tl=v['tau_N_l']
    Ho=d['Co']-v['zN']*d['A']*d['No']**(1+p['eta_o'])/(1+p['eta_o'])
    Hl=d['Cl']-v['zN']*d['A']*d['Nl']**(1+p['eta_l'])/(1+p['eta_l'])
    hn=d['N']/old['N'];hm=d['Md']/(G*old['Md']);hi=d['I']/(G*old['I'])
    hnp=nxt['N']/d['N'];hmp=nxt['Md']/(G*d['Md']);hip=nxt['I']/(G*d['I'])
    ad=(d['Pd']/old['Pd'])/(Pi**p['iota_d']*Pi**(1-p['iota_d']))
    af=(d['Pf']/old['Pf'])/(Pi**p['iota_f']*Pi**(1-p['iota_f']))
    Pw=Pi*G;aw=(d['W']/old['W'])/(Pw**p['iota_w']*Pw**(1-p['iota_w']))
    cn=p['zeta_N']/2*(hn-1)**2*d['W']*d['N'];cm=p['zeta_Md']/2*(hm-1)**2*d['PM']*d['Md']
    cd=p['zeta_d']/2*(ad-1)**2*d['Pd']*d['Yd'];cf=p['zeta_f']/2*(af-1)**2*d['Pf']*d['Yf'];cw=p['zeta_w']/2*(aw-1)**2*d['W']*d['N']
    rows=[]
    def eq(number,lhs,rhs,block,role='equilibrium'):
        diff=float(lhs-rhs);scale=max(1.,abs(float(lhs)),abs(float(rhs)))
        rows.append(dict(equation=str(number),evaluation_quarter=t,block=block,role=role,lhs=float(lhs),rhs=float(rhs),absolute_residual=abs(diff),scaled_residual=abs(diff)/scale,tolerance=tolerance,passes=abs(diff)/scale<tolerance))
    eq(1,Ho**(-p['sigma']),d['Lo']*(1+tc)*d['P'],'households')
    eq(2,Ho**(-p['sigma'])*d['A']*v['zN']*d['No']**p['eta_o'],d['Lo']*(1-to)*d['V'],'households')
    eq(3,d['Lo'],v['beta']*nxt['Lo']*R,'households')
    eq(4,d['Lo']*d['S'],v['beta']*nxt['Lo']*Rf*nxt['S'],'households')
    eq(5,d['No']**p['eta_o'],(1-to)*d['V']/((1+tc)*d['P']*d['A']*v['zN']),'households','redundant_ratio')
    eq(6,R,Rf*nxt['S']/d['S'],'external','deterministic_Euler_ratio')
    eq(7,Hl**(-p['sigma']),d['Ll']*(1+tc)*d['P'],'households')
    eq(8,Hl**(-p['sigma'])*d['A']*v['zN']*d['Nl']**p['eta_l'],d['Ll']*(1-tl)*d['V'],'households')
    eq(9,d['Nl']**p['eta_l'],(1-tl)*d['V']/((1+tc)*d['P']*d['A']*v['zN']),'households','redundant_ratio')
    eq(10,d['Cd'],p['omega_c']*(d['PdF']/d['P'])**(-p['theta_c'])*d['C'],'consumption')
    eq(11,d['Cf'],(1-p['omega_c'])*(d['PfF']/d['P'])**(-p['theta_c'])*d['C'],'consumption')
    eq(12,d['P'],(p['omega_c']*d['PdF']**(1-p['theta_c'])+(1-p['omega_c'])*d['PfF']**(1-p['theta_c']))**(1/(1-p['theta_c'])),'consumption')
    eq(13,p['zeta_w']*(aw-1)*aw*d['W']*d['N'],(1-p['theta_w'])*d['W']*d['N']+p['theta_w']*d['V']*d['N']+M*p['zeta_w']*(aw-1)*aw*nxt['W']*nxt['N'],'wages')
    eq(14,d['Dw'],(d['W']-d['V'])*d['N']-cw,'wages','dividend_definition')
    eq(15,d['Yd'],(d['Pd']/d['Pd'])**(-p['theta_d'])*d['Yd'],'domestic','symmetric_variety_demand')
    eq(16,d['Yd'],v['z']*(d['A']*d['N'])**(1-p['alpha_k']-p['alpha_Md'])*old['K']**p['alpha_k']*d['Md']**p['alpha_Md']*(old['Kg']/d['A'])**p['psi'],'production')
    eq(17,d['Rk'],p['alpha_k']*d['MC']*d['Yd']/old['K'],'production')
    eq(18,d['W'],(1-p['alpha_k']-p['alpha_Md'])*d['MC']*d['Yd']/d['N']-p['zeta_N']/2*d['W']*(hn-1)**2-p['zeta_N']*d['W']*hn*(hn-1)+M*p['zeta_N']*nxt['W']*hnp**2*(hnp-1),'production')
    eq(19,d['PM'],p['alpha_Md']*d['MC']*d['Yd']/d['Md']-p['zeta_Md']/2*d['PM']*(hm-1)**2-p['zeta_Md']*d['PM']*hm*(hm-1)+M*p['zeta_Md']*nxt['PM']*G*hmp**2*(hmp-1),'production')
    eq(20,d['Wt'],d['W']+p['zeta_N']/2*d['W']*(hn-1)**2+p['zeta_N']*d['W']*hn*(hn-1)-M*p['zeta_N']*nxt['W']*hnp**2*(hnp-1),'production','effective_cost_definition')
    eq(21,d['PMt'],d['PM']+p['zeta_Md']/2*d['PM']*(hm-1)**2+p['zeta_Md']*d['PM']*hm*(hm-1)-M*p['zeta_Md']*nxt['PM']*G*hmp**2*(hmp-1),'production','effective_cost_definition')
    an=1-p['alpha_k']-p['alpha_Md']
    eq(22,d['MC'],(d['Wt']/(an*d['A']))**an*(d['Rk']/p['alpha_k'])**p['alpha_k']*(d['PMt']/p['alpha_Md'])**p['alpha_Md']*(d['A']/old['Kg'])**p['psi']/v['z'],'production','dual_redundancy')
    eq(23,p['zeta_d']*d['Pd']*(ad-1)*ad,(1-p['theta_d'])*d['Pd']+p['theta_d']*d['MC']+M*p['zeta_d']*nxt['Pd']*nxt['Yd']/d['Yd']*(ad-1)*ad,'domestic_prices')
    eq(24,d['Ddb'],d['Pd']*d['Yd']-d['W']*d['N']-d['Rk']*old['K']-d['PM']*d['Md']-cn-cm-cd,'dividends')
    eq(25,d['Dda'],(1-tk)*d['Ddb'],'dividends')
    eq(26,d['K'],(1-p['delta'])*old['K']+d['I']*(1-p['zeta_I']/2*(hi-1)**2),'capital')
    eq(27,d['Q'],M*((1-tk)*nxt['Rk']+tk*p['delta']*nxt['Q']+(1-p['delta'])*nxt['Q']),'capital')
    eq(28,d['PI'],d['Q']*(1-p['zeta_I']/2*(hi-1)**2-p['zeta_I']*hi*(hi-1))+M*nxt['Q']*p['zeta_I']*G*hip**2*(hip-1),'capital')
    eq(29,d['Id'],p['omega_I']*((1-tI)*d['PdF']/d['PI'])**(-p['theta_I'])*d['I'],'investment')
    eq(30,d['If'],(1-p['omega_I'])*((1-tI)*d['PfF']/d['PI'])**(-p['theta_I'])*d['I'],'investment')
    eq(31,d['PI'],(p['omega_I']*((1-tI)*d['PdF'])**(1-p['theta_I'])+(1-p['omega_I'])*((1-tI)*d['PfF'])**(1-p['theta_I']))**(1/(1-p['theta_I'])),'investment')
    eq(32,d['Dk'],((1-tk)*d['Rk']+tk*p['delta']*d['Q'])*old['K']-(1-tI)*(d['PdF']*d['Id']+d['PfF']*d['If']),'dividends')
    eq(33,d['Yf'],(d['Pf']/d['Pf'])**(-p['theta_f'])*d['Yf'],'imports','symmetric_variety_demand')
    eq(34,p['zeta_f']*d['Pf']*(af-1)*af,(1-p['theta_f'])*d['Pf']+p['theta_f']*(1+ta)*d['MCf']+M*p['zeta_f']*nxt['Pf']*nxt['Yf']/d['Yf']*(af-1)*af,'import_prices')
    eq(35,d['Df'],d['Pf']*d['Yf']-(1+ta)*d['MCf']*d['Yf']-cf,'dividends')
    eq(36,R**4,(R**4)**p['phi_i']*((R**4)*(Pi**4/Pi**4)**p['phi_pi']*(G**4/G**4)**p['phi_y'])**(1-p['phi_i']),'policy','stationary_Taylor')
    eq(37,d['Gp'],d['PdF']*(d['Cg']+d['Ig']),'fiscal')
    eq(38,d['Kg'],(1-p['delta_g'])*old['Kg']+p['phi']*d['Ig'],'public_capital')
    eq(39,d['Gsp'],d['PdF']*(d['Cg']+d['Ig'])+d['Tl'],'fiscal')
    eq(40,d['Gb'],(R-1)*old['B']+(Rf-1)*d['S']*old['Bgf'],'fiscal')
    eq(41,d['GT'],d['Gsp']+d['Gb'],'fiscal')
    eq(42,d['RecOil'],p['omega_oil']*p['psi_oil']*lag4['S']*lag4['Poil']*lag4['Yoil'],'oil')
    tax=tc*d['P']*d['C']+(1-f)*to*d['V']*d['No']+f*tl*d['V']*d['Nl']+tk*(d['Ddb']+d['Rk']*old['K']-p['delta']*d['Q']*old['K'])+ta*d['MCf']*d['Yf']+tv*(d['Pd']*d['Yd']+d['Pf']*d['Yf'])+tD*d['D']-tI*(d['PdF']*d['Id']+d['PfF']*d['If'])
    eq(43,d['RecTax'],tax,'fiscal')
    eq(44,d['RecTotal'],d['RecTax']+d['RecOil']+d['To'],'fiscal')
    eq(45,d['Gsp']+R*old['B']+Rf*d['S']*old['Bgf'],d['RecTotal']+d['B']+d['S']*d['Bgf'],'fiscal')
    eq(46,d['DP'],d['Gsp']-d['RecTotal'],'fiscal')
    eq(47,d['DT'],d['DP']+d['Gb'],'fiscal')
    eq(48,d['DT']/d['GDP'],v['fiscal_target'],'policy','constant_total_deficit_specialization')
    eq(49,d['BT'],d['B']+d['S']*d['Bgf'],'fiscal')
    borrowing=d['DP']+(R-1)*old['B']+(Rf-1)*d['S']*old['Bgf']
    eq(50,d['B'],p['phi_B']*borrowing+old['B'],'fiscal','corrected_public_foreign_subscript')
    eq(51,d['S']*d['Bgf'],(1-p['phi_B'])*borrowing+d['S']*old['Bgf'],'fiscal')
    eq(52,Rf,v['Rstar']*(1+v['premium']),'external')
    eq(53,1+v['premium'],math.exp(p['Phi']*((d['S']*(d['Bgf']-d['Bf'])/d['GDP']-(v['bgf']-v['bf']))+(d['B']/d['GDP']-v['b'])))*(1+v['zprem']),'external')
    eq(54,d['X'],(d['PdF']/(d['S']*d['Pstar']))**(-p['theta_x'])*d['Ystar'],'external')
    eq(55,d['EXP'],d['PdF']*d['X']+d['S']*d['Poil']*d['Yoil'],'external')
    eq(56,d['IMP'],d['S']*d['Pfstar']*d['Yf']+d['PM']*d['Md'],'external')
    eq(57,d['TB'],d['EXP']-d['IMP'],'external')
    eq(58,d['Yd'],d['Cd']+d['Id']+d['Cg']+d['Ig']+d['X']+(cn+cm+cd+cw)/d['PdF'],'goods')
    eq(59,d['Yf'],d['Cf']+d['If']+cf/d['PfF'],'goods')
    cc=d['EXP']-d['IMP']+d['REM']-(d['S']*d['Poil']*d['Yoil']-p['omega_oil']*lag4['S']*lag4['Poil']*lag4['Yoil'])-(Rf-1)*d['S']*old['Bgf']+(Rf-1)*d['S']*old['Bf']
    eq(60,d['S']*(d['Bf']-old['Bf'])-d['S']*(d['Bgf']-old['Bgf']),cc,'external','aggregate_budget_redundancy')
    eq(61,d['CC'],cc,'external','current_account_definition')
    # Additional unnumbered budgets, aggregation and closures must also hold.
    eq('HH_RIC_BUDGET',(1+tc)*d['P']*(1-f)*d['Co']+d['B']+d['S']*d['Bf']+d['To'],(1-to)*d['V']*(1-f)*d['No']+R*old['B']+Rf*d['S']*old['Bf']+(1-tD)*d['D']+(1-p['psi_oil'])*p['omega_oil']*lag4['S']*lag4['Poil']*lag4['Yoil'],'households','unnumbered_aggregate_budget')
    eq('HH_LIQ_BUDGET',(1+tc)*d['P']*f*d['Cl'],(1-tl)*d['V']*f*d['Nl']+d['Tl']+d['REM'],'households','unnumbered_aggregate_budget')
    eq('AGG_CONSUMPTION',d['C'],(1-f)*d['Co']+f*d['Cl'],'aggregation')
    eq('AGG_LABOR',d['N'],(1-f)*d['No']+f*d['Nl'],'aggregation')
    eq('AGG_DIVIDENDS',d['D'],d['Dda']+d['Dk']+d['Dw']+d['Df'],'aggregation')
    eq('GDP_EXPENDITURE',d['GDP'],d['P']*d['C']+d['PdF']*d['Id']+d['PfF']*d['If']+d['PdF']*(d['Cg']+d['Ig'])+d['EXP']-d['IMP'],'closure','assumed_goods_expenditure_GDP')
    eq('GDP_OUTPUT',d['GDP'],d['PdF']*d['Yd']+d['PfF']*d['Yf']-d['PM']*d['Md']-d['MCf']*d['Yf']+d['S']*d['Poil']*d['Yoil'],'closure','independent_output_identity')
    eq('CONSUMPTION_CES',d['C'],(p['omega_c']**(1/p['theta_c'])*d['Cd']**((p['theta_c']-1)/p['theta_c'])+(1-p['omega_c'])**(1/p['theta_c'])*d['Cf']**((p['theta_c']-1)/p['theta_c']))**(p['theta_c']/(p['theta_c']-1)),'aggregation')
    eq('INVESTMENT_CES',d['I'],(p['omega_I']**(1/p['theta_I'])*d['Id']**((p['theta_I']-1)/p['theta_I'])+(1-p['omega_I'])**(1/p['theta_I'])*d['If']**((p['theta_I']-1)/p['theta_I']))**(p['theta_I']/(p['theta_I']-1)),'aggregation')
    eq('VAT_DOMESTIC',d['PdF'],(1+tv)*d['Pd'],'prices')
    eq('VAT_IMPORTED',d['PfF'],(1+tv)*d['Pf'],'prices')
    eq('IMPORT_UNIT_COST',d['MCf'],d['S']*d['Pfstar'],'prices')
    eq('CAPITAL_DIVIDEND_IDENTITY',d['Dk'],v['q']*(v['Rreal']-G)*v['klag']*d['P']*d['A'],'capital','independent_intertemporal_identity')
    return rows

if __name__=='__main__':
    out=ROOT/'outputs/steady_state';solution=json.loads((out/'solution.json').read_text(encoding='utf-8'))
    rows=[]
    for t in [0,4,20]:rows.extend(evaluate(solution,t))
    with (out/'equilibrium_residuals.csv').open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
    summary=dict(status='PASS' if all(x['passes'] for x in rows) else 'FAIL',numbered_equations=61,additional_conditions=len(rows)//3-61,evaluation_quarters=[0,4,20],total_checks=len(rows),max_scaled_residual=max(x['scaled_residual'] for x in rows),max_absolute_residual=max(x['absolute_residual'] for x in rows),tolerance=1e-10,failed=[x for x in rows if not x['passes']],scope='Balanced-growth no-default steady state, explicit conditional completion. No transition/determinacy claim.')
    (out/'equilibrium_check.json').write_text(json.dumps(summary,indent=2),encoding='utf-8');print(json.dumps(summary,indent=2))
    if summary['status']!='PASS':raise SystemExit(1)
