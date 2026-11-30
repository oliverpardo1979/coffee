"""COFFEE, equation (48), printed page 17 of Borradores de Economía 1324."""


def terminos_heredados(deficit_tendencial, deficit_previo):
    """Intercept and loading on rho_D, in GDP shares, before the three gap terms."""
    return deficit_tendencial, deficit_previo - deficit_tendencial


def deficit_objetivo(*, deficit_tendencial, deficit_previo, pib_relativo,
                     deuda_pib_previa_relativa, precio_petroleo_cop_previo_relativo,
                     rho_D, rho_PIB, rho_B, rho_oil):
    """Return DD_t/PIB_t (a deficit is positive).

    Deficits are fractions of contemporaneous GDP. Each relative variable is a
    level divided by its own trend reference, so it equals one on trend. GDP is
    contemporaneous. The debt/GDP ratio and oil price in domestic currency
    are dated t-1. The four coefficients and the fiscal aggregate are external
    inputs. Use the same aggregate for the trend, the lag and the outcome.
    """
    referencia, brecha_deficit = terminos_heredados(deficit_tendencial, deficit_previo)
    return (referencia + rho_D * brecha_deficit
            - rho_PIB * (pib_relativo - 1)
            - rho_B * (deuda_pib_previa_relativa - 1)
            - rho_oil * (precio_petroleo_cop_previo_relativo - 1))
