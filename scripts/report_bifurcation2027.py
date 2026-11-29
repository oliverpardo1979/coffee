"""Only validated paths enter the main comparison. Rates and units explicit."""
from pathlib import Path
import sys,json,csv
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'replication'));sys.path.append(str(ROOT/'.runtime_deps'))
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from coffee_global_investment import GlobalInvestmentModel
from regime2027 import RegimeTree
from default_diagnostics import paths,probabilities
from news_program import annual_observables
OUT=ROOT/'outputs/bifurcation2027';OLD=ROOT/'outputs/news2027';m=GlobalInvestmentModel()
raw=np.load(OUT/'compliance_640.npz');full=raw['x'];T=raw['T'];common=raw['common'];summary=json.loads((OUT/'history_summary.json').read_text(encoding='utf-8'))

def csvout(name,rows):
    with (OUT/name).open('w',encoding='utf-8',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)

def observations(path,default_at=None):
    x=np.vstack([np.zeros((8,m.n)),path]);d=m.unpack(x);lag=np.vstack([np.zeros(m.n),x[:-1]])
    h=np.zeros(len(x))
    if default_at is not None:h[8+default_at]=.5
    v=m.default_flows(lag,x,hF=h);nominal=np.cumprod(d['Pi']*m.s['G']);gdp=d['y']*nominal
    debt=np.full(len(x),np.nan);debt[3:]=(d['b'][3:]+d['Z'][3:]*d['bgf'][3:]-m.ag)*nominal[3:]/np.convolve(gdp,np.ones(4),'valid')
    ob=dict(time=2018+np.arange(len(x))/4,Y=100*(d['y']/m.ss['y']-1),C=100*(v['c']/m.core.steady_derived['c']-1),
        I=100*(d['I']/m.ss['I']-1),Cg=100*(d['cg']/m.ss['cg']-1),debt=100*debt,dp=100*v['dp']/d['y'],
        qF=d['qF'],policy=100*(d['R']**4-1),inflation=100*(d['Pi']**4-1))
    ann=[]
    for year in range(len(x)//4):
        sl=slice(4*year,4*year+4);end=4*year+3;den=sum(gdp[sl])
        ann.append(dict(year=2018+year,debt=float((d['b'][end]+d['Z'][end]*d['bgf'][end]-m.ag)*nominal[end]/den),
            primary_deficit=float(sum(v['dp'][sl]*nominal[sl])/den),Y=float(np.mean(ob['Y'][sl])),C=float(np.mean(ob['C'][sl]))))
    return ob,ann

good,gannual=observations(full);pay=np.load(OUT/'postponement_fullpayment_640.npz')['x'];control,cannual=observations(np.vstack([full[:28],pay]))
curves=[('compliance','Cumplimiento desde 2027',good,gannual,'#247455','-'),
        ('fullpayment_control','Postergación sin riesgo (control)',control,cannual,'#777777',':')]
games=[]
for file in sorted(OUT.glob('external*_summary.json')):
    s=json.loads(file.read_text(encoding='utf-8'))
    if s['status'] in ['PASS_FINITE_ONE_REVIEW_CREDIBILITY_REGIME','PASS_FINITE_REVIEW_CREDIBILITY_REGIME']:games.append((file,s))
games.sort(key=lambda pair:(-len(pair[1].get('dates',[8])),pair[1].get('dates',[8])[0],pair[0].name))
root_comparison=None;chosen=None
if games:
    chosen,s=games[0];tag=chosen.name[:-len('_summary.json')];r=np.load(OUT/(tag+'_640.npz'))
    tr=RegimeTree(m,T,common,H=640,dates=tuple(r['dates']),delay=8);weights=probabilities(tr,r['p']);histories=paths(tr,r['x']);branch_obs=[];branch_ann=[]
    for j,path in enumerate(histories):
        ob,ann=observations(np.vstack([full[:28],path]),default_at=28+int(tr.dates[j-1]) if j else None)
        branch_obs.append(ob);branch_ann.append(ann)
    expected={k:sum(w*ob[k] for w,ob in zip(weights,branch_obs)) for k in good};expected['time']=good['time']
    expected_ann=[dict(year=branch_ann[0][j]['year'],**{k:sum(w*ann[j][k] for w,ann in zip(weights,branch_ann)) for k in ['debt','primary_deficit','Y','C']}) for j in range(len(gannual))]
    curves.append(('credibility_expected','Pérdida de credibilidad, esperanza',expected,expected_ann,'#b33e35','-'))
    j=int(np.argmax(weights[1:]))+1;date=int(tr.dates[j-1])
    curves.append(('default_realized',f'Default {2027+date//4}-T{date%4+1}, rama condicionada',branch_obs[j],branch_ann[j],'#d4938c','--'))
    same_dates=[pair for pair in games[1:] if pair[1].get('dates',[8])==list(tr.dates)]
    if same_dates:
        other=np.load(OUT/(same_dates[0][0].name[:-len('_summary.json')]+'_640.npz'))
        root_comparison=dict(state_difference=float(abs(r['x']-other['x']).max()),probability_difference=float(abs(r['p']-other['p']).max()))

plt.rcParams.update({'font.family':'DejaVu Sans','font.size':10,'axes.spines.top':False,'axes.spines.right':False,'savefig.dpi':180})
fig,axes=plt.subplots(3,2,figsize=(12,10),layout='constrained')
spec=[('debt','Deuda neta','% PIB nominal últimos cuatro trimestres'),('dp','Déficit primario','% PIB trimestral, déficit positivo'),
      ('Y','PIB','% frente a la senda estacionaria'),('C','Consumo privado','% frente a la senda estacionaria'),
      ('I','Inversión privada','% frente a la senda estacionaria'),('Cg','Consumo público','% frente a la senda estacionaria')]
for ax,(key,title,unit) in zip(axes.flat,spec):
    ax.axhline(good[key][7],color='#999999',ls='--',lw=1,label='Senda estacionaria')
    ax.plot(good['time'][:36],good[key][:36],color='black',lw=2,label='Historia común 2020–2026')
    for key_case,label,ob,ann,color,style in curves:ax.plot(ob['time'][36:],ob[key][36:],color=color,ls=style,lw=1.8,label=label)
    ax.set_title(title);ax.set_ylabel(unit);ax.set_xlim(2019,2047);ax.grid(alpha=.18)
    for year in [2020,2027]:ax.axvline(year,color='#888888',ls=':',lw=.8)
    ax.set_xlabel('Año')
fig.suptitle('Ajuste anunciado para 2027 · historia común hasta 2026 · Taylor y flotación',fontsize=13)
fig.legend(*axes[0,0].get_legend_handles_labels(),loc='outside lower center',ncol=2,fontsize=8)
if not games:fig.text(.5,.965,'Régimen con default aún no validado. La postergación sin riesgo es solo un control.',ha='center',fontsize=9,color='#b33e35')
elif games[0][1].get('production_closure')=='free_disposal':fig.text(.5,.965,'Crisis con extensión propia: producción con libre disposición',ha='center',fontsize=9)
fig.savefig(OUT/'comparison_2020_2046.png');fig.savefig(OUT/'comparison_2020_2046.pdf');plt.close(fig)
fig,axes=plt.subplots(3,1,figsize=(10,9),layout='constrained')
for ax,(key,title,unit) in zip(axes,[('qF','Precio del bono externo','Por unidad de valor facial'),('policy','Tasa nominal de política','% efectivo anual, sin piso de tasas'),('inflation','Inflación','% anualizada del trimestre')]):
    ax.axhline(good[key][7],color='#999999',ls='--',lw=1,label='Senda estacionaria');ax.plot(good['time'][:36],good[key][:36],color='black',lw=2,label='Historia común 2020–2026')
    for key_case,label,ob,ann,color,style in curves:ax.plot(ob['time'][36:],ob[key][36:],color=color,ls=style,lw=1.7,label=label)
    ax.set_title(title);ax.set_ylabel(unit);ax.set_xlim(2019,2047);ax.grid(alpha=.18);ax.axvline(2027,color='#888888',ls=':',lw=.8)
    if key=='qF':ax.set_ylim(.4,1.05)
fig.suptitle('Noticia de 2027 y precios de deuda',fontsize=13);fig.legend(*axes[0].get_legend_handles_labels(),loc='outside lower center',ncol=2,fontsize=8)
fig.savefig(OUT/'financial_paths.png');fig.savefig(OUT/'financial_paths.pdf');plt.close(fig)
fig,axes=plt.subplots(1,2,figsize=(12,4.5),layout='constrained')
for ax,key,title in zip(axes,['debt','Y'],['Deuda neta, % PIB móvil anual','PIB, % frente a la senda estacionaria']):
    ax.axhline(good[key][7],color='#999999',ls='--',lw=1)
    for key_case,label,ob,ann,color,style in curves:ax.plot(ob['time'],ob[key],color=color,ls=style,label=label)
    ax.set_title(title);ax.set_xlim(2019,2120);ax.grid(alpha=.18)
fig.suptitle('Convergencia · solución calculada hasta 2186');fig.legend(*axes[0].get_legend_handles_labels(),loc='outside lower center',ncol=2,fontsize=8)
fig.savefig(OUT/'convergence.png');fig.savefig(OUT/'convergence.pdf');plt.close(fig)
quarters=[];years=[];headlines=[]
for key_case,label,ob,ann,color,style in curves:
    for i,t in enumerate(ob['time']):quarters.append(dict(scenario=key_case,time=float(t),**{k:float(v[i]) for k,v in ob.items() if k!='time'}))
    years.extend(dict(scenario=key_case,**row) for row in ann)
    a2027=next(row for row in ann if row['year']==2027)
    headlines.append(dict(scenario=key_case,year2027_primary_deficit=a2027['primary_deficit'],year2027_net_debt=a2027['debt'],
        minimum_Y_2027_2046=float(min(ob['Y'][36:116])),minimum_C_2027_2046=float(min(ob['C'][36:116])),
        minimum_I_2027_2046=float(min(ob['I'][36:116])),minimum_nominal_policy_2027_2046=float(min(ob['policy'][36:116]))))
csvout('quarterly_paths.csv',quarters);csvout('annual_paths.csv',years);csvout('headline_comparison.csv',headlines)
params=list(csv.DictReader((OLD/'parameter_provenance.csv').open(encoding='utf-8-sig')));fields=list(params[0])
for row in params:
    if row['name'] in ['history_B_sine_squared_amplitude','end2026_net_debt_target_B','history_B_selection','review_dates_four']:
        row['news2027_treatment']='INACTIVE in current experiment. No imposed2026 stock, no pre2027 consolidation. Four-review game not run under this calendar.'
    if row['name']=='delay_quarters':row['news2027_treatment']='8quarters, adjustment2027Q1 vs2029Q1'
    if row['name']=='primary_deficit2027':row['news2027_treatment']='.045 annual no-adjustment reference. Compliance deficit responds endogenously from2027.'
    if row['name']=='common_real_states':row['news2027_treatment']='Recomputed under anticipated adjustment2027Q1, identical through2026 in all scenarios'
extra=[('first_adjustment','2027Q1','authorized_calendar','Oliver, current instruction'),('postponed_adjustment','2029Q1','assumed_policy','Eight-quarter delay, earlier module delayed2028 to2030'),
    ('calendar_homotopy',1.,'numerical_only','Target calendar1; intermediate0-1 points not reported as policy scenarios'),
    ('history_stock_target','none','explicit_convention','End2026 debt is endogenous,2019 is inherited stationary model state')]
for name,value,status,source in extra:
    row={k:'' for k in fields};row.update(name=name,value=value,status=status,source=source,news2027_treatment='Current experiment');params.append(row)
csvout('parameter_provenance.csv',params)
eq=list(csv.DictReader((OLD/'equilibrium_conditions.csv').open(encoding='utf-8-sig')))
eq[-1]['default_amendment']+=' New fiscal calendar: compliance begins2027Q1, postponement2029Q1, exclusion budget unchanged.'
if games and games[0][1].get('production_closure')=='free_disposal':
    eq[10]['status']='OWN_KKT_COMPLETION'
    eq[10]['default_amendment']='yd<=capacity, mc>=0, mc*(capacity-yd)=0. Own free-disposal completion, no new coefficient. Equality recovered when mc>0.'
    row={k:'' for k in fields};row.update(name='production_closure',value='free disposal KKT',status='own_structural_completion',source='notes/bifurcacion_2027_resultados.md',news2027_treatment='Only crisis completion changes, normal history and first-order matrices preserved');params.append(row)
    csvout('parameter_provenance.csv',params)
csvout('equilibrium_conditions.csv',eq)
result=dict(status='PASS_FINITE_REVIEW_COMPARISON' if games else 'PARTIAL_COMPARISON_NO_VALIDATED_CREDIBILITY_ROOT',
    validated_games=[p.name for p,s in games],main_default_game=chosen.name if chosen else None,root_comparison=root_comparison,
    end2026_net_debt=summary['end2026_net_debt'],headlines=headlines,parameter_ledger_rows=len(params),conditions_per_node=41,
    scope='Stylized history, not empirical reconstruction. Exact shared past, surprise2027 news. No fiscal dominance, no nominal rate floor. Eligible default reviews are exogenous approximations, see each listed game.')
(OUT/'report_summary.json').write_text(json.dumps(result,indent=2),encoding='utf-8');print(json.dumps(result,indent=2),flush=True)
