"""Calendar, zero-news and inherited-equation tests before interpretation."""
from pathlib import Path
import sys,json
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'replication'))
from coffee_global_investment import GlobalInvestmentModel
from regime2027 import program,history_program,RegimeTree
from news_tree import NewsTree
from long_debt_path import program as old_program
import numpy as np
OUT=ROOT/'outputs/bifurcation2027';OUT.mkdir(parents=True,exist_ok=True);m=GlobalInvestmentModel();tests=[]
def check(name,error,tol=1e-10):
    tests.append(dict(name=name,error=float(error),tolerance=tol,passed=bool(error<tol)))
H=32;T=np.load(ROOT/'outputs/news2027/linear_matrices.npz')['T'];zero=np.zeros(m.n)
for delay in [0,8]:
    g,w=program(m,H,delay);reference=.045-m.dp_ss
    check(f'delay{delay}_first_reduction',abs(g[delay]-reference*2**(-1/8)))
    check(f'delay{delay}_feedback_starts',abs(w[delay]-1))
    check(f'delay{delay}_last_no_adjustment',abs(g[delay-1]-reference) if delay else 0.)
    gg,ww=program(m,H,delay,calendar=0);og,ow=old_program(m,H,delay)
    check(f'delay{delay}_old_calendar_bridge',max(abs(gg-og).max(),abs(ww-ow).max()))
    check(f'delay{delay}_half_life',abs(g[delay+8]-g[delay]/2))
profile=np.linspace(.005,.041,28);g,w=history_program(m,100,profile)
check('no_pre2027_fiscal_feedback',abs(w[:28]).max())
check('past_fiscal_profile_unchanged',abs(g[:28]-(profile-m.dp_ss)).max())
check('first_correction_2027Q1',abs(w[28]-1))
old=NewsTree(m,T,zero,H=H,dates=(1,5),delay=8)
new=RegimeTree(m,T,zero,H=H,dates=(1,5),delay=8,calendar=0.)
x,p=new.seed(np.zeros((H,m.n)))
check('tree_old_calendar_exact_bridge',abs(old.residual(x,p)-new.residual(x,p)).max())
new=RegimeTree(m,T,zero,H=H,dates=(1,5),delay=8)
g,w=program(m,H,delay=8)
check('tree_new_fiscal_calendar',max(abs(new.gap-g[new.time]).max(),abs(new.weight-w[new.time]).max()))
check('stationary_regime_terminal',abs(m.residual(zero,zero,zero)).max(),1e-9)
result=dict(status='PASS' if all(t['passed'] for t in tests) else 'FAIL',count=len(tests),tests=tests)
(OUT/'contract_checks.json').write_text(json.dumps(result,indent=2),encoding='utf-8');print(json.dumps(result,indent=2),flush=True)
assert result['status']=='PASS'
