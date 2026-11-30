"""Historical experiment with fixed total balance and adjusting public investment.

For the primary-balance transition, use resolver_balance_primario.py.
preparar_cierre_coffee_original.py records the 2026Q4 conditioning data.
"""
import csv
import sys
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'replication'))
from coffee_long_debt import BatchCore
from qz_solver import solve_qz
from base2026_history import DEBT_RATIO_2026, POLICY_PCT_2026Q4, load_history
import news_path


class OriginalEquations(BatchCore):
    def residual(self, *args, gap=None, feedback_weight=None, **kwargs):
        return super().residual(*args, **kwargs)


model = OriginalEquations()
output = ROOT / 'outputs' / 'equilibrio_base2026'
output.mkdir(parents=True, exist_ok=True)
_, volumes, nominal = load_history(output)
history = model.ss.copy()
growth = model.s['G']
for j in range(1, 5):
    history[f'y{j}'] = volumes[-1-j] / volumes[-1] * growth**j
stock = DEBT_RATIO_2026 * sum(nominal) / nominal[-1]
domestic = 938.780 / (938.780 + 261.459)
history.update(b=stock*domestic, bgf=stock*(1-domestic)/history['Z'], R=(1+POLICY_PCT_2026Q4/100)**.25)
initial = model.pack(history)
status, transition, _ = solve_qz(*model.linearize())
assert transition is not None, status
# The algebraic model allows signed public investment. Verify its sign explicitly.
default_mask = news_path.positive_mask
news_path.positive_mask = lambda m: default_mask(m) & np.array([k != 'ig' for k in m.names])

def simulate(horizon):
    return news_path.solve(model, transition, np.zeros((horizon,model.n)),
                           initial, 0, 0, tol=2e-10)[0]

short = simulate(96)
path = simulate(192)
difference = abs(short[:40]-path[:40]).max()
lag = initial
rows = []
price = 1.
for t, current in enumerate(path):
    d = model.unpack(current)
    v = model.derive(d,model.unpack(lag))
    checks = model.accounting(lag,current)
    assert max(abs(checks[k]) for k in ['government_budget','balance_of_payments']) < 1e-8
    assert min(v[k] for k in ['H','Hl','c','N']) > 0
    price *= d['Pi']
    factor = growth**(t+1)
    rows.append(dict(year=2027+t//4,quarter=1+t%4,real_y=d['y']*factor,
                     nominal_y=d['y']*factor*price,price=price,consumption=v['c']/d['y'],
                     revenues=v['rec']/d['y'],primary_spend=v['gp']/d['y'],
                     interest=v['gb']/d['y'],total_spend=(v['gp']+v['gb'])/d['y'],
                     primary_deficit=v['dp']/d['y'],deficit=v['dt']/d['y'],
                     public_investment=v['pdF']*d['ig']/d['y'],
                     real_fx=100*d['Z']/history['Z'],policy=100*(d['R']**4-1),
                     debt=(d['b']+d['Z']*d['bgf'])*factor*price,
                     public_consumption=v['pdF']*model.s['cg']/d['y'],
                     transfers=model.s['tl']/d['y']))
    lag=current

def save(name, records):
    with (output/name).open('w', newline='', encoding='utf-8') as f:
        writer=csv.DictWriter(f,fieldnames=records[0]);writer.writeheader();writer.writerows(records)

save('trimestres.csv',rows[:40])
prior=sum(volumes[-4:])/volumes[-1]
annual=[]
for i in range(0,40,4):
    group=rows[i:i+4]
    y=sum(q['real_y'] for q in group)
    weights=np.array([q['nominal_y'] for q in group])
    a=dict(year=group[-1]['year'],growth_pct=100*(y/prior-1),real_gdp_index=100*y/(sum(volumes[-4:])/volumes[-1]))
    for field in ['consumption','revenues','primary_spend','interest','total_spend','primary_deficit','deficit','public_investment']:
        a[field]=100*np.average([q[field] for q in group],weights=weights)
    a.update(debt=100*group[-1]['debt']/sum(weights),real_fx_q4=group[-1]['real_fx'],policy_q4=group[-1]['policy'])
    annual.append(a)
    prior=y
save('anual.csv',annual)
save('inicial.csv',[dict(variable=k,initial=history[k],steady=model.ss[k]) for k in history])
print('terminal sensitivity, residual, minimum public investment/GDP, Q4 GDP estimate',
      difference,abs(news_path.evaluate(model,transition,path,initial,0,0)).max(),
      min(q['public_investment'] for q in rows),volumes[-1])
print(annual[:2])
