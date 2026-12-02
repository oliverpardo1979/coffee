"""Compare the archived 2027 COFFEE equilibrium with the August GNC financial plan."""
import csv
import hashlib
import json

import numpy as np

from resolver_equilibrio_largo_plazo import CARPETA, insumos


ARCHIVO = CARPETA / "inversion_residual"
FUENTE = CARPETA / "fuentes_20261130" / "minhacienda_plan_financiero_2027.json"
TRIMESTRES = [f"2027-T{i}" for i in range(1, 5)]


def leer(ruta):
    return json.loads(ruta.read_text(encoding="utf-8"))


def cuentas_modelo():
    modelo, _, programa, _, _ = insumos()
    return cuentas_trimestrales(ARCHIVO, modelo, programa)


def cuentas_trimestrales(carpeta, modelo, programa):
    verificacion = leer(carpeta / "verificacion.json")
    for nombre in ("referencia.npz", "apertura_2027t1.json", "trayectoria.csv"):
        contenido = (carpeta / nombre).read_bytes()
        if nombre.endswith((".csv", ".json")):
            contenido = contenido.replace(b"\r\n", b"\n")
        huella = hashlib.sha256(contenido).hexdigest()
        if huella != verificacion["sha256"][nombre]:
            raise ValueError(f"El archivo {nombre} difiere de la trayectoria verificada")
    apertura = leer(carpeta / "apertura_2027t1.json")["estado_inicial"]
    with np.load(carpeta / "referencia.npz") as referencia:
        nombres = referencia["nombres"].tolist()
        if nombres != list(modelo.names):
            raise ValueError("Cambió el orden de variables de la referencia")
        niveles = referencia["niveles"][:4]
    d = dict(zip(nombres, niveles.T))
    previos = (niveles[:-1] - modelo.base) / modelo.scales
    rezago = modelo.unpack(np.vstack((modelo.estado_inicial(apertura), previos)))
    v = modelo.derive(d, rezago, oil_factor=programa.dotacion_petrolera_relativa[:4])
    s, p = modelo.s, modelo.p
    iva_interno = d["tau_vat"] * d["pd"] * d["yd"]
    iva_externo = d["tau_vat"] * d["pf"] * v["yf"]
    renta_laboral = d["v"] * ((1 - p["f"]) * s["tau_N_o"] * v["No"] + p["f"] * s["tau_N_l"] * v["Nl"])
    renta_firmas = s["tau_k"] * (v["ddb"] + (d["rk"] - p["delta"] * d["q"]) * rezago["k"] / s["G"])
    renta_dividendos = s["tau_D"] * v["D"]
    selectivo = s["tau_c"] * v["c"]
    compras = v["pdF"] * s["cg"]
    transferencias = np.full(4, s["tl"])
    partidas = {
        "pib_modelo": d["y"], "pib_mercado": d["y"] + selectivo,
        "ingreso": v["rec"], "tributos_explicitos": v["tax"],
        "iva": v["vat_revenue"], "iva_interno": iva_interno, "iva_externo": iva_externo,
        "renta": renta_laboral + renta_firmas + renta_dividendos, "renta_laboral": renta_laboral,
        "renta_firmas": renta_firmas, "renta_dividendos": renta_dividendos,
        "consumo": selectivo, "arancel": s["tau_a"] * v["mcf"] * v["yf"],
        "petroleo": v["recoil"], "suma_fija": np.full(4, s["to"]),
        "primario": v["gp"], "compras": compras, "transferencias_hogares": transferencias,
        "inversion": v["pdF"] * d["ig"], "intereses": v["gb"],
        "interes_interno": (rezago["R"] - 1) * rezago["b"] / (d["Pi"] * s["G"]),
        "interes_externo": (rezago["Rf"] - 1) * d["Z"] * rezago["bgf"] / (s["Pistar"] * s["G"]),
        "gasto": v["gp"] + v["gb"], "balance_primario": -v["dp"], "balance_total": -v["dt"],
    }
    for total, componentes in {
        "iva": ["iva_interno", "iva_externo"], "tributos_explicitos": ["iva", "consumo", "renta", "arancel"],
        "ingreso": ["tributos_explicitos", "petroleo", "suma_fija"],
        "primario": ["compras", "transferencias_hogares", "inversion"],
        "intereses": ["interes_interno", "interes_externo"],
    }.items():
        np.testing.assert_allclose(partidas[total], sum(partidas[k] for k in componentes), rtol=0, atol=1e-12)
    with (carpeta / "trayectoria.csv").open(encoding="utf-8-sig", newline="") as archivo:
        filas = [r for r in csv.DictReader(archivo) if r["periodo"].startswith("2027-")]
    if [r["periodo"] for r in filas] != TRIMESTRES:
        raise ValueError("La trayectoria publicada debe contener los cuatro trimestres de 2027 en orden")
    for rubro, columna in {
        "ingreso": "ingresos_gnc_pct_pib", "primario": "gasto_primario_gnc_pct_pib",
        "intereses": "intereses_gnc_pct_pib", "balance_primario": "balance_primario_pct_pib",
        "balance_total": "balance_total_pct_pib", "iva": "recaudo_iva_pct_pib",
        "inversion": "inversion_publica_ejecutada_pct_pib",
    }.items():
        np.testing.assert_allclose(100 * partidas[rubro] / d["y"], [float(r[columna]) for r in filas], atol=1e-10, rtol=0)
    base = leer(CARPETA / "estimacion_escala_capital.json")["pib_nominal_sa_antes_de_selectivo_billones"]
    escala = base / apertura["y"] * s["G"] ** np.arange(1, 5) * np.cumprod(d["Pi"])
    return {k: v * escala for k, v in partidas.items()}


def cuentas_hacienda():
    fuente = leer(FUENTE)["partidas"]
    cuentas = {k: m for cuadro in fuente.values() for k, m in cuadro.items()}
    cuentas["iva"] = cuentas["iva_interno"] + cuentas["iva_externo"]
    for total, componentes in {
        "ingreso": ["tributarios", "no_tributarios", "fondos", "capital_recursos"],
        "tributarios": list(fuente["tributos"]), "primario": ["funcionamiento", "inversion"],
        "gasto": ["primario", "intereses"], "capital_recursos": ["rendimientos", "excedentes", "reintegros"],
    }.items():
        if abs(cuentas[total] - sum(cuentas[k] for k in componentes)) > 2:
            raise ValueError(f"Las partidas del Ministerio no concilian para {total}")
    if cuentas["tributarios"] != cuentas["dian"] + cuentas["no_dian"]:
        raise ValueError("No concilia el recaudo DIAN y no DIAN")
    for balance, gasto in (("balance_primario", "primario"), ("balance_total", "gasto")):
        if abs(cuentas[balance] - (cuentas["ingreso"] - cuentas[gasto])) > 1:
            raise ValueError(f"El balance del Ministerio excede el margen de redondeo para {balance}")
    return {k: m / 1000 for k, m in cuentas.items()}


def main():
    coffee = cuentas_modelo()
    hacienda = cuentas_hacienda()
    pib_mercado = coffee["pib_mercado"].sum()
    pib_modelo = coffee["pib_modelo"].sum()
    resultado = {
        "unidad": "Billones de pesos corrientes de 2027 (10^12 COP). Balance positivo indica superávit.",
        "trimestres_coffee": TRIMESTRES,
        "denominadores": "La comparación usa el PIB de cada escenario a precios de mercado. En COFFEE se añade el impuesto selectivo al PIB de la regla. El PIB publicado del Ministerio figura en su cuadro 1.1.1.",
        "referencia_coffee": leer(ARCHIVO / "verificacion.json")["referencia_segun_encuesta_a_doce_meses"],
        "fuente_mhcp": str(FUENTE.relative_to(CARPETA).as_posix()),
        "rubros": {},
    }
    for rubro in dict.fromkeys([*coffee, *hacienda]):
        fila = {}
        if rubro in coffee:
            flujos = coffee[rubro]
            fila.update(coffee_trimestres_billones=flujos.round(8).tolist(), coffee_anual_billones=round(float(flujos.sum()), 8),
                        coffee_pct_pib_mercado=round(float(100 * flujos.sum() / pib_mercado), 8),
                        coffee_pct_pib_modelo=round(float(100 * flujos.sum() / pib_modelo), 8))
        if rubro in hacienda:
            fila.update(mhcp_anual_billones=hacienda[rubro], mhcp_pct_pib=round(100 * hacienda[rubro] / hacienda["pib_mercado"], 8))
        if rubro in ("ingreso", "primario", "intereses", "gasto", "balance_primario", "balance_total"):
            fila["diferencia_pp_del_pib"] = round(fila["coffee_pct_pib_mercado"] - fila["mhcp_pct_pib"], 6)
        resultado["rubros"][rubro] = fila
    resultado["interpretacion"] = [
        "IVA, renta, arancel, selectivo e inversión se yuxtaponen como conceptos afines con bases, perímetros o criterios de registro distintos. El IVA interno/externo de COFFEE se clasifica por bien y el de Hacienda por lugar de recaudo.",
        "La renta laboral, de firmas/capital y sobre dividendos suma la partida renta de COFFEE. Se excluyen la participación estatal en el petróleo y el gravamen de suma fija. Este último agrupa tributos y recursos no tributarios sin asignación observable por concepto.",
        "Las compras de consumo e inversión de COFFEE son usos finales. La transferencia explícita se limita a los hogares restringidos. Funcionamiento del GNC incluye transferencias. Las partidas terminadas en _pgn son apropiaciones del PGN, con cobertura propia.",
    ]
    (ARCHIVO / "comparacion_mhcp_2027.json").write_text(json.dumps(resultado, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
