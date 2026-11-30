"""Regression checks for the fiscal target and the period of the inherited balance."""
import unittest
import sys
from decimal import Decimal
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "replication"))
from regla_fiscal_48 import deficit_objetivo
from preparar_cierre_coffee_original import preparar_cierre
from repartir_ajuste_2027 import equivalencia_deuda


class ReglaFiscalTest(unittest.TestCase):
    def test_efecto_de_cada_coeficiente(self):
        # Numbers here are test fixtures, independent of Colombia's calibration.
        estado = dict(deficit_tendencial=.03, deficit_previo=.08, pib_relativo=1.02,
                      deuda_pib_previa_relativa=1.04, precio_petroleo_cop_previo_relativo=.99)
        ceros = dict(rho_D=0, rho_PIB=0, rho_B=0, rho_oil=0)
        self.assertAlmostEqual(deficit_objetivo(**estado, **ceros), .03)
        for nombre, valor in {"rho_D": .08, "rho_PIB": .01, "rho_B": -.01, "rho_oil": .04}.items():
            with self.subTest(coeficiente=nombre):
                self.assertAlmostEqual(deficit_objetivo(**estado, **(ceros | {nombre: 1})), valor)

    def test_rezago_trimestral_para_ambos_agregados(self):
        cierre = preparar_cierre()
        terminos = cierre["insumos_regla_48"]["terminos_afines_si_se_utilizan_referencias_GNC_sin_ajuste_estacional"]
        for agregado, deficit_trimestral in {"DP": .0826091296, "DT": .1167402194}.items():
            with self.subTest(agregado=agregado):
                termino = terminos[agregado]
                self.assertAlmostEqual(termino["constante"] + termino["coeficiente_de_rho_D"], deficit_trimestral)

    def test_agregado_elegido_para_colombia(self):
        cierre = preparar_cierre()
        colombia = cierre["insumos_regla_48"]["aplicacion_colombia"]
        trimestre = cierre["gnc_trimestre_estimado_sin_desestacionalizar"]
        self.assertEqual(colombia["agregado"], "DP")
        self.assertEqual(colombia["serie_balance_historico_pct_pib_trimestral"], "balance_primario_pct_pib_trimestral")
        self.assertAlmostEqual(colombia["deficit_previo_referencia_gnc_sin_desestacionalizar_sobre_pib_t4"],
                               -trimestre["balance_primario_pct_pib_t4"] / 100)

    def test_conversion_de_la_pendiente_legal_al_regresor_de_coffee(self):
        c = equivalencia_deuda(Decimal("60.2"), Decimal("0.575"))
        self.assertAlmostEqual(c["aporte_trimestral_pp_pib_anual"] * 4, 0.10)
        self.assertAlmostEqual(c["rho_B_equivalente_directo_condicional"], 0.0575)
        # El mismo déficit previo en ambas evaluaciones aísla el efecto directo de la deuda.
        estado = dict(deficit_tendencial=.007, deficit_previo=.03, pib_relativo=1.,
                      precio_petroleo_cop_previo_relativo=1., rho_D=.6, rho_PIB=0.,
                      rho_B=c["rho_B_equivalente_directo_condicional"], rho_oil=0.)
        base = deficit_objetivo(**estado, deuda_pib_previa_relativa=1.)
        con_mas_deuda = deficit_objetivo(**estado, deuda_pib_previa_relativa=1. + .01 / .575)
        diferencia_pp = 100 * (con_mas_deuda - base)
        self.assertAlmostEqual(diferencia_pp, -0.10)
        self.assertAlmostEqual(diferencia_pp * c["peso_pib_de_cada_trimestre"], -0.025)


if __name__ == "__main__":
    unittest.main()
