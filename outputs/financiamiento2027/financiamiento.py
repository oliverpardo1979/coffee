"""Necesidad de colocacion del GNC bajo pago integro. Solo biblioteca estandar."""
import csv
import json
from collections import defaultdict
from math import isclose
from pathlib import Path

folder = Path(__file__).resolve().parent
data = json.loads((folder / "insumos.json").read_text())
tranches = data["tramos"]
assert isclose(sum(t[3] for t in tranches), 1)
schedule = defaultdict(float)
annual = []
issuance = []
gdp = data["pib_2027_aproximado"]
net_debt = data["pib_2026"] * data["deuda_neta_pct_2026"] / 100
for i, year in enumerate(data["anios"]):
    if i:
        gdp *= 1 + data["crecimiento_nominal_sup_2028_30"]
    primary = gdp * data["primario_pct"][i] / 100
    deficit = gdp * data["total_pct"][i] / 100
    interest = deficit - primary
    inherited = data["amortizacion_oct_interna"][i] + data["amortizacion_oct_externa"][i]
    if year == 2027:
        inherited += sum(data["tco_noviembre_2026_vence_noviembre_2027"])
    if year == 2030:
        inherited += data["tes_noviembre_2026_vence_2030"]
    rollover = schedule[year]
    funding = deficit + inherited + rollover
    net_debt += deficit
    for name, currency, tenor, share, rate in tranches:
        proceeds = funding * share
        schedule[year + tenor] += proceeds
        issuance.append(dict(anio=year, instrumento=name, moneda=currency,
                             plazo_anios=tenor, monto_equivalente_COP=proceeds,
                             tasa_pct=rate, costo_anual_equivalente_COP=proceeds*rate/100))
    assert isclose(funding - inherited - rollover, primary + interest)
    annual.append(dict(anio=year, PIB=gdp, deficit_primario=primary,
                       intereses_fiscales=interest, deficit_total=deficit,
                       vence_heredada=inherited, vence_emitida_desde_2027=rollover,
                       financiamiento=funding, financiamiento_pct_PIB=100*funding/gdp,
                       deuda_neta_sin_ajustes_saldo_flujo_pct=100*net_debt/gdp))
assert isclose(sum(r["monto_equivalente_COP"] for r in issuance), sum(schedule.values()))
for filename, rows in [("financiamiento_anual.csv", annual), ("colocaciones.csv", issuance)]:
    with (folder / filename).open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0])
        writer.writeheader()
        for row in rows:
            writer.writerow({k: round(v, 6) if isinstance(v, float) else v for k,v in row.items()})
