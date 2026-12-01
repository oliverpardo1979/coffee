"""Employer compensation per employee-hour and like-for-like CPI forecast horizons."""
import argparse
import calendar
import csv
from pathlib import Path
from statistics import mean, median

from estimar_estados_heredados_2026t4 import (
    BASE, FUENTES, HISTORIA, ROOT, TRIMESTRES, factores_estacionales,
    leer_csv, leer_json, media_trimestral, salario_horario,
)


ARCHIVO_HORAS = "asalariados_y_horas_mensuales.csv"
SERIES_OIT = (
    ("EMP_TEMP_SEX_STE_NB", "STE_AGGREGATE_EES", "asalariados_miles"),
    ("HOW_XEES_SEX_ECO_NB", "ECO_SECTOR_TOTAL", "horas_efectivas_semanales_por_asalariado"),
)
MESES = tuple(f"{a}-{m:02d}" for a in (*HISTORIA, 2026) for m in range(1, 13)
              if (a, m) <= (2026, 9))


def extraer(archivos, destino):
    """Read the two original ILOSTAT bulk files for Colombia and freeze the matched sample."""
    panel = {mes: {} for mes in MESES}
    for ruta, (serie, clase, campo) in zip(archivos, SERIES_OIT, strict=True):
        with ruta.open(encoding="utf-8-sig", newline="") as f:
            for fila in csv.DictReader(f):
                mes = fila["time"].replace("M", "-")
                if (mes not in panel or (fila["ref_area"], fila["source"], fila["indicator"], fila["sex"],
                        fila["classif1"]) != ("COL", "BA:358", serie, "SEX_T", clase)):
                    continue
                marca_esperada = "B" if mes == "2022-01" else ""
                if campo in panel[mes] or fila["obs_status"] != marca_esperada or float(fila["obs_value"]) <= 0:
                    raise ValueError(f"Observación duplicada, marcada o inválida en {serie}, {mes}")
                panel[mes][campo] = fila["obs_value"]
                panel[mes]["marca_oit"] = marca_esperada
    campos = [s[-1] for s in SERIES_OIT]
    campos.append("marca_oit")
    if any(set(fila) != set(campos) for fila in panel.values()):
        raise ValueError("Las series no cubren todos los mismos meses")
    with destino.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["mes", *campos], lineterminator="\n")
        w.writeheader()
        w.writerows(dict(mes=mes, **fila) for mes, fila in panel.items())


def ipc_cierre():
    serie = {m: d["ipc_nacional_dic2018_100"] for m, d in leer_csv("ipc_nacional_mensual.csv", "mes").items()}
    escala = leer_json(FUENTES.parent / "estimacion_escala_capital.json")
    serie.update({f"2026-{m}": v for m, v in zip((10, 11, 12), escala["ipc_oct_nov_dic"], strict=True)})
    return serie


def medir(estado_estacionario, ipc):
    with (FUENTES / ARCHIVO_HORAS).open(encoding="utf-8", newline="") as f:
        filas = list(csv.DictReader(f))
    panel = {r["mes"]: {s[-1]: float(r[s[-1]]) for s in SERIES_OIT} for r in filas}
    if len(filas) != len(MESES) or set(panel) != set(MESES):
        raise ValueError("Cobertura incorrecta en el panel de horas")
    datos = leer_json(FUENTES / "series_estados_heredados.json")
    real, horas, nominal = {}, {}, {}
    for a in (*HISTORIA, 2026):
        for q in TRIMESTRES:
            if (a, q) > (2026, 2):  # Last national-accounts D.1 at the information cutoff.
                continue
            t = f"{a}-T{q}"
            horas[t] = sum(panel[f"{a}-{m:02d}"]["asalariados_miles"]
                           * panel[f"{a}-{m:02d}"]["horas_efectivas_semanales_por_asalariado"]
                           * calendar.monthrange(a, m)[1] / 7 for m in range(3*q-2, 3*q+1))
            nominal[t] = datos["remuneracion_asalariados_gasto_s1_mm_cop"][t] * 1e6 / horas[t]
            real[t] = nominal[t] / (media_trimestral(ipc, a, q) / 100)
    factores = factores_estacionales(real)
    sa = {t: v / factores[int(t[-1])] for t, v in real.items()}
    ingreso, _, _ = salario_horario(datos, ipc)
    g = estado_estacionario["G"]
    por_base = {}
    for clave, anios in (("2017_2019", BASE), ("2019", (2019,)), ("2022_2025", (2022, 2023, 2024, 2025))):
        base_t2 = mean(sa[f"{a}-T{q}"] * g**(4*(2026-a)+2-q) for a in anios for q in TRIMESTRES)
        w2 = estado_estacionario["w"] * sa["2026-T2"] / base_t2
        por_base[clave] = {f"2026-T{q}": w2 * ingreso[q] / ingreso[2] / g**(q-2) for q in (2, 3, 4)}
    w = por_base["2017_2019"]
    piw = g * w["2026-T4"] / w["2026-T3"] * media_trimestral(ipc, 2026, 4) / media_trimestral(ipc, 2026, 3)
    return dict(ultimo_d1="2026-T2", d1_miles_de_millones_cop=datos["remuneracion_asalariados_gasto_s1_mm_cop"]["2026-T2"],
                horas_asalariadas_millones=horas["2026-T2"]/1000, costo_por_hora_pesos_corrientes=nominal["2026-T2"],
                costo_por_hora_real_sa_pesos_dic2018={f"2026-T{q}": sa["2026-T2"]*ingreso[q]/ingreso[2] for q in (2,3,4)},
                factores_estacionales_costo=factores, ingreso_asalariado_real_sa_pesos_dic2018=ingreso,
                w_por_referencia=por_base, piw_implicita=piw)


def comparar_ipc(factores, ipc, referencias):
    """Quarter-average CPI in the model. Calendar-year means need no monthly bridge."""
    precio = media_trimestral(ipc, 2026, 4)
    indice = []
    for pi in factores[:4]:
        precio *= float(pi)
        indice.append(precio)
    comparacion = {}
    for clave, dato in referencias.items():
        mes = dato["mes"]
        if mes is None:
            prediccion = 100*(mean(indice)/mean(media_trimestral(ipc, 2026, q) for q in TRIMESTRES)-1)
            minimo = maximo = prediccion
        else:
            q = (mes-1)//3 + 1
            puentes = [ipc[f"{a}-{mes:02d}"]/media_trimestral(ipc, a, q) for a in HISTORIA]
            def variacion(puente):
                return 100*(indice[q-1]*puente/ipc[f"2026-{mes:02d}"]-1)
            prediccion, minimo, maximo = map(variacion, (median(puentes), min(puentes), max(puentes)))
        comparacion[clave] = dict(fuente_pct=dato["valor_pct"], modelo_pct=prediccion,
                                  diferencia_pp=prediccion-dato["valor_pct"],
                                  minimo_segun_puente_pct=minimo, maximo_segun_puente_pct=maximo)
    return comparacion


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--extraer", nargs=2, type=Path, metavar=("EMPLEO_CSV", "HORAS_CSV"))
    args = parser.parse_args()
    if args.extraer:
        extraer(args.extraer, FUENTES / ARCHIVO_HORAS)
    else:
        s = leer_json(ROOT / "outputs/steady_state_g26_r31/solution.json")["state"]
        print(medir(s, ipc_cierre())["w_por_referencia"])
