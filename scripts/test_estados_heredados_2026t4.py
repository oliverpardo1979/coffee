"""Check measurements, dates and the actual no-default solver boundary without simulating 2027."""
import unittest
from math import exp
from unittest.mock import patch

from estimar_capital_2026t4 import CARPETA, leer_json
from preparar_cierre_coffee_original import preparar_cierre
from resolver_balance_primario import PrimaryBalanceModel, ejecutar


class EstadosHeredados(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.c = preparar_cierre()
        cls.e = cls.c["estado_inicial"]
        cls.d = leer_json(CARPETA/"estimacion_estados_heredados.json")
        cls.coef = dict(rho_PIB=0., rho_B=0., rho_oil=0.)  # Interface tests only.
        cls.modelo = PrimaryBalanceModel(**cls.coef)

    def test_estado_central_y_entrada_publica(self):
        m, e, d = self.modelo, self.e, self.d
        self.assertEqual(e, leer_json(CARPETA/"estado_2026t4.json")["estado_inicial"])
        self.assertEqual(len(d["estados_incorporados"]),18)
        self.assertEqual(set(e),set(m.estados_heredados))
        self.assertEqual(self.c["estado_inicial_parcial"] | d["estados_incorporados"], e)
        recuperado = m.unpack(m.estado_inicial(e))
        for k in e:
            self.assertAlmostEqual(recuperado[k],e[k])
        programa = dict(inversion_programada=.03, deficit_tendencial=.01, pib_referencia=1.,
                        deuda_pib_referencia_previa=2., factor_petroleo_previo=1., inflacion_referencia_bruta=1.)
        args = dict(estado_inicial={}, programa=programa, coeficientes=self.coef, horizonte_corto=2,
                    trimestres_a_informar=1, tolerancia_horizonte=1e-5)
        with patch.object(PrimaryBalanceModel,"comparar_horizontes",return_value=({},{})) as resolver:
            ejecutar(args,cierre=self.c)
            self.assertEqual(resolver.call_args.args[0],e)
        with self.assertRaisesRegex(ValueError,"distintos"):
            ejecutar(args | {"estado_inicial":{"b":0}},cierre=self.c)
        with self.assertRaisesRegex(ValueError,"faltantes"):
            ejecutar(args,cierre={"estado_inicial_parcial":self.c["estado_inicial_parcial"]})

    def test_pib_fechas_y_precios(self):
        e, d = self.e, self.d
        for j,k in enumerate(("y","y1","y2","y3")):
            q = d["actividad"][f"2026-T{4-j}"]
            self.assertAlmostEqual(e[k]*q["escala"]*q["ipc"]/100,q["pib_sa_sin_selectivo_billones"])
        self.assertAlmostEqual(e["ipc_relativo"]*d["ipc_referencia_t4"],d["actividad"]["2026-T4"]["ipc"])
        pi = d["actividad"]["2026-T4"]["ipc"]/d["actividad"]["2026-T3"]["ipc"]
        p3 = d["precios"]["promedio_2017_2019"]
        for p,inf in (("pd","pid"),("pf","pif")):
            self.assertAlmostEqual(e[inf]*p3[p+"_t3"],pi*e[p])
        eta = 1-self.modelo.p["theta_c"]
        omega = self.modelo.p["omega_c"]
        for pd,pf in ((p3["pd_t3"],p3["pf_t3"]),(e["pd"],e["pf"])):
            self.assertAlmostEqual((1+e["tau_vat"])*(omega*pd**eta+(1-omega)*pf**eta)**(1/eta),1.)

    def test_bonos_y_prima(self):
        e,d,s = self.e,self.d,self.modelo.s
        pesos = d["actividad"]["2026-T4"]["pib_sa_sin_selectivo_billones"]/e["y"]
        saldo = self.c["deuda_y_activos_gnc_estimados_2026t4"]["saldos_billones_cop"]
        ext = self.c["posicion_y_costo_externos_estimados_2026t4"]
        self.assertAlmostEqual(pesos*e["b"],saldo["interna_bruta"])
        self.assertAlmostEqual(pesos*e["Z"]*e["bgf"],saldo["externa_bruta"])
        self.assertAlmostEqual(pesos*e["Z"]*e["bf"],ext["unidades_modelo"]["bf_neto_billones_cop"])
        gap=e["b"]/e["y"]-s["b"] + e["Z"]*(e["bgf"]-e["bf"])/e["y"]-(s["bgf"]-s["bf"])
        pg=(1+s["premium"])*exp(self.modelo.p["Phi"]*gap+e["u"])
        self.assertAlmostEqual(pg*ext["r_estrella_bruto_trimestral_cierre"],e["Rf"])

    def test_insumos_petroleo_y_salarios(self):
        e,d,s = self.e,self.d,self.modelo.s
        t3,t4 = (d["actividad"][t] for t in ("2026-T3","2026-T4"))
        pesos = t4["escala"]*t4["ipc"]/100
        trm=self.c["posicion_y_costo_externos_estimados_2026t4"]["unidades_modelo"]["trm_cop_usd"]
        fob_3=e["md"]*pesos*e["Z"]*s["Pstar_M_real"]*1e6/trm*t3["ipc_us"]/t4["ipc_us"]
        self.assertAlmostEqual(fob_3,d["insumos_importados"]["2026-T3"]["fob_millones_usd"])
        for q in (1,2,3):
            self.assertAlmostEqual(e[f"oil{4-q}"]*pesos,d["petroleo"][f"2026-T{q}"]["produccion_valorada_billones_cop"])
        trab=d["trabajo_y_salarios"]; q3,q4=(trab["trimestres"][t] for t in ("2026-T3","2026-T4"))
        self.assertAlmostEqual(self.modelo.derive(self.modelo.ss | e,self.modelo.ss)["N"],q4["N"])
        q2=trab["trimestres"]["2026-T2"]; t2=d["actividad"]["2026-T2"]
        cuota=q2["w"]*q2["N"]/t2["y"]
        self.assertAlmostEqual(cuota/(s["w"]*s["N"]/s["GDP"]),q2["cuota_D1_sa"]/trab["cuota_D1_base"])
        self.assertAlmostEqual(e["w"]*t4["escala"]/(q2["w"]*t2["escala"]),
                               q4["ingreso_hora_real_sa_pesos_dic2018"]/q2["ingreso_hora_real_sa_pesos_dic2018"])
        self.assertAlmostEqual(e["piw"],e["w"]*pesos/(q3["w"]*t3["escala"]*t3["ipc"]/100))


if __name__ == "__main__":
    unittest.main()
