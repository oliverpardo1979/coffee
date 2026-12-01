"""Regression checks on dates, source coverage, annual controls and the terminal capital stocks."""
import unittest

from estimar_capital_2026t4 import CARPETA, ROOT, estimar, leer_json, observar_flujos


class Capital2026(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.resumen, cls.filas = estimar(leer_json(CARPETA / "estado_2026t4.json"))
        cls.datos = observar_flujos()

    def test_origen_y_cobertura(self):
        ancla = self.resumen["ancla_2019_t1_apertura"]
        self.assertEqual(ancla["fecha_stock"], "2019-01-01")
        self.assertAlmostEqual(ancla["privado"] / ancla["pib_real_anual_2019"], 1.764440616)
        self.assertAlmostEqual(ancla["gobierno"] / ancla["pib_real_anual_2019"], .3817598304)
        self.assertEqual([f["periodo"] for f in self.filas],
                         [f"{a}-T{q}" for a in range(2019, 2027) for q in range(1, 5)])
        self.assertEqual([f["periodo"] for f in self.filas if f["fuente_total_original"] == "proyeccion"], ["2026-T4"])
        self.assertEqual([f["periodo"] for f in self.filas if f["fuente_cuota_gobierno"] == "proyeccion"], ["2026-T3", "2026-T4"])

    def test_totales_observados_y_reparto(self):
        for a in range(2019, 2027):
            anuales = [f for f in self.filas if f["periodo"].startswith(str(a))]
            for f in anuales:
                self.assertAlmostEqual(f["inversion_privada"] + f["inversion_gobierno"], f["total_sa_conciliado"])
                t = tuple(map(int, f["periodo"].split("-T")))
                if t <= (2026, 2):
                    d = self.datos[t]
                    self.assertAlmostEqual(f["gobierno_original"],
                                           d["fbcf_nom_cntsi_s13"] / d["fbcf_nom_cntsi_s1"] * d["fbcf_real_original"])
            self.assertAlmostEqual(sum(f["total_sa_conciliado"] for f in anuales), sum(f["fbcf_total_original"] for f in anuales))
            self.assertAlmostEqual(sum(f["inversion_gobierno"] for f in anuales), sum(f["gobierno_original"] for f in anuales))

    def test_inventario_terminal_por_cohortes(self):
        p = self.resumen["parametros"]
        decision = self.resumen["decision_inventario_publico_2019"]
        self.assertEqual((decision["estado"], decision["fraccion_productiva_del_stock_inicial"]), ("adoptada", .5))
        ini = self.resumen["ancla_2019_t1_apertura"]
        k_priv = ini["privado"] * (1-p["delta"])**32
        k_pub = ini["gobierno"] * p["phi"] * (1-p["delta_g"])**32
        i_prev = self.resumen["privada_2018t4_rezago"]
        for j, f in enumerate(self.filas):
            i = f["inversion_privada"]
            costo = i * p["zeta_I"] / 2 * (i / i_prev / p["G_trimestral"] - 1)**2
            k_priv += (i - costo) * (1-p["delta"])**(31-j)
            k_pub += p["phi"] * f["inversion_gobierno"] * (1-p["delta_g"])**(31-j)
            i_prev = i
        fin = self.resumen["saldos_t4"]
        self.assertAlmostEqual(k_priv, fin["capital_privado_coffee"])
        self.assertAlmostEqual(k_pub, fin["capital_publico_coffee"])
        self.assertAlmostEqual(fin["capital_publico_inicial_completo"] - k_pub,
                               ini["gobierno"] * (1-p["phi"]) * (1-p["delta_g"])**32)
        self.assertLess(k_priv, fin["inventario_privado"])

    def test_danos_en_t3_y_unidades(self):
        r = self.resumen
        cierre = leer_json(CARPETA / "estado_2026t4.json")["capital_estimado_2026t4"]
        self.assertEqual(cierre["decisiones_medicion"], r["decisiones_medicion"])
        self.assertFalse(cierre["decisiones_medicion"]["sismo_2026t3"]["baja_extraordinaria_en_referencia"])
        self.assertEqual(cierre["decisiones_medicion"]["sismo_2026t3"]["uso_de_la_baja_parcial"], "sensibilidad")
        d = self.datos[2026, 3]
        deflactor = d["fbcf_nom_original"] / d["fbcf_real_original"]
        for k in ("capital_privado_coffee", "capital_publico_coffee"):
            self.assertAlmostEqual(cierre["saldos_t4"][k], self.filas[-1][k])
            razon = cierre["razones_valor_reposicion_sobre_pib_nominal_trimestral_coffee"][k]
            self.assertAlmostEqual(razon * r["pib_nominal_coffee_trimestral_2026t4"] / deflactor,
                                   self.filas[-1][k])
        sismo = r["sensibilidad_danos_sismo"]
        self.assertAlmostEqual(r["saldos_t4"]["capital_privado_coffee"] - sismo["privado_coffee_t4"],
                               20.0875 / deflactor * .989)
        self.assertAlmostEqual(r["saldos_t4"]["capital_publico_coffee"] - sismo["publico_coffee_t4"],
                               (10.7860309 + .1250252 + .560701) / deflactor * .975 * .5)
        for k, v in r["saldos_t4"].items():
            self.assertAlmostEqual(r["pct_pib_real_anual"][k] * r["pib_real_anual_2026"] / 100, v)

    def test_escala_carf_precios_y_valor_de_reposicion(self):
        n = leer_json(CARPETA / "estimacion_escala_capital.json")
        cal = leer_json(ROOT / "outputs/steady_state_g26_r31/solution.json")
        self.assertEqual(n["referencia_de_precios_adoptada"], "promedio_2017_2019")
        self.assertEqual(n["referencia_de_precios_sensibilidad"], "solo_2019")
        cierre = leer_json(CARPETA / "estado_2026t4.json")
        central = n["opciones"][n["referencia_de_precios_adoptada"]]["candidatos_estado_t4"]
        self.assertEqual(set(central), {"k", "kg", "I", "y", "pd", "pf"})
        heredados = cierre["estado_inicial_parcial"]
        self.assertEqual({k: heredados[k] for k in central}, central)
        trimestres = list(n["pib_real_sa_y_tendencia_billones_de_2015"].values())
        self.assertAlmostEqual(sum(t["tendencia_distribuida"] for t in trimestres), 1039.003)
        self.assertLess(trimestres[-1]["brecha_volumen_pct"], 0)
        self.assertGreater(n["brecha_volumen_anual_pct"], 0)
        self.assertEqual(n["ipc_oct_nov_dic"][0], 161.32)
        self.assertAlmostEqual(n["ipc_oct_nov_dic"][2] / 152.27, 1.071)
        r = self.resumen
        estados = []
        for o in n["opciones"].values():
            estados.append(o["candidatos_estado_t4"])
            e = estados[-1]
            for bien, esperado in (("c", 1.0), ("I", o["pI"])):
                w = cal["parameters"][f"omega_{bien}"]
                z = 1 - cal["parameters"][f"theta_{bien}"]
                self.assertAlmostEqual((w*o["pdF"]**z + (1-w)*o["pfF"]**z)**(1/z), esperado)
            for nombre, precio, stock in (("k", o["pI"], r["saldos_t4"]["capital_privado_coffee"]),
                                          ("kg", o["pdF"], r["saldos_t4"]["capital_publico_coffee"]),
                                          ("I", o["pI"], r["inversion_cierre"]["inversion_privada"])):
                valor = e[nombre]*precio/e["y"]*n["pib_nominal_sa_antes_de_selectivo_billones"]
                self.assertAlmostEqual(valor, stock*r["deflactor_inversion_t3_heredado_en_t4"])
        self.assertEqual(estados[0]["y"], estados[1]["y"])
        self.assertNotEqual(estados[0]["k"], estados[1]["k"])
        # Verify the inherited quantities at their purchase prices directly against the volume estimates.
        pd_comprador = (1+heredados["tau_vat"])*heredados["pd"]
        pf_comprador = (1+heredados["tau_vat"])*heredados["pf"]
        w = cal["parameters"]["omega_I"]
        z = 1-cal["parameters"]["theta_I"]
        precio_inversion = (w*pd_comprador**z + (1-w)*pf_comprador**z)**(1/z)
        a_pesos_de_2015 = (n["pib_nominal_sa_antes_de_selectivo_billones"]
                           / heredados["y"] / r["deflactor_inversion_t3_heredado_en_t4"])
        self.assertAlmostEqual(heredados["k"] * precio_inversion * a_pesos_de_2015, r["saldos_t4"]["capital_privado_coffee"])
        self.assertAlmostEqual(heredados["kg"] * pd_comprador * a_pesos_de_2015, r["saldos_t4"]["capital_publico_coffee"])


if __name__ == "__main__":
    unittest.main()
