"""Translate the 2026-T4 stocks using the adopted price reference and its sensitivity."""
from math import isclose, sqrt
from statistics import mean

from estimar_capital_2026t4 import FUENTES, ROOT, TRIMESTRES, leer_csv, leer_json, observar_flujos


def precios_comprador(pI, p):
    """Invert the two CES price indices at a unit consumption price (equations 12 and 31)."""
    wc, wi, theta = p["omega_c"], p["omega_I"], p["theta_I"]
    if p["theta_c"] != theta or theta == 1 or wi == wc:
        raise ValueError("La inversión de los índices exige las elasticidades y ponderaciones de esta calibración")
    z = 1-theta
    domestico = (1-wi - (1-wc)*pI**z) / (wc-wi)
    importado = (wc*pI**z - wi) / (wc-wi)
    if min(domestico, importado) <= 0:
        raise ValueError(f"Sin precios relativos positivos para pI={pI}")
    pdF, pfF = domestico**(1/z), importado**(1/z)
    assert isclose((wc*pdF**z + (1-wc)*pfF**z)**(1/z), 1)
    assert isclose((wi*pdF**z + (1-wi)*pfF**z)**(1/z), pI)
    return pdF, pfF


def escala_capital(cierre, capital, pib_nominal_sa_t4):
    parametros = leer_json(ROOT / "outputs/steady_state_g26_r31/solution.json")
    p, ss = parametros["parameters"], parametros["state"]
    actividad = cierre["actividad_precios_politica"]
    real_sa = actividad["pib_real_sa_calendario_miles_de_millones_cop_de_2015"]
    catalogo = leer_json(FUENTES / "catalogo.json")
    ref_carf = catalogo["pib_tendencial_carf_para_escala"]["pib_tendencial_anual_mm_cop_2015"]
    crecimiento = (ref_carf["2026"] / ref_carf["2025"])**.25
    ponderadores = [crecimiento**(q-1) for q in TRIMESTRES]
    tend = [ref_carf["2026"] / 1000 * x / sum(ponderadores) for x in ponderadores]
    pib = [real_sa[f"2026-T{q}"] / 1000 for q in TRIMESTRES]
    ipc_m = {mes: d["ipc_nacional_dic2018_100"] for mes, d in leer_csv("ipc_nacional_mensual.csv", "mes").items()}
    assert max(ipc_m) == "2026-10"
    ipc_m["2026-12"] = ipc_m["2025-12"] * (1 + actividad["ipc_general_diciembre_variacion_anual_proyectada_pct"] / 100)
    ipc_m["2026-11"] = sqrt(ipc_m["2026-10"] * ipc_m["2026-12"])

    def ipc(a, q):
        return mean(ipc_m[f"{a}-{m:02d}"] for m in range(3*q-2, 3*q+1)) / 100

    inversion = observar_flujos()
    fisco = leer_csv("panel_fiscal_pib.csv", "periodo")
    impuestos = leer_csv("tributos_e_importaciones.csv", "periodo")
    base = [(a, q) for a in (2017, 2018, 2019) for q in TRIMESTRES]
    pib_consumo_base = 0
    for a, q in base:
        t = f"{a}-T{q}"
        nom = fisco[t]["pib_nominal_original_mm_cop"] - impuestos[t]["dian_impuesto_consumo_bruto"]
        pib_consumo_base += nom / 1000 / ipc(a, q)
    # Units of CPI-deflated GDP per unit of DANE chain volume, held fixed in both price comparisons.
    valor_base = pib_consumo_base / sum(inversion[t]["pib_real_original"] for t in base)
    escala_consumo = valor_base * tend[-1] / ss["GDP"]
    ipc_t4 = ipc(2026, 4)
    pib_original = cierre["gnc_trimestre_estimado_sin_desestacionalizar"]["pib_nominal_t4_miles_de_millones_cop"] / 1000
    pib_modelo_original = capital["pib_nominal_coffee_trimestral_2026t4"]
    # Apply the same consumption-excise share to adjusted and original GDP in the projected quarter.
    pib_sa_modelo = pib_nominal_sa_t4 * pib_modelo_original / pib_original
    factor_cambio_denominador = pib_modelo_original / pib_sa_modelo
    y = pib_sa_modelo / (ipc_t4 * escala_consumo)
    deflactor = capital["deflactor_inversion_t3_heredado_en_t4"]
    precio_medido = deflactor / ipc_t4
    razones = capital["razones_valor_reposicion_sobre_pib_nominal_trimestral_coffee"]
    iva = cierre["insumos_regla_48"]["aplicacion_colombia"]["instrumentos_de_ajuste"]["tarifa_iva_efectiva_heredada_de_2026t4"]
    if ss["tau_I"] != 0:
        raise ValueError("Esta medición del precio de la inversión supone subsidio nulo")
    opciones = {}
    for etiqueta, muestra in (("promedio_2017_2019", base), ("solo_2019", [(2019, q) for q in TRIMESTRES])):
        referencia = mean(inversion[a, q]["fbcf_nom_original"] / inversion[a, q]["fbcf_real_original"] / ipc(a, q)
                          for a, q in muestra)
        variacion = precio_medido / referencia
        pI = ss["pI"] * variacion
        pdF, pfF = precios_comprador(pI, p)
        factor = y * factor_cambio_denominador
        opciones[etiqueta] = {
            "deflactor_fbcf_sobre_ipc_base": referencia,
            "variacion_precio_inversion_frente_a_consumo_pct": 100*(variacion-1),
            "pI": pI, "pdF": pdF, "pfF": pfF,
            "candidatos_estado_t4": {"y": y, "pd": pdF/(1+iva), "pf": pfF/(1+iva),
                                     "k": razones["capital_privado_coffee"] * factor / pI,
                                     "kg": razones["capital_publico_coffee"] * factor / pdF,
                                     "I": razones["inversion_privada"] * factor / pI},
        }
    return {
        "fecha_informacion": "2026-11-30", "revision": "2026-12-01",
        "referencia_de_precios_adoptada": "promedio_2017_2019", "referencia_de_precios_sensibilidad": "solo_2019",
        "alcance": "La referencia adoptada determina k, kg, I, y, pd y pf del estado inicial parcial. La sensibilidad revalora los mismos volúmenes con la misma escala de producto.",
        "crecimiento_uniforme_trimestral_referencia_carf": crecimiento-1,
        "pib_real_sa_y_tendencia_billones_de_2015": {
            f"2026-T{q}": {"pib_real": pib[q-1], "tendencia_distribuida": tend[q-1],
                          "brecha_volumen_pct": 100*(pib[q-1]/tend[q-1]-1)} for q in TRIMESTRES},
        "pib_real_anual": sum(pib), "pib_tendencial_anual": sum(tend),
        "brecha_volumen_anual_pct": 100*(sum(pib)/sum(tend)-1),
        "ipc_oct_nov_dic": [ipc_m[f"2026-{m}"] for m in (10, 11, 12)],
        "ipc_t4_promedio_dic2018_100": 100*ipc_t4,
        "valor_unidad_pib_en_consumo_base_2017_2019": valor_base,
        "escala_t4_en_billones_deflactados_por_ipc_base100": escala_consumo,
        "pib_nominal_sa_antes_de_selectivo_billones": pib_sa_modelo,
        "factor_cocientes_pib_original_a_sa": factor_cambio_denominador,
        "deflactor_fbcf_sobre_ipc_t4": precio_medido, "opciones": opciones,
    }
