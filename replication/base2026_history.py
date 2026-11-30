"""Quarterly history and the 2026Q4 GDP estimate used to initialize COFFEE."""
import numpy as np


GDP_GROWTH_2026 = 0.02
DEBT_RATIO_2026 = 0.602
POLICY_PCT_2026Q4 = 12.25


def load_history(folder):
    observations = np.genfromtxt(folder / "historia.csv", delimiter=",", names=True)
    periods = 4 * observations["year"] + observations["quarter"] - 1
    np.testing.assert_array_equal(periods, np.arange(4 * 2025, 4 * 2026 + 3))
    real = list(observations["gdp_real_sa"])
    nominal = list(observations["gdp_nom_sa"][-3:])
    # Match the annual real forecast; carry the Q3 implicit deflator into Q4.
    real.append(sum(real[:4]) * (1 + GDP_GROWTH_2026) - sum(real[4:]))
    nominal.append(nominal[-1] * real[-1] / real[-2])
    return observations, np.array(real), np.array(nominal)
