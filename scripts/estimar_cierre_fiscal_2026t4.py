"""Estima el rezago primario y la tarifa efectiva de IVA con el corte del 30-11-2026."""
import argparse
import csv
import json
from math import isclose
from pathlib import Path
from statistics import mean

ROOT = Path(__file__).resolve().parents[1]
CARPETA = ROOT / "outputs/coffee_original_2026t4"
FUENTES = CARPETA / "fuentes_20261130"
CENTRAL = [2017, 2018, 2019, 2022, 2023, 2024, 2025]


def leer_csv(nombre):
    with (FUENTES / nombre).open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def trimestre(texto):
    anio, t = texto.split("-T")
    return int(anio), int(t)


def perfil_anual(serie, anio):
    return [serie[anio, t] for t in range(1, 5)]


def ajustar_estacionalidad(montos, pib, muestra, anio):
    """Perfil aditivo del cociente, centrado con el PIB del año que se ajusta."""
    diferencias = []
    for y in muestra:
        numeradores, denominadores = perfil_anual(montos, y), perfil_anual(pib, y)
        anual = sum(numeradores) / sum(denominadores)
        diferencias.append([n / d - anual for n, d in zip(numeradores, denominadores)])
    factores = [mean(columna) for columna in zip(*diferencias)]
    numeradores, denominadores = perfil_anual(montos, anio), perfil_anual(pib, anio)
    centro = sum(s * y for s, y in zip(factores, denominadores)) / sum(denominadores)
    factores = [s - centro for s in factores]
    observados = [n / d for n, d in zip(numeradores, denominadores)]
    ajustados = [x - s for x, s in zip(observados, factores)]
    recompuesto = sum(x * y for x, y in zip(ajustados, denominadores)) / sum(denominadores)
    assert isclose(recompuesto, sum(numeradores) / sum(denominadores), abs_tol=1e-12)
    return {"anios": muestra, "original_sobre_pib_trimestral": observados,
            "efecto_estacional_sobre_pib_trimestral": factores,
            "ajustado_sobre_pib_trimestral": ajustados, "anual_recompuesto": recompuesto}


def proyectar_tributo(serie, anio):
    acumulado = sum(serie[anio, t] for t in (1, 2, 3))
    previo = sum(serie[anio - 1, t] for t in (1, 2, 3))
    return serie[anio - 1, 4] * acumulado / previo


def iva_anual(d211, interno, externo, anio):
    """Dos trimestres DANE y dos estimados sin consultar D211 de T3 o T4 del año."""
    t3 = d211[anio - 1, 3] * (interno[anio, 3] + externo[anio, 3]) / (interno[anio - 1, 3] + externo[anio - 1, 3])
    bruto_t4 = proyectar_tributo(interno, anio) + proyectar_tributo(externo, anio)
    t4 = d211[anio - 1, 4] * bruto_t4 / (interno[anio - 1, 4] + externo[anio - 1, 4])
    return [d211[anio, 1], d211[anio, 2], t3, t4]


def tasa_equivalente(iva, ventas_con_iva):
    base = ventas_con_iva - iva
    assert 0 < iva < ventas_con_iva
    tasa = iva / base
    assert isclose(tasa * base, iva, rel_tol=1e-12)
    return tasa


def estimar(estado=None):
    if estado is None:
        estado = json.loads((CARPETA / "estado_2026t4.json").read_text(encoding="utf-8"))
    cierre = estado["gnc_trimestre_estimado_sin_desestacionalizar"]
    pib, balance = {}, {}
    for f in leer_csv("panel_fiscal_pib.csv"):
        k = trimestre(f["periodo"])
        assert k not in pib
        pib[k] = float(f["pib_nominal_original_mm_cop"])
        balance[k] = float(f["balance_primario_gnc_mm_cop"])
        assert isclose(balance[k], float(f["balance_total_gnc_mm_cop"]) + float(f["intereses_gnc_mm_cop"]), abs_tol=2e-7)
        assert pib[k] > 0
    assert len(pib) == 87 and max(pib) == (2026, 3)
    pib[2026, 4] = cierre["pib_nominal_t4_miles_de_millones_cop"]
    pib_anual = sum(perfil_anual(pib, 2026))
    saldo_anual = estado["gnc_anual_proyeccion_carf_sin_ley"]["balance_primario_pct_pib_anual"] / 100
    balance[2026, 4] = saldo_anual * pib_anual - sum(balance[2026, t] for t in (1, 2, 3))
    assert isclose(balance[2026, 4], cierre["balance_primario_t4_miles_de_millones_cop"], abs_tol=1e-6)
    ventanas = dict(desde_2017=CENTRAL, desde_2012=[a for a in range(2012, 2026) if a not in (2020, 2021)],
                    desde_2022=list(range(2022, 2026)), desde_2017_con_pandemia=list(range(2017, 2026)))
    estacionalidad = {n: ajustar_estacionalidad(balance, pib, m, 2026) for n, m in ventanas.items()}
    bp = estacionalidad["desde_2017"]["ajustado_sobre_pib_trimestral"][-1]

    impuestos = leer_csv("tributos_e_importaciones.csv")
    claves = [trimestre(f["periodo"]) for f in impuestos]
    assert len(set(claves)) == len(claves) == 43 and set(claves) == {k for k in pib if (2016, 1) <= k <= (2026, 3)}
    def columna(nombre):
        return {k: float(f[nombre]) for k, f in zip(claves, impuestos) if f[nombre] != ""}
    d211, interno, externo, consumo, importaciones = map(columna, (
        "dane_d211", "dian_iva_interno_bruto", "dian_iva_externo_bruto", "dian_impuesto_consumo_bruto", "dane_importaciones"))
    assert set(d211) == set(claves) - {(2026, 3)} and all(len(s) == 43 for s in (interno, externo, consumo, importaciones))
    iva = iva_anual(d211, interno, externo, 2026)
    # Simula el mismo retraso de publicación en años ya cerrados, con la edición de datos actual.
    retrospectiva = {}
    for y in (2018, 2019, 2022, 2023, 2024, 2025):
        pron = iva_anual(d211, interno, externo, y)
        observado = perfil_anual(d211, y)
        retrospectiva[y] = {"error_en_iva_anual_sobre_pib": (sum(pron) - sum(observado)) / sum(perfil_anual(pib, y)),
                            "error_relativo_recaudo_t4": pron[-1] / observado[-1] - 1}

    petroleo = leer_csv("exportaciones_petroleras_trm.csv")
    assert [f["mes"] for f in petroleo] == [f"2026-{m:02d}" for m in range(1, 10)]
    # Miles de USD por COP/USD divididos entre un millón dan miles de millones de COP.
    exportaciones = [float(f["petroleo_y_derivados_miles_usd_fob"]) * float(f["trm_media_calendario_cop_usd"]) / 1e6 for f in petroleo]
    x_oil = [sum(exportaciones[i:i + 3]) for i in (0, 3, 6)]
    prod = perfil_anual(pib, 2026)
    m = [importaciones[2026, t] for t in (1, 2, 3)]
    for serie in (x_oil, m):
        serie.append(prod[3] * sum(serie) / sum(prod[:3]))
    excisa = [consumo[2026, t] for t in (1, 2, 3)] + [proyectar_tributo(consumo, 2026)]
    # COFFEE usa PIB de gasto antes de su impuesto separado sobre el consumo.
    ventas = [y - e + imp - pet for y, e, imp, pet in zip(prod, excisa, m, x_oil)]
    iva_sa = ajustar_estacionalidad(d211 | {(2026, 3): iva[2], (2026, 4): iva[3]}, pib, CENTRAL, 2026)
    iva_sa_t4 = iva_sa["ajustado_sobre_pib_trimestral"][-1] * prod[3]
    ss = json.loads((ROOT / "outputs/steady_state_g26_r31/solution.json").read_text(encoding="utf-8"))["state"]
    base_ss = (ss["pd"] * ss["yd"] + ss["pf"] * ss["yf"]) / ss["GDP"]
    ventas_ss = (ss["GDP"] + ss["imports"] - ss["real_exchange_rate"] * ss["oil"]) / ss["GDP"]
    assert isclose((1 + ss["tau_vat"]) * base_ss, ventas_ss, abs_tol=1e-9)
    catalogo = json.loads((FUENTES / "catalogo.json").read_text(encoding="utf-8"))
    conciliados = catalogo["pagos_extraordinarios_iva_conciliados_con_d211_2026_mm_cop"]
    # Cada registro requiere importe, trimestre de reconocimiento y fuente de la conciliación.
    if any(f["monto"] <= 0 or not f["fuente"] or f["periodo"] not in {f"2026-T{t}" for t in range(1, 5)}
           for f in conciliados):
        raise ValueError("Pago extraordinario sin identificación completa en el IVA de 2026.")
    deduccion = sum(f["monto"] for f in conciliados)
    base_anual = sum(ventas) - sum(iva)
    tasa = (sum(iva) - deduccion) / base_anual
    boletin = next(b for b in catalogo["boletines_transcritos"] if b["id"] == "DIAN_ALIVIOS_NOV26")
    alivios_iva = boletin["observaciones"][0]["valor"] / 1000
    sensibilidad = {
        "t4_con_recaudo_original": tasa_equivalente(iva[3], ventas[3]),
        "t4_con_recaudo_ajustado": tasa_equivalente(iva_sa_t4, ventas[3]),
        "cuatro_trimestres_con_base_sobre_pib_del_estacionario": sum(iva) / (pib_anual - sum(excisa)) / base_ss,
        "cuatro_trimestres_con_costos_de_ajuste_de_un_punto_del_pib": tasa_equivalente(sum(iva), sum(ventas) + .01 * pib_anual),
        "cuatro_trimestres_con_pib_de_mercado_sin_descontar_impoconsumo": tasa_equivalente(sum(iva), sum(ventas) + sum(excisa)),
        # DIAN informó 1,29 billones de IVA por alivios (17-sep. a 19-nov.). La inclusión
        # en D211 es desconocida. Esta resta ilustra sólo el supuesto de inclusión íntegra.
        "si_d211_incluyera_el_iva_por_alivios_reportado_y_se_excluyera": (sum(iva) - alivios_iva) / base_anual,
    }
    return {"corte": "2026-11-30", "unidad_monetaria": "miles de millones de COP corrientes",
            "balance_primario": {"saldo_t4_original": balance[2026, 4], "pib_t4": prod[3], "pib_anual": pib_anual,
                "saldo_anual_carf_sobre_pib": saldo_anual, "ajustes": estacionalidad,
                "balance_ajustado_sobre_pib_t4": bp, "deficit_heredado_ec48": -bp},
            "iva": {"d211_por_trimestre": iva, "observacion_d211": ["DANE", "DANE", "estimado con DIAN", "proyectado"],
                "iva_interno_bruto_enero_septiembre": sum(interno[2026, t] for t in (1, 2, 3)),
                "iva_externo_bruto_enero_septiembre": sum(externo[2026, t] for t in (1, 2, 3)),
                "importaciones_por_trimestre": m, "exportaciones_petroleo_y_derivados_por_trimestre": x_oil,
                "impuesto_selectivo_consumo_aproximado_por_trimestre": excisa, "ventas_con_iva_por_trimestre": ventas,
                "d211_anual": sum(iva), "d211_anual_sobre_pib_dane": sum(iva) / pib_anual,
                "pagos_extraordinarios_conciliados_deducidos": deduccion,
                "tarifa_inicial_acordada_2027t1": 0.0571,
                "base_anual_antes_de_iva": base_anual, "base_anual_sobre_pib_dane": base_anual / pib_anual,
                "tarifa_equivalente_cuatro_trimestres": tasa, "recaudo_t4_ajustado_sobre_pib": iva_sa_t4 / prod[3],
                "base_sobre_pib_estacionario": base_ss, "sensibilidad_tarifa": sensibilidad,
                "ejercicios_retrospectivos": retrospectiva,
                "error_absoluto_medio_recaudo_anual_sobre_pib": mean(abs(d["error_en_iva_anual_sobre_pib"]) for d in retrospectiva.values())}}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--salida", type=Path)
    destino = parser.parse_args().salida
    texto = json.dumps(estimar(), ensure_ascii=False, indent=2, allow_nan=False) + "\n"
    if destino:
        destino.write_text(texto, encoding="utf-8")
    else:
        print(texto, end="")
