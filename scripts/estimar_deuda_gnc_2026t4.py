"""Reconstruye los saldos del GNC a diciembre con la información del 30-11-2026."""
import argparse
import csv
import hashlib
import json
from math import isclose
from pathlib import Path
from statistics import median, quantiles

CARPETA = Path(__file__).resolve().parents[1] / "outputs/coffee_original_2026t4"
FUENTES = CARPETA / "fuentes_20261130"
ANIOS = (2017, 2018, 2019, 2022, 2023, 2024, 2025)
FILAS_DGPM = {
    "bruta": 5, "interna": 6, "externa": 7, "interna_financiera": 9,
    "pagares": 11, "cuentas_por_pagar": 12, "cuenta_unica_nacional": 14,
    "activos": 16, "activos_internos": 17, "activos_externos": 18, "neta": 19,
}
HUELLAS = (
    "9bebebe1591136d7a9ee2ad9f2a11b32f760c8dfe36f846f5771437d23bc5b66",
    "5a76ce1a54beeabd75e4e9f4affe8567bc5d898b53978fc873784802037b6a27",
    "e3ed9cb527f3b71787712749b5c17aef2b38d28055612eec0fe114c7ba1d0573",
)


def leer_json(ruta):
    return json.loads(ruta.read_text(encoding="utf-8"))


def guardar_json(ruta, datos):
    ruta.write_text(json.dumps(datos, indent=2, ensure_ascii=False, allow_nan=False) + "\n",
                    encoding="utf-8", newline="\n")


def cuadrar(obtenido, esperado):
    if not isclose(obtenido, esperado, rel_tol=1e-9, abs_tol=1e-7):
        raise ValueError(f"No concilian las fuentes: {obtenido} y {esperado}")


def extraer_originales(dgpm, septiembre, octubre):
    import openpyxl
    import xlrd

    for archivo, esperado in zip((dgpm, septiembre, octubre), HUELLAS, strict=True):
        if hashlib.sha256(archivo.read_bytes()).hexdigest() != esperado:
            raise ValueError(f"Edición distinta del corte documentado: {archivo}")
    hoja = openpyxl.load_workbook(dgpm, read_only=True, data_only=True)["GNC"]
    filas = list(hoja.iter_rows(max_row=19, max_col=79, values_only=True))
    with (FUENTES / "deuda_gnc_trimestral.csv").open("w", encoding="utf-8", newline="") as f:
        tabla = csv.writer(f, lineterminator="\n")
        tabla.writerow(["periodo", *FILAS_DGPM])
        for columna, fecha in enumerate(filas[3]):
            if not isinstance(fecha, str) or "-" not in fecha:
                continue
            anio, trimestre = fecha.split("-")
            if int(anio) >= 2017:
                t = ("I", "II", "III", "IV").index(trimestre) + 1
                # La DGPM publica miles de millones de COP. El extracto usa billones.
                tabla.writerow([f"{anio}-T{t}", *(filas[n-1][columna] / 1000 for n in FILAS_DGPM.values())])
    perfiles = {}
    for archivo in (septiembre, octubre):
        libro = xlrd.open_workbook(archivo, on_demand=True)
        hoja = libro.sheet_by_name("Resumen-Total")
        fecha = xlrd.xldate_as_datetime(hoja.cell_value(8, 2), libro.datemode).date()
        perfiles[fecha.isoformat()] = {
            "interna_billones_cop": hoja.cell_value(14, 2) / 1e6,
            "externa_billones_cop": hoja.cell_value(14, 4) / 1e6,
            "total_billones_cop": hoja.cell_value(14, 6) / 1e6,
            "externa_millones_usd_equivalentes": {m: hoja.cell_value(fila-1, 4)
                for m, fila in (("USD", 23), ("EUR", 24), ("CHF", 25), ("COP", 27))},
            "cop_por_usd": hoja.cell_value(10, 4), "eur_por_usd": hoja.cell_value(8, 4),
            "chf_por_usd": hoja.cell_value(8, 7),
            "amortizacion_externa_resto_2026_millones_usd": libro.sheet_by_name("Resumen Externa").cell_value(14, 15),
        }
    guardar_json(FUENTES / "perfiles_deuda_gnc.json", perfiles)


def estimar(estado, fiscal):
    with (FUENTES / "deuda_gnc_trimestral.csv").open(encoding="utf-8", newline="") as archivo:
        historia = {f["periodo"]: {k: float(f[k]) for k in FILAS_DGPM} for f in csv.DictReader(archivo)}
    if set(historia) != {f"{a}-T{t}" for a in range(2017, 2027) for t in range(1, 5) if (a,t) < (2026,4)}:
        raise ValueError("La historia de deuda debe cubrir 2017-T1 a 2026-T3.")
    for f in historia.values():
        cuadrar(f["bruta"], f["interna"] + f["externa"])
        cuadrar(f["interna"], f["interna_financiera"] + f["pagares"] + f["cuentas_por_pagar"])
        cuadrar(f["activos"], f["activos_internos"] + f["activos_externos"])
        cuadrar(f["neta"], f["bruta"] - f["activos"])
    sep = historia["2026-T3"]
    perfiles = leer_json(FUENTES / "perfiles_deuda_gnc.json")
    sep_irc, oct_irc = (perfiles[k] for k in ("2026-09-30", "2026-10-31"))
    for f in perfiles.values():
        cuadrar(f["total_billones_cop"], f["interna_billones_cop"] + f["externa_billones_cop"])
        cuadrar(f["externa_billones_cop"], sum(f["externa_millones_usd_equivalentes"].values()) * f["cop_por_usd"] / 1e6)
    brecha = sep["interna"] - sep_irc["interna_billones_cop"]
    cuadrar(brecha, sep["cuentas_por_pagar"] - sep["cuenta_unica_nacional"])
    cuadrar(sep["externa"], sep_irc["externa_billones_cop"])
    cierre = estado["gnc_trimestre_estimado_sin_desestacionalizar"]
    pib_anual = cierre["pib_nominal_2026_miles_de_millones_cop"] / 1000
    pib_t4 = cierre["pib_nominal_t4_miles_de_millones_cop"] / 1000
    neta = pib_anual * estado["gnc_anual_proyeccion_carf_sin_ley"]["deuda_neta_cierre_pct_pib_anual"] / 100

    # Los factores por componente preservan la escala del saldo vigente en septiembre.
    componentes = ("activos_internos", "activos_externos", "interna")
    factores = {a: {k: historia[f"{a}-T4"][k] / historia[f"{a}-T3"][k] for k in componentes} for a in ANIOS}
    medianas = {k: median(f[k] for f in factores.values()) for k in componentes}
    activos_i = sep["activos_internos"] * medianas["activos_internos"]
    activos_e = sep["activos_externos"] * medianas["activos_externos"]
    activos = activos_i + activos_e
    bruta = neta + activos

    with (FUENTES / "observaciones.csv").open(encoding="utf-8", newline="") as archivo:
        (trm,) = [float(f["valor"]) for f in csv.DictReader(archivo) if f["serie"] == "trm_fin_mes" and f["hasta"] == "2026-11-30"]
    externos = leer_json(FUENTES / "supuestos_deuda_gnc.json")
    usd_eur = externos["bce_2026_11_30"]["usd_por_eur"]
    chf_eur = externos["bce_2026_11_30"]["chf_por_eur"]
    cant = oct_irc["externa_millones_usd_equivalentes"]
    principal = {"USD": cant["USD"], "EUR": cant["EUR"] * oct_irc["eur_por_usd"],
                 "CHF": cant["CHF"] * oct_irc["chf_por_usd"], "COP": cant["COP"] * oct_irc["cop_por_usd"]}
    cop_por_unidad = {"USD": trm, "EUR": trm * usd_eur, "CHF": trm * usd_eur / chf_eur, "COP": 1.0}
    revalorado = {m: p * cop_por_unidad[m] / 1e6 for m, p in principal.items()}
    amortizacion = oct_irc["amortizacion_externa_resto_2026_millones_usd"] * trm / 1e6
    desembolso = externos["kfw_proyectado_millones_eur"] * cop_por_unidad["EUR"] / 1e6
    externa = sum(revalorado.values()) + desembolso - amortizacion
    interna = bruta - externa
    saldos = {"interna_bruta": interna, "externa_bruta": externa, "bruta_total": bruta, "activos_internos": activos_i,
              "activos_externos": activos_e, "activos_totales": activos, "neta": neta}
    cuadrar(interna + externa - activos, neta)
    # Correspondencia con el PIB de gasto usado para reconstruir las ventas de la ec. 43.
    pib_modelo = pib_t4 - fiscal["iva"]["impuesto_selectivo_consumo_aproximado_por_trimestre"][-1] / 1000
    cocientes = {"interna": interna / pib_modelo, "externa_valorada_en_pesos": externa / pib_modelo,
                 "total": bruta / pib_modelo}
    cuadrar(cocientes["total"], cocientes["interna"] + cocientes["externa_valorada_en_pesos"])
    activos_pareados = [sum(sep[k] * f[k] for k in ("activos_internos", "activos_externos")) for f in factores.values()]
    q1, _, q3 = quantiles(activos_pareados, n=4, method="inclusive")
    return {
        "cierre": "2026-T4", "corte_informacion": "2026-11-30", "pib_anual_billones_cop": pib_anual,
        "pib_trimestral_dane_billones_cop": pib_t4, "septiembre_dgpm_billones_cop": sep,
        "diferencia_interna_dgpm_menos_irc_septiembre_billones_cop": brecha, "factores_t4_sobre_t3": factores,
        "medianas_factores_t4_sobre_t3": medianas, "saldos_diciembre_estimados_billones_cop": saldos,
        "porcentajes_pib_anual": {k: 100 * v / pib_anual for k, v in saldos.items()},
        "puente_externo_billones_cop": {"octubre": oct_irc["externa_billones_cop"], "principal_octubre_millones_moneda_original": principal,
            "cambio_cop_por_moneda_al_30_noviembre": cop_por_unidad, "octubre_revalorado_por_moneda": revalorado,
            "efecto_valoracion": sum(revalorado.values()) - oct_irc["externa_billones_cop"],
            "amortizaciones_proyectadas": amortizacion, "desembolsos_proyectados_kfw": desembolso, "diciembre": externa},
        "sensibilidad": {"activos_diciembre_con_pares_historicos_billones": dict(zip(ANIOS, activos_pareados, strict=True)),
            "activos_cuartiles_25_75_billones": [q1, q3], "bruta_cuartiles_activos_pct_pib_anual": [100 * (neta + a) / pib_anual for a in (q1, q3)],
            "bruta_con_activos_fijos_en_septiembre_pct_pib_anual": 100 * (neta + sep["activos"]) / pib_anual,
            "externa_sin_nuevos_giros_kfw_billones": externa - desembolso,
            "variacion_externa_por_depreciacion_1pct_con_cruces_fijos_billones": .01 * (externa - revalorado["COP"]),
            "interna_segun_mediana_historica_sin_anclar_neta_billones": sep["interna"] * medianas["interna"]},
        "razones_para_coffee": {"pib_trimestral_antes_de_impuesto_selectivo_billones_cop": pib_modelo,
            "sobre_pib_trimestral_del_modelo": cocientes, "bruta_sobre_pib_trimestral_dane": bruta / pib_t4,
            "cobertura": "Deuda bruta fiscal del GNC como aproximación a los dos bonos agregados. La clasificación de Hacienda no identifica la residencia de cada tenedor ni la tasa contractual de cada pasivo."},
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--extraer", nargs=3, type=Path, metavar=("DGPM", "IRC_SEP", "IRC_OCT"))
    parser.add_argument("--salida", type=Path)
    args = parser.parse_args()
    if args.extraer:
        extraer_originales(*args.extraer)
    resultado = estimar(leer_json(CARPETA / "estado_2026t4.json"), leer_json(CARPETA / "estimacion_balance_iva.json"))
    if args.salida:
        guardar_json(args.salida, resultado)
    else:
        print(json.dumps(resultado, indent=2, ensure_ascii=False, allow_nan=False))
