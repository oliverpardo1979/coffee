"""COFFEE equation (48) and the investment-then-VAT policy for Colombia."""
from dataclasses import dataclass
from math import isclose, isfinite
from numbers import Integral


PISO_INVERSION_PUBLICA_COLOMBIA = 0.0  # Fracción del PIB nominal del trimestre.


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


@dataclass(frozen=True)
class PresupuestoPrimarioTrimestral:
    """Flujos y base de IVA en fracciones del mismo PIB nominal trimestral.

    El déficit programado incluye la inversión programada y todos los ingresos
    excepto el IVA. Precios, base y PIB corresponden al equilibrio candidato.
    """
    meta_deficit: float
    deficit_programado_sin_recaudo_iva: float
    inversion_programada: float
    inversion_no_aplazable: float
    base_iva: float

    @classmethod
    def para_colombia(cls, *, meta_deficit, deficit_programado_sin_recaudo_iva, inversion_programada, base_iva):
        """Presupuesto del escenario colombiano, con piso cero para la inversión bruta."""
        return cls(meta_deficit=meta_deficit, deficit_programado_sin_recaudo_iva=deficit_programado_sin_recaudo_iva,
                   inversion_programada=inversion_programada, inversion_no_aplazable=PISO_INVERSION_PUBLICA_COLOMBIA,
                   base_iva=base_iva)

    def __post_init__(self):
        if not all(isfinite(v) for v in (self.meta_deficit, self.deficit_programado_sin_recaudo_iva,
                                         self.inversion_programada, self.inversion_no_aplazable, self.base_iva)):
            raise ValueError("El presupuesto requiere valores finitos.")
        if not 0 <= self.inversion_no_aplazable <= self.inversion_programada or self.base_iva < 0:
            raise ValueError("Revise la inversión programada, su piso y la base de IVA.")

    def con_tarifa_vigente(self, tarifa):
        if not isfinite(tarifa) or tarifa < 0:
            raise ValueError("La tarifa efectiva del IVA debe ser finita y no negativa.")
        recaudo = tarifa * self.base_iva
        deficit_programado = self.deficit_programado_sin_recaudo_iva - recaudo
        ajuste_necesario = max(0., deficit_programado - self.meta_deficit)
        recorte = min(ajuste_necesario, self.inversion_programada - self.inversion_no_aplazable)
        faltante = ajuste_necesario - recorte
        return {
            "tarifa_iva_vigente": tarifa,
            "recaudo_iva_sobre_pib": recaudo,
            "recorte_inversion_sobre_pib": recorte,
            "inversion_ejecutada_sobre_pib": self.inversion_programada - recorte,
            "deficit_primario_efectivo": deficit_programado - recorte,
            "faltante_frente_a_meta": 0. if isclose(faltante, 0., abs_tol=1e-12) else faltante,
        }


def aplicar_inversion_luego_iva(actual, previsto_para_vigencia, *, tarifas_iva_ya_aprobadas,
                                rezago_iva_trimestres, tarifa_iva_maxima):
    """Evalúa un trimestre del ajuste, dado un presupuesto actual y uno previsto en t para t+L.

    Las L tarifas ya aprobadas cubren t hasta t+L-1. La última es la referencia
    para t+L. La decisión de hoy se incorpora al calendario del próximo trimestre.
    """
    aprobadas = tuple(tarifas_iva_ya_aprobadas)
    if isinstance(rezago_iva_trimestres, bool) or not isinstance(rezago_iva_trimestres, Integral):
        raise ValueError("El rezago del IVA se expresa en trimestres enteros.")
    if rezago_iva_trimestres < 1 or len(aprobadas) != rezago_iva_trimestres:
        raise ValueError("Se requiere una tarifa vigente o ya aprobada por cada trimestre del rezago positivo.")
    if not isfinite(tarifa_iva_maxima) or not all(isfinite(t) and 0 <= t <= tarifa_iva_maxima for t in aprobadas):
        raise ValueError("Las tarifas de IVA deben estar entre cero y el tope efectivo.")

    resultado = actual.con_tarifa_vigente(aprobadas[0])
    ultima = aprobadas[-1]
    para_vigencia = ultima
    if (resultado["faltante_frente_a_meta"] > 0 and ultima < tarifa_iva_maxima
            and previsto_para_vigencia.base_iva > 0):
        previsto = previsto_para_vigencia.con_tarifa_vigente(ultima)
        aumento_necesario = previsto["faltante_frente_a_meta"] / previsto_para_vigencia.base_iva
        para_vigencia = min(tarifa_iva_maxima, ultima + aumento_necesario)
    resultado["tarifa_iva_programada_para_t_mas_L"] = para_vigencia
    resultado["tarifas_iva_para_siguiente_trimestre"] = aprobadas[1:] + (para_vigencia,)
    return resultado
