"""Reconcile the opening primary balance and isolate the sources of the investment rebound."""
import csv
import json

import numpy as np

from comparar_fisco_2027_mhcp import cuentas_hacienda, cuentas_trimestrales, leer
from resolver_transicion_consumo_publico import CARPETA, DESTINO, contexto


def comprobar(a, b):
    np.testing.assert_allclose(a, b, rtol=0, atol=1e-9)


def diagnosticar():
    _, modelo, programa, _, _, _, _, _, _, estado, _ = contexto()
    informe = leer(DESTINO / "verificacion.json")
    soluciones = informe["equilibrios"]
    nombre = informe["referencia_segun_encuesta_a_doce_meses"]
    referencia = soluciones[nombre]
    c = cuentas_trimestrales(DESTINO, modelo, programa)
    h = cuentas_hacienda()
    c["otros_ingresos"] = c["ingreso"] - c["iva"]
    h["otros_ingresos"] = h["ingreso"] - h["iva"]
    with (DESTINO / "comparacion_trimestral.csv").open(encoding="utf-8", newline="") as f:
        apertura = next(r for r in csv.DictReader(f) if r["calibracion"] == "nueva" and r["periodo"] == "2026-T4")
    fisco = leer(DESTINO / "conciliacion_t1.json")["cierre_gnc_2026t4"]["estimacion_t4_ajustada_pct_pib"]
    t4 = dict(ingreso=fisco["ingresos"], iva=100*leer(CARPETA / "estimacion_balance_iva.json")["iva"]["recaudo_t4_ajustado_sobre_pib"],
              primario=fisco["gasto_primario"], inversion=float(apertura["inversion_publica_pct_pib_mercado"]),
              balance_primario=fisco["balance_primario"])
    t4["otros_ingresos"] = t4["ingreso"] - t4["iva"]
    t4["primario_sin_inversion"] = t4["primario"] - t4["inversion"]
    t1 = {k:100*v[0]/c["pib_mercado"][0] for k,v in c.items()}
    t1["primario_sin_inversion"] = t1["compras"] + t1["transferencias_hogares"]
    delta = {k:t1[k]-v for k,v in t4.items()}
    comprobar(delta["balance_primario"], delta["ingreso"] - delta["primario"])
    comprobar(delta["inversion"], delta["ingreso"] - delta["balance_primario"] - delta["primario_sin_inversion"])
    comprobar(delta["ingreso"], delta["iva"] + delta["otros_ingresos"])
    meta = referencia["trimestres_2027"][0]["meta_balance_primario_pct_pib"] * c["pib_modelo"][0]/c["pib_mercado"][0]
    comprobar(meta, t1["balance_primario"])
    tarifa = referencia["trimestres_2027"][0]["tarifa_iva_efectiva_pct"]
    comprobar(tarifa, 100*estado["tau_vat"])
    base_iva = t1["iva"] / (tarifa/100)
    saldo_inversion_fija = t1["ingreso"] - t1["primario_sin_inversion"] - t4["inversion"]

    def iva_con_inversion_fija(otros_ingresos, primario_sin_inversion):
        iva = meta + primario_sin_inversion + t4["inversion"] - otros_ingresos
        alicuota = 100*iva/base_iva
        comprobar(otros_ingresos + (alicuota/100)*base_iva - primario_sin_inversion - t4["inversion"], meta)
        return dict(otros_ingresos_pct_pib=otros_ingresos, gasto_sin_inversion_pct_pib=primario_sin_inversion,
                    recaudo_iva_pct_pib=iva, tarifa_efectiva_iva_pct=alicuota)

    h_anual = {}
    for k in ("pib_mercado","ingreso","iva","otros_ingresos","tributos_explicitos","renta","consumo","arancel",
              "petroleo","suma_fija","primario","inversion","balance_primario"):
        montos = dict(coffee_billones=float(c[k].sum()), coffee_pct_pib=100*c[k].sum()/c["pib_mercado"].sum())
        if k in h:
            montos.update(mhcp_billones=h[k], mhcp_pct_pib=100*h[k]/h["pib_mercado"])
            montos["diferencia_pp_pib"] = montos["coffee_pct_pib"] - montos["mhcp_pct_pib"]
        h_anual[k] = montos
    comprobar(h_anual["ingreso"]["diferencia_pp_pib"],
              h_anual["iva"]["diferencia_pp_pib"]+h_anual["otros_ingresos"]["diferencia_pp_pib"])
    resultados_t1 = [s["trimestres_2027"][0] for s in soluciones.values()]
    inversiones = [r["inversion_publica_pct_pib_mercado"] for r in resultados_t1]
    with np.load(DESTINO / "referencia.npz") as datos:
        fijo = dict(zip(datos["nombres"].tolist(), datos["estacionario"], strict=True))
    largo = modelo.derive(fijo, fijo, oil_factor=programa.dotacion_petrolera_relativa[-1])
    rec_iva_terminal = 100*largo["vat_revenue"]/(fijo["y"] + modelo.s["tau_c"]*largo["c"])
    return dict(
        unidades="Flujos en puntos porcentuales del PIB trimestral o anual a precios de mercado. Balance con superávit positivo.",
        fuentes=dict(cierre="conciliacion_t1.json",iva_cierre="../estimacion_balance_iva.json",
                     inversion_cierre="comparacion_trimestral.csv",solucion="verificacion.json",
                     hacienda="../fuentes_20261130/minhacienda_plan_financiero_2027.json"),
        alcance_cierre=("El saldo, los ingresos y el gasto primario de T4 provienen del cierre fiscal estimado del GNC. "
                       "El IVA usa D211 del gobierno central y la inversión usa la estimación de formación de capital del gobierno general. "
                       "Otros ingresos y gasto primario sin inversión en T4 son diferencias aproximadas entre estas fuentes."),
        referencia=nombre,cierre_2026t4=t4,equilibrio_2027t1=t1,variacion_pp_pib=delta,
        porcentaje_del_aumento_de_ingresos_distinto_de_iva=100*delta["otros_ingresos"]/delta["ingreso"],
        ejercicio_contable_inversion_fija=dict(
            alcance="Se conserva la participación de la inversión de 2026-T4. La meta, la base de IVA, los precios y el PIB se mantienen en sus valores de equilibrio de T1. Cada fila especifica el gasto y los otros ingresos que se valoran. No se vuelven a resolver los mercados.",
            inversion_pct_pib=t4["inversion"],meta_pct_pib=meta,base_iva_pct_pib=base_iva,
            balance_con_iva_heredado_y_otras_cuentas_de_t1=saldo_inversion_fija,margen_sobre_meta_pp=saldo_inversion_fija-meta,
            otras_cuentas_de_t1=iva_con_inversion_fija(t1["otros_ingresos"],t1["primario_sin_inversion"]),
            otros_ingresos_de_cierre=iva_con_inversion_fija(t4["otros_ingresos"],t1["primario_sin_inversion"]),
            otros_ingresos_y_gasto_sin_inversion_de_cierre=iva_con_inversion_fija(t4["otros_ingresos"],t4["primario_sin_inversion"])),
        plan_financiero_2027=h_anual,
        alcance_contraste_anual="Cada escenario usa su propio PIB nominal. Los importes se expresan en billones de pesos corrientes. El IVA fiscal del Ministerio y el IVA de ventas de COFFEE tienen bases distintas. El gravamen de suma fija del modelo carece de una correspondencia fiscal individual.",
        largo_plazo=dict(tarifa_efectiva_iva_pct=100*fijo["tau_vat"],recaudo_iva_pct_pib=rec_iva_terminal,
                         inversion_publica_pct_pib=referencia["estacionario"]["inversion_publica_pct_pib_mercado"]),
        equilibrios=dict(cantidad=len(inversiones),minima_inversion_t1_pct_pib=min(inversiones),maxima_inversion_t1_pct_pib=max(inversiones),
                         con_inversion_sobre_cierre=sum(i>t4["inversion"] for i in inversiones),
                         con_iva_heredado=sum(abs(r["tarifa_iva_efectiva_pct"]-tarifa)<1e-9 for r in resultados_t1)))


if __name__ == "__main__":
    (DESTINO / "diagnostico_inversion_ingresos_t1.json").write_text(
        json.dumps(diagnosticar(), ensure_ascii=False, indent=2, allow_nan=False) + "\n", encoding="utf-8")
