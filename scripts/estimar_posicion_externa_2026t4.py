"""Estima el bono externo privado agregado y el retorno externo nominal heredado."""
import csv
import json
from datetime import date
from statistics import mean, median

from estimar_deuda_gnc_2026t4 import CARPETA, FUENTES, cuadrar, leer_json

INSTRUMENTOS = ("titulos", "prestamos", "depositos")
SECTORES = ("S122", "S1Z")
CELDAS = tuple(f"{i}_{s}" for i in INSTRUMENTOS for s in SECTORES)
INTERES_PAGO_2027T1_PCT = 1.54


def leer_panel(nombre):
    with (FUENTES / nombre).open(encoding="utf-8", newline="") as f:
        filas = list(csv.DictReader(f))
    panel = {r["periodo"]: {k: float(v) for k, v in r.items() if k != "periodo"} for r in filas}
    if len(panel) != len(filas):
        raise ValueError(f"Fechas duplicadas en {nombre}")
    return panel


def saldo(activos, pasivos):
    return {"activos": activos, "pasivos": pasivos, "neto": activos - pasivos}


def nivel(fila, prefijo):
    return sum(fila[f"{prefijo}_{k}"] for k in CELDAS)


def puente(pii, deuda, anio):
    junio, d_jun, d_ago = pii[f"{anio}-Q2"], deuda[f"{anio}-06"], deuda[f"{anio}-08"]
    por_instrumento = {}
    for i in INSTRUMENTOS:
        activos = sum(junio[f"a_{i}_{s}"] for s in SECTORES)
        pasivos = sum(junio[f"p_{i}_{s}"] for s in SECTORES)
        variacion = sum(d_ago[f"{g}_{i}_{s}"] - d_jun[f"{g}_{i}_{s}"]
                        for g in ("priv", "pub") for s in SECTORES)
        por_instrumento[i] = {**saldo(activos, pasivos + variacion),
                              "pasivos_pii_junio": pasivos, "variacion_deuda_junio_agosto": variacion}
    total = saldo(sum(v["activos"] for v in por_instrumento.values()),
                  sum(v["pasivos"] for v in por_instrumento.values()))
    return total, por_instrumento


def validar_puente(pii, deuda):
    # Comparación con la PII de diciembre del mismo perímetro. Fuentes en su revisión vigente.
    errores = []
    for anio in range(2017, 2027):
        base = puente(pii, deuda, anio)[0]
        factores = {"activos": [], "pasivos": []}
        for t in range(anio - 5, anio):
            anterior = puente(pii, deuda, t)[0]
            for lado, prefijo in (("activos", "a"), ("pasivos", "p")):
                factores[lado].append(nivel(pii[f"{t}-Q4"], prefijo) / anterior[lado])
        estacional = saldo(base["activos"] * median(factores["activos"]),
                           base["pasivos"] * median(factores["pasivos"]))
        if anio == 2026:
            break
        observado = nivel(pii[f"{anio}-Q4"], "a") - nivel(pii[f"{anio}-Q4"], "p")
        errores.append({"anio": anio, "neto_pii_diciembre": observado,
                        "error_constante": base["neto"] - observado,
                        "error_estacional": estacional["neto"] - observado})
    return {"constante_error_absoluto_medio": mean(abs(v["error_constante"]) for v in errores),
            "estacional_error_absoluto_medio": mean(abs(v["error_estacional"]) for v in errores),
            "resultados_por_anio": errores, "diciembre_2026_alternativa_estacional": estacional}


def costo_externo():
    obs = leer_json(FUENTES / "cotizaciones_externas.json")
    bonos = obs["bonos"]
    origen = date.fromisoformat(bonos["fecha"])
    corto, largo = bonos["cotizaciones"]
    dias = (date(2027, 3, 31) - date(2026, 12, 31)).days
    plazos = [(date.fromisoformat(b["vencimiento"]) - origen).days for b in (corto, largo)]
    peso = (dias - plazos[0]) / (plazos[1] - plazos[0])
    if not 0 <= peso <= 1:
        raise ValueError("El plazo buscado queda por fuera de las cotizaciones")
    margen = corto["margen_pb"] * (1 - peso) + largo["margen_pb"] * peso
    libre = obs["letra_13_semanas"]["rendimiento_inversion_pct"]
    tasa = libre + margen / 100
    r_estrella = 1 + libre / 100 * dias / 365
    interes_de_mercado_pct = tasa * dias / 365
    rf = 1 + INTERES_PAGO_2027T1_PCT / 100
    prima = rf / r_estrella - 1
    cuadrar(r_estrella * (1 + prima), rf)
    bancos = obs["bancos"]
    tasa_bancos = bancos["sofr_90_dias_retrospectiva_pct"] + median(bancos["margenes_comercio_exterior_1_a_3_meses_pb"]) / 100
    servicio = leer_panel("servicio_externo_privado.csv")
    saldos = [servicio[p]["saldo_privado_largo"] for p in sorted(servicio)]
    intereses = sum(servicio[p]["intereses_privados_largo"] for p in sorted(servicio)[1:])
    saldo_medio = mean((a + b) / 2 for a, b in zip(saldos, saldos[1:]))
    return {"dias_2027t1": dias, "plazos_observados_dias": plazos, "peso_bono_abril": peso,
            "tasa_libre_pct_anual_simple": libre, "margen_soberano_90d_pb_anuales": margen,
            "tasa_externa_pct_anual_simple": tasa,
            "interes_trimestral_de_mercado_sin_redondear_pct": interes_de_mercado_pct,
            "interes_pct_2027t1": INTERES_PAGO_2027T1_PCT,
            "factor_r_estrella_trimestral": r_estrella, "factor_rf_heredado": rf,
            "prima_neta_multiplicativa_trimestral": prima,
            "alternativas": {"rendimiento_directo_interpolado_pct_cotizacion": corto["rendimiento_pct"] * (1 - peso) + largo["rendimiento_pct"] * peso,
                             "letra_mas_embig_pct_anual_simple": libre + bonos["embig_colombia_pb"] / 100,
                             "fondeo_bancario_comercio_pct_anual_act360": tasa_bancos,
                             "fondeo_bancario_comercio_interes_pct_90d": tasa_bancos * dias / 360,
                             "saldo_privado_largo_medio_millones_usd": saldo_medio,
                             "intereses_privados_largo_sep25_ago26_millones_usd": intereses,
                             "costo_implicito_privado_largo_12_meses_pct": 100 * intereses / saldo_medio,
                             "cupon_gnc_octubre_usd_pct": 100 * obs["cartera_gnc"]["cupon_medio_usd_fraccion"]}}


def estimar(gnc):
    pii = leer_panel("posicion_internacional_semestral.csv")
    deuda = leer_panel("deuda_externa_por_sector.csv")
    junio, d_jun, agosto = pii["2026-Q2"], deuda["2026-06"], deuda["2026-08"]
    base, desglose = puente(pii, deuda, 2026)
    # Los totales de país del informe del Banco se publican en millones de USD redondeados.
    cuadrar(round(junio["a_total_pais"]), 316853)
    cuadrar(round(junio["p_total_pais"]), 521093)
    legal = nivel(agosto, "priv")
    total_facial = legal + nivel(agosto, "pub")
    proveedores_p = junio["p_proveedores_S1Z"] + sum(agosto[g] - d_jun[g] for g in ("priv_proveedores", "pub_proveedores"))
    proveedores = saldo(junio["a_proveedores_S1Z"], proveedores_p)
    prest_vinculadas = agosto["priv_vinculadas"] + agosto["pub_vinculadas"]
    neto_amplio_sin_activos_id = base["neto"] + proveedores["neto"] - prest_vinculadas
    trm = gnc["puente_externo_billones_cop"]["cambio_cop_por_moneda_al_30_noviembre"]["USD"]
    pib_a = gnc["pib_anual_billones_cop"]
    pib_t = gnc["razones_para_coffee"]["pib_trimestral_antes_de_impuesto_selectivo_billones_cop"]
    neto_cop = base["neto"] * trm / 1e6
    bf_y = neto_cop / pib_t
    bgf_y = gnc["razones_para_coffee"]["sobre_pib_trimestral_del_modelo"]["externa_valorada_en_pesos"]
    cuadrar(bgf_y - bf_y, (gnc["saldos_diciembre_estimados_billones_cop"]["externa_bruta"] - neto_cop) / pib_t)
    return {"fecha_corte": "2026-11-30", "fecha_estado_estimado": "2026-12-31", "primer_pago": "2027-T1",
            "unidad_saldos": "millones de USD equivalentes", "convencion": "Activos menos pasivos, positivo si acreedor",
            "cobertura": "Títulos, préstamos ajenos a inversión directa y depósitos de S122 + S1Z (incluidas empresas públicas).",
            "decisiones": {"instrumentos_acordados": ["titulos_de_deuda", "prestamos_a_terceros", "moneda_y_depositos"],
                "incluir_empresas_publicas_primera_corrida": True,
                "propiedad": "La primera corrida incluye las sociedades públicas financieras y no financieras de S122 y S1Z en ambos lados del balance. El gobierno general y el banco central se contabilizan fuera de este agregado.",
                "tasa": "El pago del bono heredado usa la tasa trimestral acordada para 2027-T1. La tasa de los contratos nuevos se determina por las ecuaciones 52 y 53."},
            "pii_junio": saldo(nivel(junio, "a"), nivel(junio, "p")),
            "diciembre_estimado": base, "diciembre_por_instrumento": desglose,
            "comparacion_historica": validar_puente(pii, deuda),
            "empresas_publicas_y_privadas": {
                "pasivos_estrictamente_privados_agosto_faciales": legal, "pasivos_empresas_publicas_agosto_faciales": nivel(agosto, "pub"),
                "pasivos_totales_agosto_faciales": total_facial, "diferencia_pasivo_puente_pii_menos_facial": base["pasivos"] - total_facial,
                "saldo_privado_si_todos_los_activos_fueran_privados": base["activos"] - legal,
                "fraccion_privada_activos_necesaria_para_neto_cero": legal / base["activos"]},
            "sensibilidad_cobertura": {"proveedores": proveedores, "neto_con_proveedores": base["neto"] + proveedores["neto"],
                "pasivos_vinculadas_identificados_empresas_agosto": prest_vinculadas,
                "activos_vinculadas_pais_junio": junio["a_vinculadas_pais"], "pasivos_vinculadas_pais_junio": junio["p_vinculadas_pais"],
                "neto_con_proveedores_y_vinculadas_rango": [neto_amplio_sin_activos_id, neto_amplio_sin_activos_id + junio["a_vinculadas_pais"]]},
            "unidades_modelo": {"trm_cop_usd": trm, "pib_anual_billones_cop": pib_a, "pib_trimestral_modelo_billones_cop": pib_t,
                "bf_neto_billones_cop": neto_cop, "bf_neto_pct_pib_anual": 100 * neto_cop / pib_a, "z_bf_sobre_y": bf_y,
                "z_bgf_sobre_y": bgf_y, "z_bgf_menos_bf_sobre_y": bgf_y - bf_y},
            "costo_externo": costo_externo()}


if __name__ == "__main__":
    print(json.dumps(estimar(leer_json(CARPETA / "estimacion_deuda_gnc.json")), ensure_ascii=False, indent=2, allow_nan=False))
