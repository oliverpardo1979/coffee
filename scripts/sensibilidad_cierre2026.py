"""Controlled sensitivity and starting-guess checks for the 2026 no-default run."""
import csv
import runpy
from pathlib import Path
from unittest.mock import patch
import warnings

import numpy as np
from scipy.sparse.linalg import MatrixRankWarning


def solve(base, history, guess):
    model = base["model"]
    return base["news_path"].solve(model, base["transition"], guess, model.pack(history),
                                   0, 0, tol=2e-10)[0]


def check(base, label, history, path):
    model = base["model"]
    initial = model.pack(history)
    residual = np.abs(base["news_path"].evaluate(
        model, base["transition"], path, initial, 0, 0)).max()
    assert residual < 2e-10
    previous = np.vstack([initial, path[:-1]])
    check = model.accounting(previous, path)
    assert max(np.abs(check[k]).max() for k in ("government_budget", "balance_of_payments")) < 1e-8
    assert min(np.min(check[k]) for k in ("H", "Hl", "C", "N")) > 0

    d = model.unpack(path)
    lag = model.unpack(previous)
    gdp_growth = 100 * (model.s["G"] * d["y"] / lag["y"] - 1)
    primary = 100 * check["primary_balance_ratio"]
    total = -100 * check["total_deficit_ratio"]
    investment = 100 * check["public_investment_expenditure"] / d["y"]
    return [dict(prueba=label, horizonte=len(path), trimestre=f"2027-T{t+1}",
                 tasa_inicial_ea_pct=100 * (history["R"]**4 - 1),
                 pib_var_trimestral_pct=gdp_growth[t], ipc_var_trimestral_pct=100 * (d["Pi"][t] - 1),
                 inversion_publica_pct_pib=investment[t], intereses_pct_pib=primary[t]-total[t],
                 balance_total_pct_pib=total[t], residuo_maximo=residual)
            for t in range(4)]


def main():
    # Reproduce the published solution with its own solver and terminal condition.
    base = runpy.run_path(str(Path(__file__).with_name("equilibrio_base2026.py")))
    model = base["model"]
    history = base["history"]
    baseline = base["path"]
    zeros = np.zeros_like(baseline)
    records = check(base, "Cierre publicado", history, baseline)
    np.testing.assert_allclose([r["inversion_publica_pct_pib"] for r in records],
                               [100*r["public_investment"] for r in base["rows"][:4]])

    def at_rate(percent):
        return dict(history, R=(1 + percent/100)**.25)

    low = at_rate(11.25)
    low_path = solve(base, low, zeros)
    records.extend(check(base, "Solo tasa inicial un punto menor", low, low_path))

    # Each intermediate solution is only a numerical guess for the next run.
    # In the last solve we pass precisely the original 2026Q4 economic state.
    guess = low_path
    for rate in (11.50, 11.75, 12.00):
        guess = solve(base, at_rate(rate), guess)
    alternate = solve(base, history, guess)
    records.extend(check(base, "Mismo cierre, segunda raiz", history, alternate))
    assert abs(model.unpack(baseline[1])["Pi"] - model.unpack(alternate[1])["Pi"]) > .04

    # Sensitivities are diagnostics, not alternative fiscal programs or forecasts.
    rate_ss = dict(history, R=model.ss["R"])
    scale = model.a["debt_over_annual_GDP"] / base["DEBT_RATIO_2026"]
    debt_ss = dict(history, b=history["b"]*scale, bgf=history["bgf"]*scale)
    for label, state in [("Solo tasa inicial de largo plazo", rate_ss),
                         ("Solo deuda inicial de largo plazo", debt_ss),
                         ("Control en senda de largo plazo", model.ss)]:
        path = solve(base, state, zeros)
        if state is model.ss:
            np.testing.assert_allclose(path, 0., atol=1e-10)
        records.extend(check(base, label, state, path))

    # Double the horizon for both branches while keeping the same economic state.
    for label, path in [("Cierre publicado", baseline), ("Mismo cierre, segunda raiz", alternate)]:
        extended = solve(base, history, np.vstack([path, zeros]))
        longer = check(base, label, history, extended)
        shorter = [r for r in records if r["prueba"] == label and r["horizonte"] == len(path)]
        for metric in ("pib_var_trimestral_pct", "ipc_var_trimestral_pct", "inversion_publica_pct_pib"):
            np.testing.assert_allclose([r[metric] for r in longer], [r[metric] for r in shorter],
                                       rtol=0, atol=1e-4)
        records.extend(longer)

    # Constrain gross investment to be strictly positive in Newton coordinates.
    # Only inadmissible values in the numerical guesses are replaced. The 2026Q4
    # economic state, fiscal target and nonlinear equations are identical.
    solver = base["news_path"]
    attempts = []
    with patch.object(solver, "positive_mask", base["default_mask"]):
        for label, seed in [("Estacionario", zeros), ("Raiz publicada", baseline),
                            ("Segunda raiz", alternate)]:
            guess = seed.copy()
            investment = guess[:, model.index["ig"]]
            investment[investment <= -1.] = -.75  # 25% of steady investment as starting guess
            try:
                with warnings.catch_warnings():
                    warnings.simplefilter("ignore", MatrixRankWarning)
                    path = solve(base, history, guess)
            except solver.PathFailure as err:
                attempts.append(dict(semilla=label, resultado=str(err), iteraciones=len(err.logs),
                                     residuo_maximo=err.logs[-1]["max_scaled_residual"]))
            else:
                audited = check(base, "Inversion positiva desde " + label, history, path)
                records.extend(audited)
                attempts.append(dict(semilla=label, resultado="Convergencia", iteraciones="",
                                     residuo_maximo=audited[0]["residuo_maximo"]))
    with (base["output"] / "factibilidad_cierre.csv").open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=attempts[0])
        writer.writeheader()
        writer.writerows(attempts)

    with (base["output"] / "sensibilidad_cierre.csv").open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=records[0])
        writer.writeheader()
        writer.writerows(records)


if __name__ == "__main__":
    main()
