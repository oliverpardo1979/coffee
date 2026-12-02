"""Compara el cierre estimado del GNC con las cuentas de 2027-T1 de la senda seleccionada."""
import json
from math import isclose

from estimar_cierre_fiscal_2026t4 import CARPETA, CENTRAL, FUENTES, ajustar_estacionalidad, leer_csv, trimestre


def cotejar(a, b, concepto, tolerancia=1e-8):
    if not isclose(a, b, abs_tol=tolerancia, rel_tol=0.):
        raise ValueError(f"{concepto}: {a} frente a {b}")


def cierre_gnc():
    estado = json.loads((CARPETA / "estado_2026t4.json").read_text(encoding="utf-8"))
    previo = estado["gnc_trimestre_estimado_sin_desestacionalizar"]
    pib, ingresos, gasto = {}, {}, {}
    for fila in leer_csv("panel_fiscal_pib.csv"):
        t = trimestre(fila["periodo"])
        pib[t] = float(fila["pib_nominal_original_mm_cop"])
        ingresos[t] = float(fila["ingresos_gnc_mm_cop"])
        gasto[t] = (float(fila["gastos_gnc_mm_cop"]) - float(fila["intereses_gnc_mm_cop"])
                    + float(fila["prestamo_neto_gnc_mm_cop"]))
        cotejar(ingresos[t] - gasto[t], float(fila["balance_primario_gnc_mm_cop"]), fila["periodo"], 1e-6)

    t4 = (2026, 4)
    pib[t4] = previo["pib_nominal_t4_miles_de_millones_cop"]
    pib_anual = sum(pib[2026, t] for t in range(1, 5))
    cotejar(pib_anual, previo["pib_nominal_2026_miles_de_millones_cop"], "PIB anual", 1e-6)
    # Pronunciamiento 20 del CARF, gráficos 1–3. Porcentajes del PIB anual publicados a un decimal.
    anual = {"ingresos": 14.4 + 1.6, "gasto_primario": 19.9,
             "balance_primario": estado["gnc_anual_proyeccion_carf_sin_ley"]["balance_primario_pct_pib_anual"]}
    cotejar(anual["ingresos"] - anual["gasto_primario"], anual["balance_primario"], "Balance anual CARF")
    for nombre, serie in (("ingresos", ingresos), ("gasto_primario", gasto)):
        serie[t4] = anual[nombre] / 100 * pib_anual - sum(serie[2026, t] for t in (1, 2, 3))
    balance = {t: ingresos[t] - gasto[t] for t in ingresos}
    cotejar(balance[t4], previo["balance_primario_t4_miles_de_millones_cop"], "Balance trimestral original", 1e-6)
    series = {"ingresos": ingresos, "gasto_primario": gasto, "balance_primario": balance}
    ajustado = {k: 100 * ajustar_estacionalidad(s, pib, CENTRAL, 2026)["ajustado_sobre_pib_trimestral"][-1]
                for k, s in series.items()}
    cotejar(ajustado["ingresos"] - ajustado["gasto_primario"], ajustado["balance_primario"], "Balance ajustado")
    catalogo = json.loads((FUENTES / "catalogo.json").read_text(encoding="utf-8"))
    fuentes = {a["id"]: {"url": a["url"], "sha256": a["sha256_descarga"]} for a in catalogo["anexos"]
               if a["id"] in ("DANE_PIB_NOM", "MHCP_GNC")}
    fuentes["CARF"] = {"url": "https://www.carf.gov.co/documents/d/guest/pronunciamiento-ley-de-rescate-economico#page=4",
                       "ubicacion": "Pronunciamiento 20, gráficos 1–3 y 5, pp. 4–5. Escenario base de 2026."}
    return dict(corte=estado["corte_de_revision"], fuentes=fuentes, pib_nominal_t4_mm_cop=pib[t4],
                pib_nominal_anual_mm_cop=pib_anual, proyeccion_anual_pct_pib=anual,
                estimacion_t4_mm_cop={k: s[t4] for k, s in series.items()},
                estimacion_t4_original_pct_pib={k: 100*s[t4]/pib[t4] for k, s in series.items()},
                muestra_ajuste_estacional=CENTRAL, estimacion_t4_ajustada_pct_pib=ajustado)


def conciliar(modelo, estado, programa, x_t1, balance_revalorado):
    """Revalora la partida del IVA y repone el programa sobre una asignación de equilibrio dada."""
    cierre = cierre_gnc()
    t4 = cierre["estimacion_t4_ajustada_pct_pib"]
    cotejar(t4["balance_primario"], -100*estado["deficit_primario"], "Rezago de la ecuación 48")
    d, lag = modelo.unpack(x_t1), modelo.unpack(modelo.estado_inicial(estado))
    p = programa.hasta(1)
    v = modelo.derive(d, lag, oil_factor=p.dotacion_petrolera_relativa[0])
    escala = 100 / d["y"]
    otros = escala * (v["tax"] - v["vat_revenue"] + v["recoil"] + modelo.s["to"])
    base = escala * v["vat_base"]
    iva_heredado, iva_t1 = base * estado["tau_vat"], escala * v["vat_revenue"]
    compras = escala * v["pdF"] * modelo.s["cg"]
    transferencias = escala * modelo.s["tl"]
    inversion = escala * v["pdF"] * d["ig"]
    programada = 100 * p.inversion_programada[0]
    t1 = dict(ingresos=escala*v["rec"], gasto_primario=escala*v["gp"], balance_primario=-escala*v["dp"])
    cotejar(otros + iva_t1, t1["ingresos"], "Ingresos T1")
    cotejar(compras + transferencias + inversion, t1["gasto_primario"], "Gasto primario T1")
    revalorado = dict(ingresos=otros+iva_heredado, gasto_primario=compras+transferencias+programada)
    revalorado["balance_primario"] = revalorado["ingresos"] - revalorado["gasto_primario"]
    cotejar(revalorado["balance_primario"], balance_revalorado, "Valoración a IVA heredado e inversión programada")
    meta = -100 * modelo.meta(lag, d, p)[0]
    cotejar(t1["balance_primario"], meta, "Meta vinculante en T1")
    ingresos_adicionales = revalorado["ingresos"] - t4["ingresos"]
    menor_gasto = t4["gasto_primario"] - revalorado["gasto_primario"]
    ajuste = meta - t4["balance_primario"]
    diferencia = revalorado["balance_primario"] - meta
    cotejar(ingresos_adicionales + menor_gasto - ajuste, diferencia, "Diferencia respecto a la meta")
    cotejar(iva_heredado - iva_t1 - (programada - inversion), diferencia, "IVA e inversión")
    return dict(cierre_gnc_2026t4=cierre, equilibrio_2027t1_pct_pib=t1,
                valoracion_mecanica_2027t1_pct_pib=revalorado,
                convencion=("Se sustituye la partida de IVA y se contabiliza la inversión programada. "
                            "Las demás partidas, los precios, las cantidades y el PIB son los de la solución de T1. "
                            + ("Un equilibrio con tarifa fija requeriría resolver de nuevo las ecuaciones."
                               if modelo.permitir_rebaja_iva else
                               "La diferencia con la meta mide el ajuste fiscal a los precios y ventas de equilibrio.")),
                partidas_t1_pct_pib=dict(base_iva=base, iva_a_tarifa_heredada=iva_heredado,
                    iva_de_equilibrio=iva_t1, ingresos_distintos_de_iva=otros,
                    gravamen_fijo_a_hogares_optimizadores=escala*modelo.s["to"],
                    compras_para_consumo_publico=compras, transferencias_a_hogares_restringidos=transferencias,
                    inversion_programada=programada, inversion_ejecutada=inversion),
                tarifa_efectiva_pct=dict(heredada=100*estado["tau_vat"], equilibrio=100*d["tau_vat"]),
                meta_2027t1_pct_pib=meta, diferencias_pp_pib=dict(
                    mayores_ingresos_revalorados_frente_a_t4=ingresos_adicionales,
                    menor_gasto_programado_frente_a_t4=menor_gasto,
                    mejora_exigida_del_balance_frente_a_t4=ajuste,
                    balance_revalorado_menos_meta=diferencia))
