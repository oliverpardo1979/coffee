"""Resolve COFFEE from the 2027-T1 opening with the adopted public-consumption parameter."""
import argparse
import hashlib
from concurrent.futures import ProcessPoolExecutor
from copy import copy
from functools import lru_cache
from pathlib import Path

import numpy as np

from apertura_2027t1 import preparar_apertura, verificar_apertura
from conciliar_cuentas_fiscales_t1 import conciliar
from medir_salario_por_hora_2026t4 import FUENTES, ipc_cierre, leer_json, medir
from refinar_equilibrio_salario import ARRANQUES, guardar_resultados, verificar
from resolver_equilibrio_largo_plazo import CARPETA, aproximacion, insumos
from resolver_meta_exacta import arranques_inversion, extender, prueba_fiscal
from coffee_long_run_equilibrium import TOL_SENDA
from long_debt_path import PathFailure


ANTERIOR = CARPETA / "inversion_residual"
DESTINO = CARPETA / "transicion_consumo_17"
CASO = "consumo_17_iva_de_referencia"


@lru_cache(maxsize=1)
def contexto():
    previo, inicial, programa, referencia, inv_cierre = insumos()
    calibracion = leer_json(ANTERIOR / "calibracion_gasto_largo_plazo.json")
    if hashlib.sha256((ANTERIOR / "referencia.npz").read_bytes()).hexdigest() != calibracion["referencia_npz_sha256"]:
        raise ValueError("La calibración condicional corresponde a otra asignación de referencia")
    modelo = copy(previo)
    modelo.s = previo.s.copy()
    modelo.igualdad_balance = True
    modelo.permitir_rebaja_iva = False
    caso = calibracion["estados_estacionarios"][CASO]
    modelo.s["cg"] = caso["nivel_consumo_publico"]
    ipc = ipc_cierre()
    medicion = medir(previo.s, ipc)
    apertura = preparar_apertura(modelo, inicial, programa, medicion)
    apertura["consumo_publico_desde_2027t1"] = dict(
        nivel_real_por_unidad_de_tendencia=modelo.s["cg"], caso=CASO,
        fuente="inversion_residual/calibracion_gasto_largo_plazo.json")
    estado = apertura["estado_inicial"]
    if estado != leer_json(ANTERIOR / "apertura_2027t1.json")["estado_inicial"]:
        raise ValueError("Cambió el vector predeterminado de apertura")
    pronosticos = leer_json(FUENTES / "referencias_salario_inflacion.json")["horizontes_2027"]
    return previo, modelo, programa, referencia, inv_cierre, caso, ipc, medicion, apertura, estado, pronosticos


def aproximaciones():
    previo, _, _, referencia, *_ = contexto()
    anterior = leer_json(ANTERIOR / "verificacion.json")
    with np.load(ANTERIOR / "referencia.npz") as datos:
        if datos["nombres"].tolist() != previo.names:
            raise ValueError("Orden de variables incompatible")
        archivada = (datos["niveles"][:64] - previo.base) / previo.scales
    yield "continuacion_publicada", "continuacion", archivada
    for nombre, x in arranques_inversion(previo, referencia):
        if nombre in anterior["equilibrios"] and nombre != anterior["referencia_segun_encuesta_a_doce_meses"]:
            yield "continuacion_" + nombre, "continuacion", x
        yield nombre, "directa", x
    for i, fechas in enumerate(ARRANQUES):
        x = aproximacion(previo, referencia, fechas)
        yield f"directo_{i:02d}", "directa", x
        yield f"techo_{i:02d}", "techo", x


def resolver_corta(tarea):
    nombre, metodo, x = tarea
    previo, modelo, programa, _, _, caso, _, _, _, estado, _ = contexto()
    adoptado = caso["nivel_consumo_publico"]
    modelo.s["cg"] = adoptado
    pasos = []
    try:
        if metodo == "techo":
            x = extender(previo, estado, programa, x, 64)
        if metodo == "continuacion":
            modelo.s["cg"] = previo.s["cg"]
            x = extender(modelo, estado, programa, x, 64)
            fraccion, paso = 0., .2
            while fraccion < 1.:
                siguiente = min(1., fraccion + paso)
                modelo.s["cg"] = previo.s["cg"] + siguiente * (adoptado - previo.s["cg"])
                try:
                    candidato = extender(modelo, estado, programa, x, 64)
                except PathFailure:
                    paso /= 2
                    if paso < .001:
                        raise
                    continue
                x, fraccion = candidato, siguiente
                pasos.append(fraccion)
                paso = min(.30, 1.3 * paso)
        modelo.s["cg"] = adoptado
        x = extender(modelo, estado, programa, x, 64)
        return nombre, dict(metodo=metodo, continuacion=pasos), x
    except (PathFailure, ValueError) as exc:
        return nombre, dict(metodo=metodo, continuacion=pasos, resultado="sin convergencia inicial", motivo=str(exc)[:350]), None
    finally:
        modelo.s["cg"] = adoptado


def series_gasto(modelo, d, v):
    # Market-price GDP includes the selective consumption tax, as in the conditional calibration.
    mercado = d["y"] + modelo.s["tau_c"] * v["c"]
    factor = 100. / mercado
    return dict(consumo_publico_pct_pib_mercado=factor * v["pdF"] * modelo.s["cg"],
                inversion_publica_pct_pib_mercado=factor * v["pdF"] * d["ig"],
                consumo_privado_pct_pib_mercado=factor * v["c"], inversion_privada_pct_pib_mercado=factor * v["pI"] * d["I"],
                ingresos_pct_pib_mercado=factor * v["rec"], gasto_primario_pct_pib_mercado=factor * v["gp"],
                intereses_pct_pib_mercado=factor * v["gb"], balance_primario_pct_pib_mercado=-factor * v["dp"],
                balance_total_pct_pib_mercado=-factor * v["dt"],
                deuda_bruta_pct_cuatro_pib_mercado=25 * (d["b"] + d["Z"] * d["bgf"]) / mercado)


def resolver_larga(tarea):
    nombre, corta = tarea
    _, modelo, programa, referencia, _, _, ipc, _, _, estado, pronosticos = contexto()
    try:
        try:
            mediana = extender(modelo, estado, programa, corta, 128)
        except PathFailure:
            mediana = extender(modelo, estado, programa, extender(modelo, estado, programa, corta, 96), 128)
        inicio = extender(modelo, estado, programa, mediana, 256)
        x, fijo, series, ficha = verificar(modelo, estado, programa, referencia, inicio, ipc, pronosticos)
        p = programa.hasta(len(x))
        d, s = modelo.unpack(x), modelo.unpack(fijo)
        lag = modelo.unpack(np.vstack((modelo.estado_inicial(estado), x[:-1])))
        v = modelo.derive(d, lag, oil_factor=p.dotacion_petrolera_relativa)
        mercado = series_gasto(modelo, d, v)
        extras, orden = prueba_fiscal(modelo, estado, programa, x)
        series.update(mercado, **extras)
        ficha["estacionario"].update(series_gasto(modelo, s, modelo.derive(s, s, oil_factor=p.dotacion_petrolera_relativa[-1])))
        ficha["ipc_relativo_terminal"] = float(s["ipc_relativo"])
        for i, fila in enumerate(ficha["trimestres_2027"]):
            fila.update({k: valores[i] for k, valores in (mercado | extras).items()})
        ficha["orden_instrumentos"] = orden
        ficha["primera_transicion"] = verificar_apertura(modelo, estado, programa, x)
        return nombre, (x, fijo, series, ficha), ""
    except (ValueError, PathFailure) as exc:
        return nombre, None, str(exc)[:350]


def ejecutar(destino=DESTINO, procesos=3):
    if procesos < 1:
        raise ValueError("El número de procesos debe ser positivo")
    previo, modelo, programa, _, inv_cierre, caso, ipc, medicion, apertura, estado, pronosticos = contexto()
    intentos, cortas, soluciones = {}, {}, {}
    with ProcessPoolExecutor(max_workers=procesos) as pool:
        for nombre, info, corta in pool.map(resolver_corta, aproximaciones()):
            intentos[nombre] = info
            if corta is None:
                continue
            repetida = next((k for k, v in cortas.items() if np.max(np.abs(corta - v)) < TOL_SENDA), None)
            if repetida:
                info["misma_raiz_a_64"] = repetida
            else:
                cortas[nombre] = corta
                print(f"{nombre}: raíz a 64 trimestres", flush=True)
        print(f"{len(cortas)} raíces a 64 trimestres, {len(intentos)} aproximaciones", flush=True)
        for nombre, sol, fallo in pool.map(resolver_larga, cortas.items()):
            if fallo:
                intentos[nombre].update(resultado="sin continuación verificada", motivo=fallo)
                print(f"{nombre}: {fallo}", flush=True)
                continue
            x = sol[0]
            repetida = next((k for k, v in soluciones.items() if v[0].shape == x.shape and
                             np.max(np.abs(x - v[0])) < TOL_SENDA), None)
            if repetida:
                intentos[nombre]["misma_senda"] = repetida
            else:
                soluciones[nombre] = sol
                intentos[nombre]["resultado"] = "equilibrio local verificado"
                print(f"{nombre}: verificado hasta {len(x)} trimestres", flush=True)
    if not soluciones:
        raise ValueError("La búsqueda no produjo una trayectoria con continuación estacionaria verificable")
    cercanas = {h: min(soluciones, key=lambda k: abs(soluciones[k][3]["contraste_ipc"][h]["diferencia_pp"]))
                for h in pronosticos}
    elegida = cercanas["noviembre_eof"]
    x, _, series, _ = soluciones[elegida]
    informe = dict(corte="2026-11-30", pago="íntegro", base_externa="sin choques nuevos",
                   coeficientes_regla=modelo.coeficientes, estado_inicial=estado, condiciones_iniciales="apertura_2027t1.json",
                   medicion=medicion, referencia_anterior="inversion_residual", mismos_estados_heredados=True,
                   calibracion_consumo=dict(caso=CASO, anterior=previo.s["cg"], adoptado=modelo.s["cg"],
                       aplicacion="Nivel real por unidad de tendencia vigente desde 2027-T1.",
                       punto_fijo_condicional_anterior=caso,
                       condicion_terminal="IVA y nivel relativo de IPC endógenos. El último estado se verifica independientemente."),
                   seleccion="Menor error absoluto en la inflación de noviembre de 2027 frente a la encuesta Fedesarrollo-bvc.",
                   arranques=intentos, equilibrios={k: v[3] for k,v in soluciones.items()},
                   mas_cercana_por_horizonte=cercanas, referencia_segun_encuesta_a_doce_meses=elegida)
    conciliacion = conciliar(modelo, estado, programa, x[0], series["balance_con_programa_e_iva_heredado_pct_pib"][0])
    return guardar_resultados(destino, modelo, estado, ipc, inv_cierre, soluciones, informe,
                              conciliacion=conciliacion, condiciones_iniciales=apertura)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--salida", type=Path, default=DESTINO)
    parser.add_argument("--procesos", type=int, default=3)
    args = parser.parse_args()
    informe = ejecutar(args.salida, args.procesos)
    print("Referencia:", informe["referencia_segun_encuesta_a_doce_meses"], flush=True)
