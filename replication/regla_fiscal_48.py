"""COFFEE equation (48) and the investment-then-VAT policy for Colombia."""
from dataclasses import dataclass
from functools import lru_cache
from json import loads
from math import isclose, isfinite
from numbers import Integral
from pathlib import Path


COEFICIENTES_ADOPTADOS_COLOMBIA = {"rho_D": 0.20}  # Persistencia trimestral.
ELASTICIDAD_RECAUDO_NO_PETROLERO_PIB_COLOMBIA = 1.0
TRASLADO_RECAUDO_CICLICO_A_META_PRIMARIA_COLOMBIA = 1.0  # Pesos de mejora por peso de recaudo.
PISO_INVERSION_PUBLICA_COLOMBIA = 0.0  # Fracción del PIB nominal del trimestre.
PRIMER_TRIMESTRE_IVA_COLOMBIA = (2027, 1)
REZAGO_IVA_COLOMBIA = 0
TOPE_IVA_COLOMBIA = None
VELOCIDAD_RETORNO_IVA_COLOMBIA = .25  # Fracción trimestral de la distancia a la tarifa de referencia.


@lru_cache(maxsize=1)
def tarifa_iva_estacionaria_colombia():
    archivo = Path(__file__).resolve().parents[1] / "outputs/steady_state_g26_r31/solution.json"
    return loads(archivo.read_text(encoding="utf-8"))["state"]["tau_vat"]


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


def meta_balance_primario_con_recaudo_ciclico(balance_sin_ciclo, *, recaudo_ciclico):
    """Meta en pesos, positiva para superávit. El recaudo cíclico es adicional al de referencia."""
    if not all(isfinite(v) for v in (balance_sin_ciclo, recaudo_ciclico)):
        raise ValueError("Se requieren un balance y un cambio de recaudo finitos.")
    return balance_sin_ciclo + TRASLADO_RECAUDO_CICLICO_A_META_PRIMARIA_COLOMBIA * recaudo_ciclico


def rho_pib_por_traslado_en_pesos(*, deficit_referencia_sobre_pib, recaudo_contemporaneo_sobre_pib):
    """Pendiente local de la ecuación 48 alrededor de una brecha de PIB cero.

    Las participaciones usan el PIB nominal de referencia. Se mantienen fijos los
    precios, el gasto y otros ingresos en pesos, y la base de las cuotas rezagadas.
    Dividir el déficit en pesos por el PIB corriente aporta el término de déficit de referencia.
    """
    if not all(isfinite(v) for v in (deficit_referencia_sobre_pib, recaudo_contemporaneo_sobre_pib)):
        raise ValueError("Se requieren participaciones finitas del déficit y del recaudo.")
    respuesta_recaudo = ELASTICIDAD_RECAUDO_NO_PETROLERO_PIB_COLOMBIA * recaudo_contemporaneo_sobre_pib
    return deficit_referencia_sobre_pib + TRASLADO_RECAUDO_CICLICO_A_META_PRIMARIA_COLOMBIA * respuesta_recaudo


def deficit_objetivo_colombia(*, deficit_tendencial, rho_PIB=None, recaudo_contemporaneo_sobre_pib=None,
                              **parametros):
    """Usa un coeficiente de PIB explícito o lo deriva del recaudo de referencia."""
    if (rho_PIB is None) == (recaudo_contemporaneo_sobre_pib is None):
        raise ValueError("Indique el coeficiente de PIB o el peso del recaudo contemporáneo, uno de los dos.")
    if rho_PIB is None:
        rho_PIB = rho_pib_por_traslado_en_pesos(deficit_referencia_sobre_pib=deficit_tendencial,
                                                recaudo_contemporaneo_sobre_pib=recaudo_contemporaneo_sobre_pib)
    return deficit_objetivo(deficit_tendencial=deficit_tendencial, rho_PIB=rho_PIB,
                            **(COEFICIENTES_ADOPTADOS_COLOMBIA | parametros))


def recaudo_no_petrolero_con_brecha(recaudo_de_referencia, *, pib_relativo):
    """Calibración del recaudo de un bloque tributario con precios y tarifas fijos.

    pib_relativo es el PIB dividido por su tendencia en el período al que responde
    ese tributo. El resultado tiene las mismas unidades que el recaudo de referencia.
    """
    if not isfinite(pib_relativo) or pib_relativo <= 0 or not isfinite(recaudo_de_referencia):
        raise ValueError("Se requieren un PIB relativo positivo y valores finitos.")
    return recaudo_de_referencia * pib_relativo ** ELASTICIDAD_RECAUDO_NO_PETROLERO_PIB_COLOMBIA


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
        deficit_programado = self.deficit_programado_sin_recaudo_iva - tarifa * self.base_iva
        ajuste_necesario = max(0., deficit_programado - self.meta_deficit)
        recorte = min(ajuste_necesario, self.inversion_programada - self.inversion_no_aplazable)
        return self._balance_con_recorte(tarifa, recorte)

    def _balance_con_recorte(self, tarifa, recorte):
        recaudo = tarifa * self.base_iva
        deficit = self.deficit_programado_sin_recaudo_iva - recaudo - recorte
        faltante = max(0., deficit - self.meta_deficit)
        return {
            "tarifa_iva_vigente": tarifa,
            "recaudo_iva_sobre_pib": recaudo,
            "recorte_inversion_sobre_pib": recorte,
            "inversion_ejecutada_sobre_pib": self.inversion_programada - recorte,
            "deficit_primario_efectivo": deficit,
            "faltante_frente_a_meta": 0. if isclose(faltante, 0., abs_tol=1e-12) else faltante,
        }


def aplicar_inversion_luego_iva(actual, previsto_para_vigencia=None, *, tarifas_iva_ya_aprobadas,
                                rezago_iva_trimestres=REZAGO_IVA_COLOMBIA, tarifa_iva_maxima=TOPE_IVA_COLOMBIA):
    """Aplaza inversión y, si persiste un faltante, calcula la tarifa efectiva.

    Con rezago cero se recibe la tarifa heredada y se usa la base realizada en t.
    Con rezago L positivo se reciben las L tarifas aprobadas para t hasta t+L-1
    y el presupuesto previsto en t para t+L. Un tope de None deja la tarifa sin límite.
    """
    aprobadas = tuple(tarifas_iva_ya_aprobadas)
    if isinstance(rezago_iva_trimestres, bool) or not isinstance(rezago_iva_trimestres, Integral):
        raise ValueError("El rezago del IVA se expresa en trimestres enteros.")
    if rezago_iva_trimestres < 0 or len(aprobadas) != max(1, rezago_iva_trimestres):
        raise ValueError("Se requiere la tarifa heredada con rezago cero o una tarifa por trimestre de rezago.")
    if rezago_iva_trimestres and previsto_para_vigencia is None:
        raise ValueError("Un rezago positivo requiere el presupuesto previsto para la entrada en vigor.")
    if tarifa_iva_maxima is not None and (not isfinite(tarifa_iva_maxima) or tarifa_iva_maxima < 0):
        raise ValueError("El tope debe ser finito y no negativo, o None para IVA sin tope.")
    limite = float("inf") if tarifa_iva_maxima is None else tarifa_iva_maxima
    if not all(isfinite(t) and 0 <= t <= limite for t in aprobadas):
        raise ValueError("Las tarifas de IVA deben estar entre cero y el tope efectivo.")

    resultado = actual.con_tarifa_vigente(aprobadas[0])
    ultima = aprobadas[-1]
    para_vigencia = ultima
    vigencia = previsto_para_vigencia if rezago_iva_trimestres else actual
    if resultado["faltante_frente_a_meta"] > 0 and ultima < limite and vigencia.base_iva > 0:
        balance = vigencia.con_tarifa_vigente(ultima) if rezago_iva_trimestres else resultado
        para_vigencia = min(limite, ultima + balance["faltante_frente_a_meta"] / vigencia.base_iva)
        if rezago_iva_trimestres == 0:
            resultado = actual._balance_con_recorte(para_vigencia, resultado["recorte_inversion_sobre_pib"])
    resultado["tarifa_iva_programada_para_t_mas_L"] = para_vigencia
    resultado["tarifas_iva_para_siguiente_trimestre"] = aprobadas[1:] + (para_vigencia,)
    return resultado


def aplicar_ajuste_colombia(presupuesto, *, anio, trimestre, tarifa_iva_heredada, tarifa_iva_referencia=None,
                           velocidad_retorno_iva=VELOCIDAD_RETORNO_IVA_COLOMBIA):
    """Tras reponer la inversión, el margen primario financia la rebaja gradual del IVA."""
    if (any(isinstance(v, bool) or not isinstance(v, Integral) for v in (anio, trimestre))
            or not 1 <= trimestre <= 4):
        raise ValueError("Se requieren el año y un trimestre entero entre 1 y 4.")
    if (anio, trimestre) < PRIMER_TRIMESTRE_IVA_COLOMBIA:
        raise ValueError("El ajuste colombiano comienza en 2027-T1.")
    if presupuesto.inversion_no_aplazable != PISO_INVERSION_PUBLICA_COLOMBIA:
        raise ValueError("El escenario colombiano requiere piso cero para la inversión.")
    if not isfinite(velocidad_retorno_iva) or not 0 <= velocidad_retorno_iva <= 1:
        raise ValueError("La velocidad de retorno del IVA debe estar entre cero y uno.")
    referencia = tarifa_iva_estacionaria_colombia() if tarifa_iva_referencia is None else tarifa_iva_referencia
    if not isfinite(referencia) or referencia < 0:
        raise ValueError("La tarifa efectiva de referencia debe ser finita y no negativa.")
    resultado = aplicar_inversion_luego_iva(presupuesto, tarifas_iva_ya_aprobadas=(tarifa_iva_heredada,))
    deficit_con_programa = presupuesto.deficit_programado_sin_recaudo_iva - tarifa_iva_heredada*presupuesto.base_iva
    margen = presupuesto.meta_deficit - deficit_con_programa
    gradual = velocidad_retorno_iva * max(0., tarifa_iva_heredada - referencia)
    if resultado["recorte_inversion_sobre_pib"] == 0. and margen > 0 and gradual > 0 and presupuesto.base_iva > 0:
        tarifa = tarifa_iva_heredada - min(gradual, margen / presupuesto.base_iva)
        resultado = presupuesto._balance_con_recorte(tarifa, 0.)
        resultado["tarifa_iva_programada_para_t_mas_L"] = tarifa
        resultado["tarifas_iva_para_siguiente_trimestre"] = (tarifa,)
    return resultado


def aplicar_meta_exacta(presupuesto, tarifa_heredada, *, permitir_rebaja_iva=False):
    """Close the primary balance exactly, holding other prices and tax bases at candidate values."""
    if not isfinite(tarifa_heredada) or tarifa_heredada < 0 or presupuesto.base_iva <= 0:
        raise ValueError("La regla de igualdad requiere IVA heredado no negativo y base gravable positiva")
    brecha = (presupuesto.deficit_programado_sin_recaudo_iva - tarifa_heredada*presupuesto.base_iva
              - presupuesto.meta_deficit)
    disponible = presupuesto.inversion_programada - presupuesto.inversion_no_aplazable
    if not permitir_rebaja_iva:
        # A negative gap increases investment above the reference program, peso for peso.
        recorte_neto = min(brecha, disponible)
        tarifa = tarifa_heredada + (brecha-recorte_neto)/presupuesto.base_iva
        resultado = presupuesto._balance_con_recorte(tarifa, recorte_neto)
        resultado.update(recorte_inversion_sobre_pib=max(0., recorte_neto),
                         ampliacion_inversion_sobre_pib=max(0., -recorte_neto), brecha_antes_de_ajustar=brecha)
        return resultado
    recorte = min(max(brecha, 0.), disponible)
    cambio_iva = (brecha-recorte)/presupuesto.base_iva
    tarifa = max(0., tarifa_heredada+cambio_iva)
    # If setting VAT to zero still leaves a surplus, spend precisely the remainder on investment.
    ampliacion = max(0., -(tarifa_heredada+cambio_iva)*presupuesto.base_iva)
    resultado = presupuesto._balance_con_recorte(tarifa, recorte-ampliacion)
    resultado["recorte_inversion_sobre_pib"] = recorte
    resultado["ampliacion_inversion_sobre_pib"] = ampliacion
    resultado["brecha_antes_de_ajustar"] = brecha
    return resultado
