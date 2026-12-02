"""Regressions for the quarter linkage and the stopping criteria of the primary-balance solver."""
import unittest
from dataclasses import fields, replace

import numpy as np

from programa_fiscal_2027 import preparar
from apertura_2027t1 import preparar_apertura, verificar_apertura
from coffee_primary_balance import PrimaryBalanceModel, ProgramaFiscal, comprobar_extension
from conciliar_cuentas_fiscales_t1 import cierre_gnc
from coffee_long_run_equilibrium import curvatura_precios
from news_path import solve
from regla_fiscal_48 import COEFICIENTES_ADOPTADOS_COLOMBIA
from medir_salario_por_hora_2026t4 import ipc_cierre, medir
from resolver_balance_primario import ejecutar as resolver_con_cierre
from resolver_equilibrio_largo_plazo import CARPETA, insumos
from resolver_meta_exacta import prueba_fiscal


class VerificacionEquilibrio(unittest.TestCase):
    def test_senda_con_inversion_residual_y_ventas_de_equilibrio(self):
        m, cierre, programa, _, _ = insumos()
        m.igualdad_balance = True
        e = preparar_apertura(m, cierre, programa, medir(m.s, ipc_cierre()))["estado_inicial"]
        with np.load(CARPETA/"inversion_residual/referencia.npz") as archivo:
            self.assertEqual(list(archivo["nombres"]), m.names)
            x = (archivo["niveles"] - m.base) / m.scales
            fijo = (archivo["estacionario"] - m.base) / m.scales
        series, controles = m.verificar(e, programa.hasta(len(x)), x, adelanto_terminal=fijo)
        self.assertLess(max(controles["identidades"].values()), 1e-9)
        np.testing.assert_allclose(series["balance_primario_sobre_pib"], series["meta_balance_primario_sobre_pib"],
                                   rtol=0, atol=1e-9)
        np.testing.assert_allclose(series["recaudo_iva_sobre_pib"], series["tarifa_iva"]*series["base_iva_compras_sobre_pib"],
                                   rtol=0, atol=1e-9)
        _, orden = prueba_fiscal(m, e, programa, x)
        self.assertAlmostEqual(series["tarifa_iva"][0], e["tau_vat"])
        self.assertGreater(series["inversion_publica_sobre_pib"][0], programa.inversion_programada[0])
        self.assertIsNotNone(orden["primer_aumento_iva"])
        self.assertEqual(orden["primer_aumento_iva"], orden["primer_trimestre_inversion_cero"])

    def test_apertura_y_primera_transicion(self):
        m, cierre, programa, _, _ = insumos()
        medicion = medir(m.s, ipc_cierre())
        apertura = preparar_apertura(m, cierre, programa, medicion)
        e = apertura["estado_inicial"]
        self.assertEqual(set(e), set(m.estados_heredados))
        self.assertEqual(apertura["medicion_por_estado"]["y3"]["periodo"], "2026-T1")
        self.assertEqual(e["w"], medicion["w_por_referencia"]["2017_2019"]["2026-T4"])
        with self.assertRaisesRegex(ValueError, "exactamente los rezagos"):
            preparar_apertura(m, cierre | {"co": 1.}, programa, medicion)
        with self.assertRaisesRegex(ValueError, "datos de apertura"):
            resolver_con_cierre({"estado_inicial": {"co": 1.}}, cierre=apertura)
        with self.assertRaisesRegex(ValueError, "inicia en 2027-T1"):
            resolver_con_cierre({"estado_inicial": {}}, cierre=apertura | {"periodo_inicial": "2027-T2"})
        m.igualdad_balance = True
        m.permitir_rebaja_iva = True  # Archivo del régimen histórico que permitía rebajas.
        with np.load(CARPETA/"meta_exacta/referencia.npz") as archivo:
            x = (archivo["niveles"][:2] - m.base) / m.scales
        prueba = verificar_apertura(m, e, programa, x)
        self.assertEqual(prueba["ecuaciones_en_2027t1"], m.n)
        self.assertEqual(set(prueba["rezagos_omitidos_sin_efecto"]), set(m.names) - set(e))
        # A change in January consumption must affect an equilibrium condition.
        x[0, m.index["co"]] += .01
        with self.assertRaisesRegex(ValueError, "residuo"):
            verificar_apertura(m, e, programa, x)

    def test_cuentas_del_cierre_conservan_el_balance_heredado(self):
        cierre = cierre_gnc()
        anual = cierre["proyeccion_anual_pct_pib"]
        self.assertAlmostEqual(anual["ingresos"], 16.)
        self.assertAlmostEqual(anual["gasto_primario"], 19.9)
        ajustado = cierre["estimacion_t4_ajustada_pct_pib"]
        self.assertAlmostEqual(ajustado["ingresos"], 15.851835, places=5)
        self.assertAlmostEqual(ajustado["gasto_primario"], 20.508867, places=5)
        _, estado, _, _, _ = insumos()
        self.assertAlmostEqual(ajustado["ingresos"] - ajustado["gasto_primario"], -100*estado["deficit_primario"])

    def test_la_igualdad_rechaza_holgura_en_ambos_sentidos(self):
        m = PrimaryBalanceModel(rho_PIB=.119, rho_B=.0575, rho_oil=0.)
        d = m.ss.copy()
        v = m.derive(d, d)
        inv = v["pdF"]*d["ig"]/d["y"]
        deuda = m.deuda_sobre_pib(d)
        deficit = v["dp"]/d["y"]
        for diferencia in (-.04, 0., .04):
            with self.subTest(diferencia=diferencia):
                program = ProgramaFiscal(inv, deficit+diferencia/.8, d["ipc_relativo"]*d["y"],
                                         deuda, 1./(d["ipc_relativo"]*d["Z"]), d["Pi"])
                filas = {}
                m.fiscal_conditions(lambda nombre, res, *args: filas.update({nombre:res}), d, d, v, program)
                self.assertAlmostEqual(filas["primary_balance_equality"], -diferencia)

    def test_suplemento_de_la_meta_a_brechas_constantes(self):
        m, estado, base, _, _ = insumos()
        _, _, programa_sin_suplemento, _ = preparar(len(base.deficit_tendencial))
        np.testing.assert_array_equal(base.deficit_tendencial, programa_sin_suplemento.deficit_tendencial)
        perfiles = ((.05, [5., 5., 5., 5.]), ((.0125, .025, .0375, .05), [1.25, 2.5, 3.75, 5.]))
        for perfil, esperado in perfiles:
            _, otro_estado, p, _, _ = insumos(mejora_balance_2027=perfil)
            self.assertEqual(otro_estado, estado)
            self.assertEqual(COEFICIENTES_ADOPTADOS_COLOMBIA["rho_D"], .2)
            lag = m.unpack(m.estado_inicial(estado))
            incremento = 100*(m.meta(lag, lag, base)-m.meta(lag, lag, p))
            np.testing.assert_allclose(incremento[:8], [*esperado, 3.75, 2.5, 1.25, 0.], atol=1e-12)
            np.testing.assert_array_equal(incremento[8:], 0.)

    def test_curvatura_intertemporal_con_beneficios_evaluados_directamente(self):
        theta, zeta = 5., 20.
        indice = np.linspace(.96, 1.04, 26)
        costo_precio = np.full(len(indice), .80)
        costo_precio[3] = .47
        razon_pesos = np.linspace(.94, 1.02, len(indice)-1)
        ingreso = (1-theta)**2-theta**2*costo_precio
        costo_ajuste = zeta*indice*(2*indice-1)
        prueba = curvatura_precios(ingreso, costo_ajuste, razon_pesos)
        n = prueba["trimestres_en_bloque"]
        pesos = np.r_[1., np.cumprod(razon_pesos[:n-1])]
        def beneficio(coordenadas):
            log_precio = coordenadas / np.sqrt(pesos)
            inflacion = indice[:n] * np.exp(np.diff(log_precio, prepend=0.))
            ventas_netas = np.exp((1-theta)*log_precio)-costo_precio[:n]*np.exp(-theta*log_precio)
            return pesos @ (ventas_netas - zeta/2*(inflacion-1)**2)

        paso = 5e-5
        base = paso*np.eye(n)
        hessiano = np.array([[(beneficio(i+j)-beneficio(i-j)-beneficio(-i+j)+beneficio(-i-j))/(4*paso**2)
                              for j in base] for i in base])
        self.assertAlmostEqual(np.linalg.eigvalsh(hessiano)[-1], prueba["mayor_autovalor_bloque"], places=5)
        self.assertGreater(ingreso.max(), 0.)
        self.assertLess(prueba["cota_superior"], 0.)
        ingreso[3] = 150.
        self.assertGreater(curvatura_precios(ingreso, costo_ajuste, razon_pesos)["cota_superior"], 0.)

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
