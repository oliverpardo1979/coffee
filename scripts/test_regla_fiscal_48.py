"""Regression checks for the fiscal target and the period of the inherited balance."""
import unittest
import sys
from decimal import Decimal
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "replication"))
from regla_fiscal_48 import (PresupuestoPrimarioTrimestral, aplicar_ajuste_colombia,
                              aplicar_inversion_luego_iva, aplicar_meta_exacta, deficit_objetivo, deficit_objetivo_colombia,
                              meta_balance_primario_con_recaudo_ciclico, recaudo_no_petrolero_con_brecha)
from preparar_cierre_coffee_original import preparar_cierre
from repartir_ajuste_2027 import equivalencia_deuda, referencia_respuesta_pib_2027


class ReglaFiscalTest(unittest.TestCase):
    def test_igualdad_y_orden_de_instrumentos_a_ambos_lados_de_la_meta(self):
        # Planned investment .03, VAT .05, base .5, deficit target .02.
        for brecha, inversion, iva in ((0., .03, .05), (.01, .02, .05), (.03, 0., .05),
                                       (.04, 0., .07), (-.01, .03, .03), (-.025, .03, 0.),
                                       (-.035, .04, 0.)):
            with self.subTest(brecha=brecha):
                p = PresupuestoPrimarioTrimestral.para_colombia(meta_deficit=.02, inversion_programada=.03,
                        base_iva=.5, deficit_programado_sin_recaudo_iva=.02+.05*.5+brecha)
                r = aplicar_meta_exacta(p, .05, permitir_rebaja_iva=True)
                self.assertAlmostEqual(r["deficit_primario_efectivo"], p.meta_deficit)
                self.assertAlmostEqual(r["inversion_ejecutada_sobre_pib"], inversion)
                self.assertAlmostEqual(r["tarifa_iva_vigente"], iva)

    def test_programa_como_referencia_con_iva_heredado(self):
        # The underlying deficit excludes the plan here; changing a benchmark cannot change policy.
        for plan in (.01, .03, .07):
            for gasto_neto, inversion, tarifa in ((-.015, .06, .05), (.025, .02, .05),
                                                   (.045, 0., .05), (.055, 0., .07)):
                with self.subTest(plan=plan, gasto_neto=gasto_neto):
                    p = PresupuestoPrimarioTrimestral.para_colombia(meta_deficit=.02, inversion_programada=plan,
                               base_iva=.5, deficit_programado_sin_recaudo_iva=gasto_neto+plan)
                    r = aplicar_meta_exacta(p, .05)
                    self.assertAlmostEqual(r["inversion_ejecutada_sobre_pib"], inversion)
                    self.assertAlmostEqual(r["tarifa_iva_vigente"], tarifa)
                    self.assertAlmostEqual(r["deficit_primario_efectivo"], .02)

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
        instrumentos = colombia["instrumentos_de_ajuste"]
        self.assertEqual(instrumentos["orden"], ["inversion_publica_aplazable", "tarifa_efectiva_iva"])
        self.assertEqual(instrumentos["piso_inversion_publica_sobre_pib_trimestral"], 0)
        self.assertIsNone(instrumentos["inversion_programada_sobre_pib_por_trimestre"])
        self.assertEqual(instrumentos["rezago_iva_trimestres"], 0)
        self.assertEqual(instrumentos["primer_trimestre_respuesta_iva"], "2027-T1")
        self.assertEqual(instrumentos["primer_trimestre_respuesta_iva"], cierre["primer_trimestre_a_resolver"])
        self.assertTrue(instrumentos["iva_sin_tope"])
        self.assertIsNone(instrumentos["tarifa_iva_efectiva_maxima"])
        self.assertEqual(instrumentos["tarifa_iva_efectiva_heredada_de_2026t4"], .0571)
        self.assertAlmostEqual(colombia["deficit_primario_heredado_ec48_sobre_pib_t4"], .04657032)
        deuda = cierre["deuda_y_activos_gnc_estimados_2026t4"]
        saldos = deuda["saldos_billones_cop"]
        self.assertAlmostEqual(saldos["interna_bruta"] + saldos["externa_bruta"] - saldos["activos_totales"], saldos["neta"])
        self.assertAlmostEqual(deuda["porcentajes_pib_anual"]["neta"], 60.2)
        self.assertAlmostEqual(cierre["insumos_regla_48"]["deuda_bruta_sobre_pib_trimestral_original_sin_selectivo"],
                               saldos["bruta_total"] / deuda["razones_para_coffee"]["pib_trimestral_antes_de_impuesto_selectivo_billones_cop"])
        e = cierre["estado_inicial"]
        self.assertAlmostEqual(cierre["insumos_regla_48"]["deuda_interna_mas_externa_t4_sobre_pib_en_unidades_del_modelo"],
                               (e["b"] + e["Z"]*e["bgf"])/e["y"])

    def test_posicion_externa_y_tasa_heredada_tienen_signo_y_plazo_del_modelo(self):
        cierre = preparar_cierre()
        externa = cierre["posicion_y_costo_externos_estimados_2026t4"]
        unidades = externa["unidades_modelo"]
        self.assertTrue(externa["decisiones"]["incluir_empresas_publicas_primera_corrida"])
        self.assertAlmostEqual(externa["neto_privado_aproximado_millones_usd"], -8674.000526, places=5)
        self.assertAlmostEqual(unidades["z_bgf_menos_bf_sobre_y"],
                               unidades["z_bgf_sobre_y"] - unidades["z_bf_sobre_y"])
        self.assertEqual(externa["interes_adoptado_pago_2027t1_pct"], 1.54)
        self.assertEqual(externa["rf_bruto_trimestral_heredado_para_pagos_2027t1"], 1.0154)
        self.assertEqual(cierre["estado_inicial_parcial"]["Rf"], 1.0154)
        self.assertEqual(cierre["estado_inicial_parcial"]["tau_vat"], .0571)
        self.assertAlmostEqual(cierre["estado_inicial_parcial"]["deficit_primario"], .04657032)
        self.assertAlmostEqual(cierre["estado_inicial_parcial"]["R"]**4, 1.1225)

    def test_persistencia_trimestral_adoptada_en_colombia(self):
        insumos = preparar_cierre()["insumos_regla_48"]
        adoptados = insumos["aplicacion_colombia"]["coeficientes_adoptados"]
        self.assertEqual(adoptados["rho_D"], .20)
        self.assertIsNone(insumos["coeficientes_de_los_autores"]["rho_D"])
        calibracion = equivalencia_deuda(Decimal("60.2"), Decimal("0.575"))
        self.assertEqual(calibracion["coeficientes_adoptados_colombia"], adoptados)
        self.assertNotIn("rho_D", calibracion["coeficientes_pendientes_de_estimacion"])
        # Con las demás brechas fijas, un punto adicional de déficit previo aporta 0,20 puntos a la meta.
        estado = dict(deficit_tendencial=.007, pib_relativo=1.02, deuda_pib_previa_relativa=1.04,
                      precio_petroleo_cop_previo_relativo=.99, rho_PIB=.1, rho_B=.05, rho_oil=.02)
        base = deficit_objetivo_colombia(deficit_previo=.03, **estado)
        self.assertAlmostEqual(base, deficit_objetivo(deficit_previo=.03, **(adoptados | estado)))
        con_mas_deficit = deficit_objetivo_colombia(deficit_previo=.04, **estado)
        self.assertAlmostEqual(100 * (con_mas_deficit - base), .20)

    def test_elasticidad_unitaria_del_recaudo_no_petrolero(self):
        colombia = preparar_cierre()["insumos_regla_48"]["aplicacion_colombia"]
        calibracion = equivalencia_deuda(Decimal("60.2"), Decimal("0.575"))
        clave = "elasticidad_recaudo_tributario_no_petrolero_al_pib"
        self.assertEqual(colombia[clave], 1.0)
        self.assertEqual(calibracion[clave], colombia[clave])
        self.assertNotIn(clave, colombia["coeficientes_adoptados"])
        # Unidades ilustrativas. El recaudo varía en la misma proporción que el PIB aplicable.
        for pib, recaudo_esperado in ((99., 14.85), (100., 15.), (101., 15.15)):
            with self.subTest(pib=pib):
                recaudo = recaudo_no_petrolero_con_brecha(15., pib_relativo=pib / 100.)
                self.assertAlmostEqual(recaudo, recaudo_esperado)
                self.assertAlmostEqual(recaudo / pib, .15)

    def test_traslado_de_recaudo_ciclico_a_la_meta_en_pesos(self):
        clave = "pesos_de_mejora_en_meta_primaria_por_peso_de_recaudo_ciclico"
        colombia = preparar_cierre()["insumos_regla_48"]["aplicacion_colombia"]
        self.assertEqual(colombia[clave], 1.)
        self.assertEqual(equivalencia_deuda(Decimal("60.2"), Decimal(".575"))[clave], colombia[clave])
        for cambio in (-2., 0., 2.):
            with self.subTest(cambio=cambio):
                meta = meta_balance_primario_con_recaudo_ciclico(-1., recaudo_ciclico=cambio)
                self.assertEqual(meta, -1. + cambio)

    def test_respuesta_al_pib_en_pesos_y_en_puntos_del_pib_corriente(self):
        ref = referencia_respuesta_pib_2027(Decimal(".007"))
        peso = ref["recaudo_contemporaneo_sobre_pib_referencia"]
        cuotas = ref["recaudo_cuotas_sobre_pib_referencia"]
        self.assertAlmostEqual(peso, .1218)
        self.assertAlmostEqual(peso + cuotas, .14)
        self.assertAlmostEqual(ref["rho_PIB_contemporaneo_local_condicional"], .1288)
        mejora_exacta = .7 - 100 * (.7 - .1218) / 101
        self.assertAlmostEqual(ref["mejora_exacta_balance_pp_del_pib_corriente_con_brecha_de_uno_pct"], mejora_exacta)
        estado = dict(deficit_tendencial=.007, deficit_previo=.007, deuda_pib_previa_relativa=1.,
                      precio_petroleo_cop_previo_relativo=1., rho_B=0., rho_oil=0.)
        for brecha in (-.01, 0., .01):
            with self.subTest(brecha=brecha):
                deficit = deficit_objetivo_colombia(**estado, pib_relativo=1 + brecha, recaudo_contemporaneo_sobre_pib=peso)
                self.assertAlmostEqual(deficit, .007 - .1288 * brecha)
                self.assertAlmostEqual(deficit, deficit_objetivo_colombia(**estado, pib_relativo=1 + brecha, rho_PIB=.1288))
        with self.assertRaises(ValueError):
            deficit_objetivo_colombia(**estado, pib_relativo=1., recaudo_contemporaneo_sobre_pib=peso, rho_PIB=.1288)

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


class InstrumentosColombiaTest(unittest.TestCase):
    # Presupuestos artificiales para comprobar el orden, el rezago y el tope.
    def setUp(self):
        self.con_faltante = PresupuestoPrimarioTrimestral(
            meta_deficit=.02, deficit_programado_sin_recaudo_iva=.092,
            inversion_programada=.03, inversion_no_aplazable=.02, base_iva=.5)

    def test_sin_faltante_con_recorte_parcial_y_en_el_piso(self):
        for programado, recorte in ((.06, 0), (.075, .005), (.08, .01)):
            with self.subTest(deficit_sin_iva=programado):
                actual = PresupuestoPrimarioTrimestral(.02, programado, .03, .02, .5)
                r = aplicar_inversion_luego_iva(actual, self.con_faltante, tarifas_iva_ya_aprobadas=(.10,),
                                               rezago_iva_trimestres=1, tarifa_iva_maxima=.14)
                self.assertAlmostEqual(r["recorte_inversion_sobre_pib"], recorte)
                self.assertEqual(r["faltante_frente_a_meta"], 0)
                self.assertEqual(r["tarifa_iva_programada_para_t_mas_L"], .10)

    def test_iva_con_dos_trimestres_de_rezago_sin_duplicar_la_subida(self):
        calendario = (.10, .10)
        for tarifa, faltante in ((.10, .012), (.10, .012), (.124, 0)):
            r = aplicar_inversion_luego_iva(self.con_faltante, self.con_faltante,
                                           tarifas_iva_ya_aprobadas=calendario, rezago_iva_trimestres=2,
                                           tarifa_iva_maxima=.14)
            self.assertAlmostEqual(r["tarifa_iva_vigente"], tarifa)
            self.assertAlmostEqual(r["recaudo_iva_sobre_pib"], tarifa * .5)
            self.assertAlmostEqual(r["inversion_ejecutada_sobre_pib"], .02)
            self.assertAlmostEqual(r["deficit_primario_efectivo"], .02 + faltante)
            self.assertAlmostEqual(r["faltante_frente_a_meta"], faltante)
            self.assertAlmostEqual(r["tarifa_iva_programada_para_t_mas_L"], .124)
            calendario = r["tarifas_iva_para_siguiente_trimestre"]

    def test_tope_de_iva_y_desvio_efectivo(self):
        calendario = (.10,)
        for faltante in (.012, .007):
            r = aplicar_inversion_luego_iva(self.con_faltante, self.con_faltante,
                                           tarifas_iva_ya_aprobadas=calendario, rezago_iva_trimestres=1,
                                           tarifa_iva_maxima=.11)
            self.assertAlmostEqual(r["faltante_frente_a_meta"], faltante)
            self.assertEqual(r["tarifa_iva_programada_para_t_mas_L"], .11)
            calendario = r["tarifas_iva_para_siguiente_trimestre"]

    def test_faltante_transitorio_o_sin_base_gravable_prevista(self):
        for previsto in (PresupuestoPrimarioTrimestral(.02, .06, .03, .02, .5),
                         PresupuestoPrimarioTrimestral(.02, .09, .03, .02, 0)):
            r = aplicar_inversion_luego_iva(self.con_faltante, previsto, tarifas_iva_ya_aprobadas=(.10,),
                                           rezago_iva_trimestres=1, tarifa_iva_maxima=.14)
            self.assertAlmostEqual(r["faltante_frente_a_meta"], .012)
            self.assertEqual(r["tarifa_iva_programada_para_t_mas_L"], .10)

    def test_piso_cero_y_recaudo_sobre_la_base_realizada(self):
        actual = PresupuestoPrimarioTrimestral.para_colombia(
            meta_deficit=.02, deficit_programado_sin_recaudo_iva=.084, inversion_programada=.01, base_iva=.4)
        r = aplicar_inversion_luego_iva(actual, self.con_faltante, tarifas_iva_ya_aprobadas=(.12,),
                                       rezago_iva_trimestres=1, tarifa_iva_maxima=.14)
        self.assertEqual(r["inversion_ejecutada_sobre_pib"], 0)
        self.assertAlmostEqual(r["recaudo_iva_sobre_pib"], .12 * .4)
        self.assertAlmostEqual(r["faltante_frente_a_meta"], .006)

    def test_colombia_agota_la_inversion_programada_antes_de_subir_el_iva(self):
        for programado, inversion_final, tarifa_final in (
                (.07, .03, .10), (.085, .015, .10), (.10, 0, .10), (.106, 0, .112)):
            with self.subTest(deficit_sin_iva=programado):
                presupuesto = PresupuestoPrimarioTrimestral.para_colombia(
                    meta_deficit=.02, deficit_programado_sin_recaudo_iva=programado,
                    inversion_programada=.03, base_iva=.5)
                r = aplicar_ajuste_colombia(presupuesto, anio=2027, trimestre=1, tarifa_iva_heredada=.10)
                self.assertAlmostEqual(r["inversion_ejecutada_sobre_pib"], inversion_final)
                self.assertEqual(r["faltante_frente_a_meta"], 0)
                self.assertAlmostEqual(r["tarifa_iva_vigente"], tarifa_final)
                self.assertAlmostEqual(r["recaudo_iva_sobre_pib"], tarifa_final * presupuesto.base_iva)
                self.assertAlmostEqual(r["deficit_primario_efectivo"], presupuesto.meta_deficit)

    def test_colombia_sin_tope_y_sin_duplicar_el_alza_heredada(self):
        presupuesto = PresupuestoPrimarioTrimestral.para_colombia(
            meta_deficit=.02, deficit_programado_sin_recaudo_iva=.09, inversion_programada=0., base_iva=.05)
        tarifa = .10
        for trimestre in (1, 2):
            r = aplicar_ajuste_colombia(presupuesto, anio=2027, trimestre=trimestre, tarifa_iva_heredada=tarifa)
            self.assertAlmostEqual(r["tarifa_iva_vigente"], 1.4)
            self.assertAlmostEqual(r["recaudo_iva_sobre_pib"], .07)
            self.assertAlmostEqual(r["deficit_primario_efectivo"], .02)
            self.assertEqual(r["faltante_frente_a_meta"], 0)
            tarifa, = r["tarifas_iva_para_siguiente_trimestre"]
        holgura = PresupuestoPrimarioTrimestral.para_colombia(
            meta_deficit=.02, deficit_programado_sin_recaudo_iva=.08, inversion_programada=.01, base_iva=.05)
        r = aplicar_ajuste_colombia(holgura, anio=2027, trimestre=3, tarifa_iva_heredada=tarifa)
        self.assertAlmostEqual(r["tarifa_iva_vigente"], 1.2)
        self.assertEqual(r["inversion_ejecutada_sobre_pib"], .01)
        self.assertAlmostEqual(r["deficit_primario_efectivo"], .02)

    def test_rebaja_iva_limitada_por_velocidad_y_margen(self):
        for deficit, heredada, base, velocidad, esperada in (
                (.015, .06, .5, .25, .0575),    # Sobra más de lo que se puede devolver este trimestre.
                (.0495, .06, .5, .25, .059),    # El margen primario permite devolver solo 0,1 puntos.
                (.05, .06, .5, .25, .06),       # Programa completo con el margen agotado.
                (.015, .04, .5, .25, .04),      # Una tarifa heredada inferior a la referencia.
                (.015, .06, .5, 1., .05),       # Rebaja completa hasta el nivel de referencia.
                (.015, .06, .5, 0., .06),       # Especificación histórica.
                (.015, .06, 0., .25, .06)):
            with self.subTest(deficit=deficit, heredada=heredada, velocidad=velocidad, base=base):
                p = PresupuestoPrimarioTrimestral.para_colombia(meta_deficit=.02,
                    deficit_programado_sin_recaudo_iva=deficit, inversion_programada=.01, base_iva=base)
                r = aplicar_ajuste_colombia(p, anio=2027, trimestre=1, tarifa_iva_heredada=heredada,
                                            tarifa_iva_referencia=.05, velocidad_retorno_iva=velocidad)
                self.assertAlmostEqual(r["tarifa_iva_vigente"], esperada)
                self.assertAlmostEqual(r["tarifas_iva_para_siguiente_trimestre"][0], esperada)
                self.assertAlmostEqual(r["inversion_ejecutada_sobre_pib"], .01)
                self.assertAlmostEqual(r["recaudo_iva_sobre_pib"], esperada*base)
                self.assertLessEqual(r["deficit_primario_efectivo"], .02+1e-14)

    def test_colombia_sin_base_conserva_el_faltante(self):
        presupuesto = PresupuestoPrimarioTrimestral.para_colombia(
            meta_deficit=.02, deficit_programado_sin_recaudo_iva=.08, inversion_programada=.03, base_iva=0.)
        r = aplicar_ajuste_colombia(presupuesto, anio=2027, trimestre=1, tarifa_iva_heredada=.10)
        self.assertEqual(r["inversion_ejecutada_sobre_pib"], 0)
        self.assertEqual(r["tarifa_iva_vigente"], .10)
        self.assertEqual(r["recaudo_iva_sobre_pib"], 0)
        self.assertAlmostEqual(r["faltante_frente_a_meta"], .03)
        self.assertAlmostEqual(r["deficit_primario_efectivo"], .05)

    def test_colombia_reserva_2026_para_el_cierre(self):
        presupuesto = PresupuestoPrimarioTrimestral.para_colombia(
            meta_deficit=.02, deficit_programado_sin_recaudo_iva=.08, inversion_programada=.03, base_iva=.4)
        for anio, trimestre in ((2026, 4), (2027, 0), (2027, 5)):
            with self.subTest(anio=anio, trimestre=trimestre), self.assertRaises(ValueError):
                aplicar_ajuste_colombia(presupuesto, anio=anio, trimestre=trimestre, tarifa_iva_heredada=.10)

    def test_limites_y_calendario_consistentes(self):
        with self.assertRaises(ValueError):
            PresupuestoPrimarioTrimestral(.02, .09, .03, .04, .5)
        for tarifas, rezago in (((), 0), ((.10,), 2), ((.16,), 1)):
            with self.subTest(tarifas=tarifas, rezago=rezago), self.assertRaises(ValueError):
                aplicar_inversion_luego_iva(self.con_faltante, self.con_faltante,
                                            tarifas_iva_ya_aprobadas=tarifas, rezago_iva_trimestres=rezago,
                                            tarifa_iva_maxima=.14)


if __name__ == "__main__":
    unittest.main()
