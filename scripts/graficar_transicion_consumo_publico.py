"""Quarterly paths and annual aggregates for the two public-consumption calibrations."""
import csv

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.lines import Line2D
from matplotlib.ticker import FuncFormatter, MaxNLocator

from medir_salario_por_hora_2026t4 import leer_json, media_trimestral
from resolver_equilibrio_largo_plazo import CARPETA, trimestre
from resolver_transicion_consumo_publico import ANTERIOR, DESTINO, contexto, series_gasto


FISCALES = [
    ("consumo_publico_pct_pib_mercado", "Consumo público", "% del PIB"),
    ("inversion_publica_pct_pib_mercado", "Inversión pública", "% del PIB"),
    ("ingresos_pct_pib_mercado", "Ingresos", "% del PIB"),
    ("gasto_primario_pct_pib_mercado", "Gasto primario", "% del PIB"),
    ("balance_primario_pct_pib_mercado", "Balance primario", "% del PIB"),
    ("balance_total_pct_pib_mercado", "Balance total", "% del PIB"),
    ("tarifa_iva_efectiva_pct", "Tarifa efectiva del IVA", "% de las ventas antes de IVA"),
    ("deuda_bruta_pct_cuatro_pib_mercado", "Deuda pública bruta", "% de cuatro veces el PIB trimestral"),
]
MACRO = [
    ("pib_indice", "PIB deflactado por IPC", "índice, 2026-T4 = 100"),
    ("consumo_privado_pct_pib_mercado", "Consumo privado", "% del PIB"),
    ("cambio_real_indice", "Tasa de cambio real", "índice, 2026-T4 = 100 · alza = depreciación"),
    ("inversion_privada_pct_pib_mercado", "Inversión privada", "% del PIB"),
    ("inflacion_interanual_pct", "Inflación", "% frente al mismo trimestre del año anterior"),
    ("politica_efectiva_anual_pct", "Tasa de política monetaria", "% efectivo anual"),
]


def apertura(estado, ipc, inv_cierre):
    cierre = leer_json(CARPETA / "estado_2026t4.json")["gnc_trimestre_estimado_sin_desestacionalizar"]
    pib_interno = leer_json(CARPETA / "estimacion_capital.json")["pib_nominal_coffee_trimestral_2026t4"]
    conversion = pib_interno / (cierre["pib_nominal_t4_miles_de_millones_cop"] / 1000)
    fisco = leer_json(DESTINO / "conciliacion_t1.json")["cierre_gnc_2026t4"]["estimacion_t4_ajustada_pct_pib"]
    return dict(pib_indice=100., cambio_real_indice=100., tarifa_iva_efectiva_pct=100*estado["tau_vat"],
                politica_efectiva_anual_pct=100*(estado["R"]**4-1),
                inflacion_interanual_pct=100*(media_trimestral(ipc, 2026, 4)/media_trimestral(ipc, 2025, 4)-1),
                balance_primario_pct_pib_mercado=fisco["balance_primario"], ingresos_pct_pib_mercado=fisco["ingresos"],
                gasto_primario_pct_pib_mercado=fisco["gasto_primario"], inversion_publica_pct_pib_mercado=100*conversion*inv_cierre,
                deuda_bruta_pct_cuatro_pib_mercado=25*conversion*(estado["b"]+estado["Z"]*estado["bgf"])/estado["y"])


def panel(modelo, carpeta, programa, ipc, estado, inicio, n=40):
    with np.load(carpeta / "referencia.npz") as archivo:
        if archivo["nombres"].tolist() != modelo.names:
            raise ValueError("El archivo usa otro orden de variables")
        x = (archivo["niveles"][:n] - modelo.base) / modelo.scales
        fijo = (archivo["estacionario"] - modelo.base) / modelo.scales
    d = modelo.unpack(x)
    lag = modelo.unpack(np.vstack((modelo.estado_inicial(estado), x[:-1])))
    v = modelo.derive(d, lag, oil_factor=programa.dotacion_petrolera_relativa[:n])
    mercado = series_gasto(modelo, d, v)
    tendencia = modelo.s["G"]**np.arange(1, n+1)
    precios = np.cumprod(d["Pi"])
    ipc_2026 = np.array([media_trimestral(ipc, 2026, q) for q in range(1, 5)])
    niveles_ipc = np.r_[ipc_2026, precios*ipc_2026[-1]]
    pib_real = d["y"]*tendencia
    pib_nominal = (d["y"]+modelo.s["tau_c"]*v["c"])*tendencia*precios
    series = dict(mercado, pib_indice=100*pib_real/estado["y"], tarifa_iva_efectiva_pct=100*d["tau_vat"],
                  cambio_real_indice=100*d["Z"]/estado["Z"],
                  inflacion_interanual_pct=100*(niveles_ipc[4:]/niveles_ipc[:-4]-1),
                  politica_efectiva_anual_pct=100*(d["R"]**4-1))
    s = modelo.unpack(fijo)
    largo = dict(series_gasto(modelo, s, modelo.derive(s, s, oil_factor=programa.dotacion_petrolera_relativa[-1])),
                 cambio_real_indice=100*s["Z"]/estado["Z"], tarifa_iva_efectiva_pct=100*s["tau_vat"],
                 inflacion_interanual_pct=100*(s["Pi"]**4-1), politica_efectiva_anual_pct=100*(s["R"]**4-1))
    # The level with trend has no finite stationary value.
    trimestres = [dict(periodo="2026-T4", **inicio)]
    trimestres += [dict(periodo=trimestre(t), **{k:a[t] for k,a in series.items()}) for t in range(n)]
    trimestres.append(dict(periodo="Largo plazo", **largo))
    anuales = []
    pib_real_previo = sum(estado[k]*modelo.s["G"]**i for k,i in zip(("y3","y2","y1","y"), range(-3,1)))
    for t in range(0, n, 4):
        sel = slice(t, t+4)
        fin = t+3
        anual = {k:np.average(a[sel], weights=pib_nominal[sel]) for k,a in mercado.items() if k.endswith("pct_pib_mercado")}
        deuda = (d["b"][fin]+d["Z"][fin]*d["bgf"][fin])*tendencia[fin]*precios[fin]
        anual.update(anio=2027+t//4, deuda_bruta_cierre_pct_pib_anual=100*deuda/pib_nominal[sel].sum(),
                     crecimiento_pib_deflactado_ipc_anual_pct=100*(pib_real[sel].sum()/pib_real_previo-1),
                     inflacion_t4_interanual_pct=series["inflacion_interanual_pct"][fin],
                     politica_t4_efectiva_anual_pct=series["politica_efectiva_anual_pct"][fin],
                     iva_efectivo_t4_pct=series["tarifa_iva_efectiva_pct"][fin], cambio_real_t4_indice=series["cambio_real_indice"][fin])
        anuales.append(anual)
        pib_real_previo = pib_real[sel].sum()
    np.testing.assert_allclose(mercado["ingresos_pct_pib_mercado"]-mercado["gasto_primario_pct_pib_mercado"],
                               mercado["balance_primario_pct_pib_mercado"], atol=1e-11, rtol=0)
    np.testing.assert_allclose(mercado["balance_primario_pct_pib_mercado"]-mercado["intereses_pct_pib_mercado"],
                               mercado["balance_total_pct_pib_mercado"], atol=1e-11, rtol=0)
    return trimestres, anuales


def guardar_csv(nombre, resultados, clave):
    filas = [dict(calibracion=cal, **fila) for cal, observaciones in resultados.items() for fila in observaciones]
    campos = ["calibracion", clave, *dict.fromkeys(k for fila in filas for k in fila if k not in ("calibracion", clave))]
    with (DESTINO / nombre).open("w", encoding="utf-8", newline="") as salida:
        tabla = csv.DictWriter(salida, fieldnames=campos, lineterminator="\n")
        tabla.writeheader()
        tabla.writerows(filas)


def figura(nombre, titulo, variables, datos):
    n = 21  # Closing estimate and the first five years.
    azul, gris = "#006959", "#797b87"
    filas = len(variables)//2
    alto = 2.18 * filas + 2.10
    fig, axes = plt.subplots(filas, 2, figsize=(11.1, alto))
    fig.subplots_adjust(top=1-1.67/alto, bottom=1.02/alto, hspace=.79, wspace=.23, left=.068, right=.976)
    fig.suptitle(titulo, x=.068, y=1-.125/alto, ha="left", size=21, weight="bold", color="#173840")
    leyenda = [Line2D([0],[0], color=azul, linewidth=2.3, marker="o", markersize=3, label="Nueva calibración"),
               Line2D([0],[0], color=gris, linewidth=1.7, linestyle="--", label="Calibración anterior")]
    fig.legend(handles=leyenda, loc="upper left", bbox_to_anchor=(.06,1-.54/alto), frameon=False, ncol=2, fontsize=10)
    marcas = [0,2,4,6,8,12,16,20]
    for eje,(clave,subtitulo,unidad) in zip(axes.flat,variables):
        for nombre_cal, color in (("anterior",gris),("nueva",azul)):
            y = [f.get(clave,np.nan) for f in datos[nombre_cal][:n]]
            elegido = nombre_cal=="nueva"
            eje.plot(range(n), y, color=color, linestyle="-" if elegido else "--", lw=2 if elegido else 1.6,
                     marker="o" if elegido else None, markersize=2.8, zorder=3 if elegido else 2)
        eje.set_title(subtitulo, loc="left", size=13, weight="bold", pad=17, color="#173840")
        eje.text(0,1.045,unidad, transform=eje.transAxes, size=8.6, color="#405661")
        eje.set_xticks(marcas, [datos["nueva"][i]["periodo"].replace("-","\n") for i in marcas], fontsize=8)
        eje.set_xlim(-.23,20.23)
        eje.yaxis.set_major_locator(MaxNLocator(nbins=4, min_n_ticks=3))
        eje.yaxis.set_major_formatter(FuncFormatter(lambda x,_: f"{x:g}".replace(".",",")))
        eje.tick_params(axis="both",labelsize=8.5, length=0, pad=3)
        eje.grid(axis="y",color="#d9e1e2",lw=.7)
        eje.spines[["top","left","right"]].set_visible(False)
        eje.spines["bottom"].set_color("#b9c8cb")
    fig.text(.068,.24/alto,"Cada punto es un trimestre. 2026-T4 corresponde al cierre estimado. Las series sin una medición comparable comienzan en 2027-T1.\nLos porcentajes de gasto y de balance usan el PIB a precios de mercado. Cálculos con COFFEE.",fontsize=8.5,color="#405661")
    fig.savefig(DESTINO / nombre,dpi=143,facecolor="white")
    plt.close(fig)


def ejecutar():
    previo, modelo, programa, _, inv_cierre, _, ipc, _, _, estado, _ = contexto()
    inicio = apertura(estado, ipc, inv_cierre)
    datos, anuales = {}, {}
    for nombre, m, carpeta in (("nueva",modelo,DESTINO),("anterior",previo,ANTERIOR)):
        datos[nombre], anuales[nombre] = panel(m, carpeta, programa, ipc, estado, inicio)
    guardar_csv("comparacion_trimestral.csv", datos, "periodo")
    guardar_csv("comparacion_anual.csv", anuales, "anio")
    figura("trayectoria_fiscal.png","Finanzas públicas",FISCALES,datos)
    figura("trayectoria_macroeconomica.png","Actividad, precios y tasa de cambio",MACRO,datos)


if __name__ == "__main__":
    ejecutar()
