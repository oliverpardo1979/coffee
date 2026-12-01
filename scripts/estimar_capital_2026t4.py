"""Estimate the two capital stocks entering 2027 using the fixed 30-Nov-2026 information set."""
import csv
from math import isclose
from pathlib import Path
from statistics import median

from estimar_deuda_gnc_2026t4 import guardar_json, leer_json


ROOT = Path(__file__).resolve().parents[1]
CARPETA = ROOT / "outputs/coffee_original_2026t4"
FUENTES = CARPETA / "fuentes_20261130"
ESTACIONALIDAD = (2016, 2017, 2018, 2019, 2022, 2023, 2024, 2025)
TRIMESTRES = range(1, 5)


def leer_csv(archivo, clave):
    with (FUENTES / archivo).open(encoding="utf-8", newline="") as f:
        filas = {}
        for fila in csv.DictReader(f):
            periodo = fila.pop(clave)
            assert periodo not in filas
            filas[periodo] = {k: float(v) if v else None for k, v in fila.items()}
        return filas


def observar_flujos():
    panel = leer_csv("inversion_para_capital.csv", "periodo")
    return {tuple(map(int, t.split("-T"))): d for t, d in panel.items()}


def participacion(d):
    return d["fbcf_nom_cntsi_s13"] / d["fbcf_nom_cntsi_s1"]


def flujos(datos, proyeccion_total="nivel_t3", participaciones="mediana"):
    """Allocate aggregate chain volumes and benchmark both seasonally adjusted sectors to annual totals."""
    if participaciones not in ("mediana", "2025"):
        raise ValueError(participaciones)
    panel = {t: d.copy() for t, d in datos.items()}
    factor_t4 = median(panel[a, 4]["fbcf_real_original"] / panel[a, 4]["fbcf_real_sa"] for a in ESTACIONALIDAD)
    if proyeccion_total == "nivel_t3":
        fbcf_sa = panel[2026, 3]["fbcf_real_sa"]
        fbcf_orig = fbcf_sa * factor_t4
    elif proyeccion_total == "crecimiento_interanual":
        acumulado = {a: sum(panel[a, q]["fbcf_real_original"] for q in (1, 2, 3)) for a in (2025, 2026)}
        fbcf_orig = panel[2025, 4]["fbcf_real_original"] * acumulado[2026] / acumulado[2025]
        fbcf_sa = fbcf_orig / factor_t4
    else:
        raise ValueError(proyeccion_total)
    panel[2026, 4] = {"fbcf_real_original": fbcf_orig, "fbcf_real_sa": fbcf_sa, "fbcf_nom_cntsi_s13": None}
    for (a, q), d in panel.items():
        if d["fbcf_nom_cntsi_s13"] is not None:
            cuota = participacion(d)
        else:
            assert a == 2026 and q in (3, 4)
            muestra = range(2022, 2026) if participaciones == "mediana" else (2025,)
            cuota = median(participacion(panel[b, q]) for b in muestra)
        assert 0 < cuota < 1
        d["participacion_s13"] = cuota
        d["g_original"] = d["fbcf_real_original"] * cuota

    def total_anual(a, k):
        return sum(panel[a, q][k] for q in TRIMESTRES)

    pesos = {q: median(panel[a, q]["g_original"] / total_anual(a, "g_original")
                       for a in ESTACIONALIDAD) for q in TRIMESTRES}
    for a in range(2016, 2027):
        total = total_anual(a, "fbcf_real_original")
        escala_total = total / total_anual(a, "fbcf_real_sa")
        total_g = total_anual(a, "g_original")
        escala_g = total_g / sum(panel[a, q]["g_original"] / pesos[q] for q in TRIMESTRES)
        for q in TRIMESTRES:
            d = panel[a, q]
            d["total_sa_conciliado"] = d["fbcf_real_sa"] * escala_total
            d["g_sa"] = escala_g * d["g_original"] / pesos[q]
            d["p_sa"] = d["total_sa_conciliado"] - d["g_sa"]
            assert min(d["g_sa"], d["p_sa"]) > 0
        assert isclose(total_anual(a, "g_sa"), total_g, rel_tol=1e-12)
        assert isclose(total_anual(a, "p_sa") + total_g, total, rel_tol=1e-12)
    return panel, pesos


def ancla(datos):
    imf = leer_csv("capital_icsd_2015_2019.csv", "anio")
    y = sum(datos[2019, q]["pib_real_original"] for q in TRIMESTRES)
    inicial = {"pib_real_anual_2019": y, "fecha_stock": "2019-01-01", "depreciacion_anual_implicita_icsd": {}}
    for sector, nombre in (("PS", "privado"), ("S13", "gobierno")):
        k, i = f"CAPSTCK_{sector}_Q_PU_RY2017", f"P51G_{sector}_Q_PU_RY2017"
        tasas = {}
        for a in range(2015, 2019):
            d = imf[str(a)]
            tasas[a] = (d[k] + d[i] - imf[str(a+1)][k]) / (d[k] + d[i] / 2)
        inicial["depreciacion_anual_implicita_icsd"][nombre] = tasas
        d = imf["2019"]
        razon = d[f"CAPSTCK_{sector}_Q_POGDP_PT"] / 100
        assert isclose(razon, d[k] / d["B1GQ_Q_PU_RY2017"], rel_tol=2e-7)
        inicial[nombre] = y * razon
    # The manual's 2016 middle-income rates, to the displayed two decimals of a percent.
    for sector, pct in (("privado", 5.40), ("gobierno", 3.52)):
        assert round(100 * inicial["depreciacion_anual_implicita_icsd"][sector][2016], 2) == pct
    return inicial


def acumular(panel, inicial, p, crecimiento):
    ip_previa = panel[2018, 4]["p_sa"]
    kp = inventario_p = inicial["privado"]
    inventario_g = inicial["gobierno"]
    kg = p["phi"] * inventario_g
    kg_inicial_completo = inventario_g
    trayectoria = []
    for a in range(2019, 2027):
        for q in TRIMESTRES:
            d = panel[a, q]
            ip, ig = d["p_sa"], d["g_sa"]
            costo = ip * p["zeta_I"] / 2 * (ip / (crecimiento * ip_previa) - 1)**2
            assert 0 <= costo < ip
            kp = (1 - p["delta"]) * kp + ip - costo
            inventario_p = (1 - p["delta"]) * inventario_p + ip
            inventario_g = (1 - p["delta_g"]) * inventario_g + ig
            kg = (1 - p["delta_g"]) * kg + p["phi"] * ig
            kg_inicial_completo = (1 - p["delta_g"]) * kg_inicial_completo + p["phi"] * ig
            assert isclose(kg, p["phi"] * inventario_g, rel_tol=1e-13)
            trayectoria.append({
                "periodo": f"{a}-T{q}", "fbcf_total_original": d["fbcf_real_original"],
                "cuota_gobierno_nominal": d["participacion_s13"], "gobierno_original": d["g_original"],
                "total_sa_conciliado": d["total_sa_conciliado"], "inversion_privada": ip,
                "inversion_gobierno": ig, "costo_ajuste_privado": costo,
                "inventario_privado": inventario_p, "capital_privado_coffee": kp,
                "inventario_gobierno": inventario_g, "capital_publico_coffee": kg,
                "capital_publico_inicial_completo": kg_inicial_completo,
                "fuente_total_original": "proyeccion" if (a, q) == (2026, 4) else "DANE",
                "fuente_cuota_gobierno": "proyeccion" if (a, q) >= (2026, 3) else "DANE",
            })
            ip_previa = ip
    return trayectoria


def estimar(cierre):
    cal = leer_json(ROOT / "outputs/steady_state_g26_r31/solution.json")
    p = {k: cal["parameters"][k] for k in ("delta", "delta_g", "phi", "zeta_I")}
    g = cal["state"]["G"]
    assert cal["state"]["zI"] == 1.0
    datos = observar_flujos()
    inicial = ancla(datos)
    panel, pesos = flujos(datos)
    trayectoria = acumular(panel, inicial, p, g)
    fin = trayectoria[-1]
    historia = cierre["actividad_precios_politica"]["pib_real_sa_calendario_miles_de_millones_cop_de_2015"]
    pib = sum(historia[f"2026-T{q}"] for q in TRIMESTRES) / 1000
    y_nom = cierre["deuda_y_activos_gnc_estimados_2026t4"]["razones_para_coffee"]["pib_trimestral_antes_de_impuesto_selectivo_billones_cop"]
    deflactor = datos[2026, 3]["fbcf_nom_original"] / datos[2026, 3]["fbcf_real_original"]
    stocks = ("capital_privado_coffee", "capital_publico_coffee", "inventario_privado",
              "inventario_gobierno", "capital_publico_inicial_completo")
    alternativas = {}
    for etiqueta, total, s13 in (("solo_total_interanual", "crecimiento_interanual", "mediana"),
                                 ("solo_cuotas_2025", "nivel_t3", "2025"),
                                 ("ambas_variaciones", "crecimiento_interanual", "2025")):
        otro, _ = flujos(datos, total, s13)
        final = acumular(otro, inicial, p, g)[-1]
        alternativas[etiqueta] = {k: final[k] for k in ("inversion_privada", "inversion_gobierno", *stocks[:2])}

    # Statistical cross-check: carry the last inferred ICSD rate forward, with half-period wear on new assets.
    inventario_icsd = {}
    for sector, campo in (("privado", "inversion_privada"), ("gobierno", "inversion_gobierno")):
        tasa_anual = inicial["depreciacion_anual_implicita_icsd"][sector][2018]
        tasa_trimestral = 1 - (1 - tasa_anual)**0.25
        stock = inicial[sector]
        for fila in trayectoria:
            stock = (1 - tasa_trimestral) * stock + (1 - tasa_trimestral / 2) * fila[campo]
        inventario_icsd[sector] = {"depreciacion_trimestral": tasa_trimestral, "stock_t4": stock,
                                  "pct_pib_real_anual": 100 * stock / pib}

    # PAE, table 8 (COP millions). A partial valuation exercise, recorded outside the reference stocks.
    danios = leer_json(FUENTES / "danos_capital_pae.json")
    montos = danios["danos_millones_cop"]
    dpriv = montos["vivienda"] / 1e6 / deflactor * (1 - p["delta"])
    dpub = sum(montos[k] for k in ("educacion", "justicia", "defensa")) / 1e6 / deflactor * (1 - p["delta_g"])
    sensibilidad = {"supuesto": "Vivienda al resto de la economía. Educación, justicia y defensa al gobierno. "
                    "Se ilustra un peso de baja neta por peso de daño y pérdida proporcional de eficiencia pública.",
                    "baja_privada_real_t4": dpriv, "baja_inventario_gobierno_real_t4": dpub,
                    "baja_capital_publico_efectivo_t4": p["phi"] * dpub,
                    "privado_coffee_t4": fin["capital_privado_coffee"] - dpriv,
                    "publico_coffee_t4": fin["capital_publico_coffee"] - p["phi"] * dpub,
                    "otros_danos_sin_asignar_billones_corrientes":
                    (montos["total"] - sum(montos[k] for k in ("vivienda", "educacion", "justicia", "defensa"))) / 1e6}
    resumen = {
        "fecha_corte": "2026-11-30", "cierre": "2026-T4", "unidad": "billones de pesos en volumen, referencia 2015",
        "alcance": "Estimación condicional. Inversión y depreciación en la referencia. El sismo se valora por separado.",
        "ancla_2019_t1_apertura": inicial, "parametros": {**p, "G_trimestral": g, "zI": 1.0},
        "decision_inventario_publico_2019": {"estado": "adoptada", "fecha": "2026-11-30",
            "fraccion_productiva_del_stock_inicial": p["phi"],
            "criterio": "La eficiencia de la inversión pública se aplica también al inventario de apertura del FMI."},
        "decisiones_medicion": {
            "fecha": "2026-12-01",
            "capital_publico": "Gobierno general (S13), con los niveles nacional y territorial.",
            "capital_privado": "Resto de la economía (S1 menos S13), incluidas viviendas y sociedades públicas de mercado.",
            "inversion_real_sectorial": "Distribuir la FBCF total en volumen con las participaciones nominales del DANE y un deflactor común.",
            "sismo_2026t3": {"baja_extraordinaria_en_referencia": False,
                             "uso_de_la_baja_parcial": "sensibilidad",
                             "motivo": "El PAE presenta daños por actividad. Se requiere pérdida de capital fijo neto por propietario para revisar el cierre de referencia."},
        },
        "privada_2018t4_rezago": panel[2018, 4]["p_sa"], "pesos_estacionales_gobierno": pesos,
        "pib_real_anual_2026": pib, "pib_nominal_coffee_trimestral_2026t4": y_nom,
        "deflactor_inversion_t3_heredado_en_t4": deflactor, "inversion_cierre": {
            k: fin[k] for k in ("fbcf_total_original", "total_sa_conciliado", "inversion_privada", "inversion_gobierno")},
        "saldos_t4": {k: fin[k] for k in stocks}, "pct_pib_real_anual": {k: 100 * fin[k] / pib for k in stocks},
        "razones_valor_reposicion_sobre_pib_nominal_trimestral_coffee": {
            k: fin[k] * deflactor / y_nom for k in ("capital_privado_coffee", "capital_publico_coffee", "inversion_privada")},
        "sensibilidad_proyeccion_de_flujos": alternativas, "sensibilidad_inventario_con_tasas_icsd": inventario_icsd,
        "sensibilidad_danos_sismo": sensibilidad,
    }
    return resumen, trayectoria


def guardar_resultados(resumen, trayectoria):
    guardar_json(CARPETA / "estimacion_capital.json", resumen)
    with (CARPETA / "capital_trimestral.csv").open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=trayectoria[0], lineterminator="\n")
        writer.writeheader()
        for fila in trayectoria:
            writer.writerow({k: round(v, 12) if isinstance(v, float) else v for k, v in fila.items()})


if __name__ == "__main__":
    guardar_resultados(*estimar(leer_json(CARPETA / "estado_2026t4.json")))
