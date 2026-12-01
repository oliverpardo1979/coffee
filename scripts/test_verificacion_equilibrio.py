"""Regressions for the quarter linkage and the stopping criteria of the primary-balance solver."""
import unittest
from dataclasses import fields, replace

import numpy as np

from programa_fiscal_2027 import preparar
from coffee_primary_balance import ProgramaFiscal, comprobar_extension
from news_path import solve


class VerificacionEquilibrio(unittest.TestCase):
    def test_ultimo_paso_de_newton_se_evalua(self):
        class Lineal:
            names = level_coordinates = ("x",)

            def residual(self, lag, actual, lead):
                return (actual-.125).T

        x,pasos = solve(Lineal(),np.eye(1),np.zeros((1,1)),np.zeros(1),max_iter=1)
        np.testing.assert_allclose(x,.125)
        self.assertEqual(pasos[-1]["max_scaled_residual"],0.)

    def test_ventana_estable_requiere_continuacion_admisible(self):
        controles = dict(formacion_localmente_concava=True,residuo_estacionario_terminal=.00146)
        resultado = comprobar_extension(7.51e-8,1e-5,controles)
        self.assertTrue(resultado["estable_en_ventana"])
        self.assertFalse(resultado["cola_estacionaria"])
        self.assertFalse(resultado["ventana_verificada"])
        controles["residuo_estacionario_terminal"] = 1e-10
        self.assertTrue(comprobar_extension(7.51e-8,1e-5,controles)["ventana_verificada"])

    def test_dos_trimestres_por_la_entrada_ordinaria(self):
        m,e,p,_ = preparar(2)
        _,_,controles = m.resolver(e,p,2)
        self.assertLess(max(controles["residuos_por_ecuacion"].values()),1e-8)
        self.assertLess(max(controles["identidades"].values()),1e-8)
        self.assertTrue(controles["formacion_localmente_concava"])
        self.assertGreater(controles["residuo_estacionario_terminal"],1e-6)

    def test_rebaja_financiada_segun_deuda_heredada(self):
        modelo, _, programa, _ = preparar(12, rebaja_iva_con_deuda_baja=True)
        final = ProgramaFiscal(**{f.name: float(getattr(programa, f.name)[-1]) for f in fields(programa)})
        d = modelo.ss.copy()
        tarifa = d["tau_vat"]
        for deuda_relativa, deficit_tendencial, espera_rebaja in (
                (.99, .10, True), (1., .10, False), (1.01, .10, False), (.99, -.10, False)):
            lag = d | {"Z": 1., "y": 1., "bgf": 0., "b": deuda_relativa * final.deuda_pib_referencia_previa}
            p = replace(final, deficit_tendencial=deficit_tendencial)
            v = modelo.derive(d, lag)
            filas = {}
            def recoger(nombre, valor, *args):
                filas[nombre] = float(valor)
            modelo.fiscal_conditions(recoger, lag, d, v, p)
            # At the reference VAT the residual is positive only if the rule calls for a reduction.
            if espera_rebaja:
                self.assertAlmostEqual(filas["primary_rule_vat"], .25*tarifa)
                self.assertAlmostEqual(filas["primary_rule_investment"], 0.)
            else:
                self.assertLessEqual(filas["primary_rule_vat"], 0.)


if __name__=="__main__":
    unittest.main()
