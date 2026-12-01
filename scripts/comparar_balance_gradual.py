"""Resolve both fiscal calendars from 2026-T4 and compare the verified primary balances."""
import argparse
import csv
import hashlib
from dataclasses import fields
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np

from coffee_long_run_equilibrium import HORIZONTES, TOL_ECUACIONES, TOL_SENDA, resolver_largo_plazo
from diagnosticar_cierre_fiscal import presupuesto_terminal
from programa_fiscal_2027 import CARPETA, guardar_json, leer_json
from resolver_equilibrio_largo_plazo import insumos, observables, trimestre


PASOS = (.0125, .025, .0375, .05)
CASOS = ("anterior", "gradual_A", "gradual_B")


def aproximacion(modelo, referencia, fechas):
    """Starting iterates for two roots. No equation, exogenous input or initial state changes."""
    guess = np.tile(referencia, (HORIZONTES[0], 1))
    def desplazar(t, nombre, variacion_log):
        j = modelo.index[nombre]
        nivel = modelo.base[j] + modelo.scales[j]*guess[t, j]
        guess[t, j] = (nivel*np.exp(variacion_log) - modelo.base[j])/modelo.scales[j]

    for t in fechas:
        for nombre, amplitud in (("mc", .5), ("yd", .08), ("v", .05), ("md", .10), ("Pi", .06), ("pid", .06)):
            desplazar(t, nombre, amplitud)
        if t > 0:
            desplazar(t-1, "mc", -.65)
    return guess


def calendario(modelo, estado, programa, referencia, fechas=()):
    guess = aproximacion(modelo, referencia, fechas) if fechas else None
    x, fijo, _, control, extension, prueba = resolver_largo_plazo(
        modelo, estado, programa, referencia, aproximacion_inicial=guess)
    p = programa.hasta(len(x))
    final = type(p)(**{f.name: getattr(p, f.name)[-1] for f in fields(p)})
    previo = modelo.unpack(np.vstack((modelo.estado_inicial(estado), x[:-1])))
    d, s = modelo.unpack(x), modelo.unpack(fijo)
    series = observables(modelo, previo, d, modelo.derive(d, previo, oil_factor=p.dotacion_petrolera_relativa), p, estado)
    largo = observables(modelo, s, s, modelo.derive(s, s, oil_factor=final.dotacion_petrolera_relativa), final, estado)
    presupuesto = presupuesto_terminal(modelo, fijo[None, :], final)
    if abs(presupuesto["excedente_para_amortizar_deuda_pp"]) > 100*TOL_ECUACIONES:
        raise ValueError("El balance primario terminal no estabiliza las deudas")
    # y is real GDP in CPI units per unit of trend. Restore trend and actual CPI to sum nominal flows.
    pib_2027 = d["y"][:4] * modelo.s["G"]**np.arange(1, 5) * np.cumprod(d["Pi"][:4])
    pesos = pib_2027 / pib_2027.sum()
    informe = dict(balance_primario_anual_2027_pct_pib=float(pesos @ series["balance_primario_pct_pib"][:4]),
                   ponderaciones_pib_nominal_2027=pesos.tolist(),
                   trimestres_2027=[{k: float(v[t]) for k, v in series.items()} for t in range(4)],
                   estacionario=largo, presupuesto_estacionario=presupuesto, comparacion_horizontes=extension,
                   verificacion_del_fijo_y_del_enlace=prueba, residuos_por_ecuacion=control["residuos_por_ecuacion"],
                   identidades=control["identidades"], minimos_de_dominio=control["minimos"])
    return dict(datos=informe, niveles=np.column_stack([d[k] for k in modelo.names]),
                fijo=np.array([s[k] for k in modelo.names]), series=series)


def graficar(filas, destino):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.ticker import FuncFormatter

    fig, ax = plt.subplots(figsize=(8.4, 4.4), layout="constrained")
    t = np.arange(9)
    colores = ("#73523c", "#12648a", "#187260")
    etiquetas = ("Cinco puntos desde T1", "Gradual · equilibrio A", "Gradual · equilibrio B")
    for caso, color, etiqueta, marca, estilo in zip(CASOS, colores, etiquetas, ("s", "o", "^"), ("--", "-", ":")):
        ax.plot(t, [r["balance_"+caso] for r in filas[:9]], color=color, lw=2, ls=estilo,
                marker=marca, ms=5, label=etiqueta)
    ax.set_title("Balance primario del Gobierno Nacional Central", loc="left", fontsize=14, pad=11)
    ax.set_ylabel("% del PIB del trimestre")
    ax.set_xticks(t, [r["periodo"].replace("-", "\n") for r in filas[:9]])
    ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:g}".replace(".", ",")))
    ax.axhline(0, color="#53606a", lw=.9)
    ax.grid(axis="y", color="#dbe1e3", lw=.7)
    ax.set_axisbelow(True)
    ax.spines[["right", "top"]].set_visible(False)
    ax.legend(frameon=False, loc="lower right", fontsize=9)
    fig.savefig(destino, dpi=165, facecolor="white")
    plt.close(fig)


def ejecutar(destino):
    modelo, estado, inmediato, referencia, _ = insumos()
    _, estado_gradual, gradual, referencia_gradual, _ = insumos(mejora_balance_2027=PASOS)
    if estado != estado_gradual or not np.array_equal(referencia, referencia_gradual):
        raise ValueError("La comparación requiere el mismo cierre y la misma calibración")
    for f in fields(inmediato):
        a, b = getattr(inmediato, f.name), getattr(gradual, f.name)
        np.testing.assert_array_equal(a[3:] if f.name == "deficit_tendencial" else a,
                                      b[3:] if f.name == "deficit_tendencial" else b)
    casos = dict(anterior=calendario(modelo, estado, inmediato, referencia),
                 gradual_A=calendario(modelo, estado, gradual, referencia, (4,)),
                 gradual_B=calendario(modelo, estado, gradual, referencia, (4, 0)))
    publicado = CARPETA/"solucion_equilibrio_2027.npz"
    huella = hashlib.sha256(publicado.read_bytes()).hexdigest()
    if huella != leer_json(CARPETA/"equilibrio_largo_plazo_2027.json")["sha256"][publicado.name]:
        raise ValueError("La solución anterior difiere del archivo documentado")
    with np.load(publicado, allow_pickle=False) as archivo:
        np.testing.assert_array_equal(archivo["nombres"], modelo.names)
        original = casos["anterior"]
        diferencia = max(np.max(np.abs((original["niveles"]-archivo["valores"])/modelo.scales)),
                         np.max(np.abs((original["fijo"]-archivo["estacionario"])/modelo.scales)))
    if diferencia > TOL_SENDA:
        raise ValueError("El calendario inmediato no reproduce el equilibrio publicado")
    if np.max(abs(casos["gradual_A"]["niveles"][:4]-casos["gradual_B"]["niveles"][:4])) < TOL_SENDA:
        raise ValueError("Las dos aproximaciones devolvieron la misma trayectoria")

    cierre = -100*estado["deficit_primario"]
    filas = [dict(periodo="2026-T4", **{"balance_"+k: cierre for k in CASOS})]
    for t in range(40):
        fila = dict(periodo=trimestre(t))
        for k, caso in casos.items():
            fila["balance_"+k] = caso["series"]["balance_primario_pct_pib"][t]
            fila["meta_"+k] = caso["series"]["meta_balance_primario_pct_pib"][t]
        filas.append(fila)
    filas.append(dict(periodo="Largo plazo",
                      **{"balance_"+k: v["datos"]["estacionario"]["balance_primario_pct_pib"] for k, v in casos.items()},
                      **{"meta_"+k: v["datos"]["estacionario"]["meta_balance_primario_pct_pib"] for k, v in casos.items()}))
    informe = dict(equilibrios_verificados=True, estados_heredados=estado, pago="íntegro", choques_nuevos=False,
                   balance_primario_2026t4_pct_pib=cierre,
                   suplemento_anterior_2027_pp=[5.]*4, suplemento_gradual_2027_pp=[100*x for x in PASOS],
                   suplemento_comun_2028_pp=[3.75, 2.50, 1.25, 0.], suplemento_desde_2029_pp=0.,
                   unidad_balance="Porcentaje del PIB nominal del mismo período.",
                   solucion_anterior_sha256=huella, diferencia_maxima_reproduccion_anterior=float(diferencia),
                   casos={k: v["datos"] for k, v in casos.items()})
    destino.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=destino) as temp:
        ruta = Path(temp)
        campos = ["periodo", *("balance_"+k for k in CASOS), *("meta_"+k for k in CASOS)]
        with (ruta/"comparacion.csv").open("w", newline="", encoding="utf-8") as f:
            tabla = csv.DictWriter(f, fieldnames=campos, lineterminator="\n")
            tabla.writeheader()
            tabla.writerows(filas)
        np.savez_compressed(ruta/"soluciones.npz", nombres=np.array(modelo.names),
                            **{k: casos[k]["niveles"] for k in CASOS[1:]},
                            **{"fijo_"+k: casos[k]["fijo"] for k in CASOS[1:]})
        graficar(filas, ruta/"balance_primario.png")
        informe["sha256"] = {f.name: hashlib.sha256(f.read_bytes()).hexdigest() for f in sorted(ruta.iterdir())}
        guardar_json(ruta/"verificacion.json", informe)
        for f in ruta.iterdir():
            f.replace(destino/f.name)
    return informe


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--salida", type=Path, default=CARPETA/"ajuste_gradual")
    resultado = ejecutar(parser.parse_args().salida)
    for nombre, datos in resultado["casos"].items():
        print(nombre, "balance primario anual de 2027 (% del PIB):", round(datos["balance_primario_anual_2027_pct_pib"], 4))
