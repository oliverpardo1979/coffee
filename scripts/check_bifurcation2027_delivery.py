"""Independent re-evaluation of saved paths, limits, and preserved sources."""
from pathlib import Path
from types import SimpleNamespace
import sys,json,hashlib,csv
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'replication'))
import numpy as np
from coffee_global_investment import GlobalInvestmentModel
from regime2027 import RegimeTree,program,history_program
from news_program import path_check,annual_observables
from news_diagnostics import capital_profits,inspect
from news_path import solve
OUT=ROOT/'outputs/bifurcation2027';OLD=ROOT/'outputs/news2027';m=GlobalInvestmentModel();raw=np.load(OUT/'compliance_640.npz')
x=raw['x'];T=raw['T'];common=raw['common'];zero=np.zeros(m.n);checks=[]
dg=path_check(m,T,x,zero,raw['gap'],raw['weight']);assert dg['passed']
pf=capital_profits(SimpleNamespace(m=m,H=len(x),T=T,common=zero,branch=[],dates=[]),x,[]);assert pf['status']=='PASS'
h=float(abs(np.load(OUT/'compliance_320.npz')['x'][:108]-x[:108]).max());assert h<1e-5
assert np.array_equal(common,x[27])
past=float(abs(m.residual(np.vstack([zero,x[:27]]),x[:28],x[1:29],gap=raw['gap'][:28],feedback_weight=raw['weight'][:28])).max());assert past<1e-8
# No fiscal surprise: re-solve continuation, recover the announced plan.
g,w=program(m,640);recovered,logs=solve(m,T,x[28:],common,g,w)
recovery=float(abs(recovered-x[28:]).max());assert recovery<1e-8
checks.append(dict(case='compliance',diagnostic=dg,capital_firm=pf,horizon_error=h,past_information_set_residual=past,zero_news_recovery_error=recovery))
pay=np.load(OUT/'postponement_fullpayment_640.npz');pdiag=path_check(m,T,pay['x'],common,pay['gap'],pay['weight']);assert pdiag['passed']
pp=capital_profits(SimpleNamespace(m=m,H=640,T=T,common=common,branch=[],dates=[]),pay['x'],[]);assert pp['status']=='PASS'
ph=float(abs(np.load(OUT/'postponement_fullpayment_320.npz')['x'][:80]-pay['x'][:80]).max());assert ph<1e-5
assert np.array_equal(common,pay['common']);assert np.array_equal(x[:28],np.vstack([x[:28],pay['x']])[:28])
checks.append(dict(case='postponement_fullpayment_control',diagnostic=pdiag,capital_firm=pp,horizon_error=ph,common_prefix_identical=True))
games=[]
for file in sorted(OUT.glob('external*_summary.json')):
    summary=json.loads(file.read_text(encoding='utf-8'))
    if summary['status'] not in ['PASS_FINITE_ONE_REVIEW_CREDIBILITY_REGIME','PASS_FINITE_REVIEW_CREDIBILITY_REGIME']:continue
    tag=file.name[:-len('_summary.json')];r=np.load(OUT/(tag+'_640.npz'));assert np.array_equal(r['common'],common)
    if summary.get('production_closure')=='free_disposal':
        from regime_disposal import DisposalModel,DisposalTree,inspect as disposal_inspect
        mm=DisposalModel();tree=DisposalTree(mm,T,common,H=640,dates=tuple(r['dates']),delay=8);diag=disposal_inspect(tree,r['x'],r['p'])
    else:
        mm=m;tree=RegimeTree(m,T,common,H=640,dates=tuple(r['dates']),delay=8);diag=inspect(tree,r['x'],r['p'])
    profit=capital_profits(tree,r['x'],r['p'])
    assert diag['passed'] and profit['status']=='PASS'
    tree.intensity=0;z,p=tree.seed(pay['x']);err=float(abs(tree.residual(z,p)).max());assert err<2e-8
    no_news=type(tree)(mm,T,common,H=640,dates=tuple(r['dates']),delay=0);no_news.intensity=0
    z,p=no_news.seed(x[28:]);nn=float(abs(no_news.residual(z,p)).max());assert nn<2e-8
    games.append(dict(case=tag,dates=r['dates'].tolist(),production_closure=summary.get('production_closure','equality'),diagnostic=diag,capital_firm=profit,
        zero_severity_recovers_postponement=err,zero_news_recovers_compliance=nn,common_state_identical=True))
contract=json.loads((OUT/'contract_checks.json').read_text(encoding='utf-8'));assert contract['status']=='PASS'
source_hashes={}
for file,field in [(ROOT/'outputs/endogenous_default/run_receipt.json','source_hashes'),(OLD/'run_receipt.json','current_kernel_hashes')]:
    source_hashes.update(json.loads(file.read_text(encoding='utf-8'))[field])
assert all(hashlib.sha256((ROOT/name).read_bytes()).hexdigest()==sha for name,sha in source_hashes.items())
annual=annual_observables(m,x);assert annual[7]['primary_deficit']<.045
assert min(m.unpack(x[:28])['cg']/m.ss['cg'])>=1
report=json.loads((OUT/'report_summary.json').read_text(encoding='utf-8'))
with (OUT/'quarterly_paths.csv').open(encoding='utf-8-sig') as f:rows=list(csv.DictReader(f))
names={r['scenario'] for r in rows};reference=np.array([[float(r[k]) for k in ['Y','C','I','Cg','debt','dp','policy','qF']] for r in rows if r['scenario']=='compliance' and 2020<=float(r['time'])<2027])
for name in names:
    prefix=np.array([[float(r[k]) for k in ['Y','C','I','Cg','debt','dp','policy','qF']] for r in rows if r['scenario']==name and 2020<=float(r['time'])<2027])
    assert abs(prefix-reference).max()<1e-10
assert len(list(csv.DictReader((OUT/'equilibrium_conditions.csv').open(encoding='utf-8-sig'))))==41
result=dict(status='PASS_REPORTED_BIFURCATION' if games else 'PASS_PARTIAL_NO_CREDIBILITY_SOLUTION',paths=checks,validated_games=games,
    verified_old_source_hashes=len(source_hashes),contract_checks=contract['count'],conditions_per_node=41,
    radius=float(max(abs(np.linalg.eigvals(T)))),common_prefix_identical_in_exported_curves=True,
    end2026_net_debt=annual[6]['net_debt'],compliance2027_primary_deficit=annual[7]['primary_deficit'],
    complete_recurrent_default_solution=False,author_Figure5_replicated=False,
    scope='Only listed games validated. Local terminal uniqueness, not global equilibrium uniqueness. Stylized fiscal history. No floor on nominal policy rates.')
(OUT/'delivery_checks.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
(OUT/'preserved_source_hashes.json').write_text(json.dumps(source_hashes,indent=2),encoding='utf-8')
print(json.dumps({k:v for k,v in result.items() if k not in ['paths','validated_games']},indent=2),flush=True)
