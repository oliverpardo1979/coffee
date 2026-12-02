"""Search for verified COFFEE equilibria with hourly employer compensation measured at 2026-T4."""
import argparse
import csv
import hashlib
from dataclasses import fields
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np

from medir_salario_por_hora_2026t4 import FUENTES, comparar_ipc, ipc_cierre, leer_json, media_trimestral, medir
from resolver_equilibrio_largo_plazo import CARPETA, aproximacion, guardar_json, insumos, observables, trimestre
from coffee_long_run_equilibrium import TOL_SENDA, resolver_largo_plazo
from diagnosticar_cierre_fiscal import presupuesto_terminal
from long_debt_path import PathFailure
from news_path import solve


# Each tuple changes only the starting iterate used by Newton, never an equation or a shock.
ARRANQUES = ((), (0,), (1,), (2,), (3,), (4,), (0,1), (1,0), (4,0), (1,3), (3,0), (5,0), (6,0), (2,4), (0,2,4))
HORIZONTES = (64, 128, 256, 512, 1024, 1536, 2048)


def seguir_salario(modelo, estado, programa, niveles, meta):
    """Trace a historical root by changing only w, halving failed steps; stop before extrapolating."""
    h = 256
    x = (niveles[:h]-modelo.base)/modelo.scales
    terminal, tramo = np.eye(modelo.n), programa.hasta(h)
    w, paso = estado["w"], .025
    puntos = {}
    x, _ = solve(modelo, terminal, x, modelo.estado_inicial(estado), program=tramo, tol=1e-11)
    puntos[w] = x
    while w > meta:
        candidato = max(meta, w-paso)
        try:
            y, _ = solve(modelo, terminal, x, modelo.estado_inicial(estado | {"w": candidato}),
                         program=tramo, tol=1e-11, max_iter=30)
        except PathFailure:
            paso /= 2
            if paso < .00009:
                break
        else:
            w, x, paso = candidato, y, min(.025, paso*1.5)
            puntos[w] = x
    return puntos


def verificar(modelo, estado, programa, referencia, inicio, ipc, pronosticos):
    horizontes = [h for h in HORIZONTES if h >= len(inicio)]
    x, fijo, _, control, extension, prueba = resolver_largo_plazo(
        modelo, estado, programa, referencia, horizontes, aproximacion_inicial=inicio)
    p = programa.hasta(len(x))
    final = type(p)(**{f.name: getattr(p, f.name)[-1] for f in fields(p)})
    d, s = modelo.unpack(x), modelo.unpack(fijo)
    lag = modelo.unpack(np.vstack((modelo.estado_inicial(estado), x[:-1])))
    v = modelo.derive(d, lag, oil_factor=p.dotacion_petrolera_relativa)
    series = observables(modelo, lag, d, v, p, estado)
    estacionario = observables(modelo, s, s, modelo.derive(s, s, oil_factor=final.dotacion_petrolera_relativa), final, estado)
    presupuesto = presupuesto_terminal(modelo, fijo[None, :], final)
    if abs(presupuesto["excedente_para_amortizar_deuda_pp"]) > 1e-7:
        raise ValueError("El balance final no estabiliza la deuda")
    pib_nom = d["y"][:4] * modelo.s["G"]**np.arange(1,5) * np.cumprod(d["Pi"][:4])
    informe = dict(trimestres_2027=[{k: float(v[t]) for k, v in series.items()} for t in range(4)],
                   balance_primario_anual_2027_pct_pib=float(np.average(series["balance_primario_pct_pib"][:4], weights=pib_nom)),
                   inflacion_t4_sobre_t4_pct=float(100*(np.prod(d["Pi"][:4])-1)),
                   contraste_ipc=comparar_ipc(d["Pi"], ipc, pronosticos),
                   estacionario=estacionario, presupuesto_estacionario=presupuesto,
                   extension=extension, continuacion=prueba, residuos_por_ecuacion=control["residuos_por_ecuacion"],
                   identidades=control["identidades"], minimos=control["minimos"])
    return x, fijo, series, informe


def ejecutar(destino):
    modelo, previo, programa, referencia, inv_cierre = insumos()
    ipc = ipc_cierre()
    pronosticos = leer_json(FUENTES/"referencias_salario_inflacion.json")["horizontes_2027"]
    medicion = medir(modelo.s, ipc)
    objetivo = medicion["w_por_referencia"]["2017_2019"]["2026-T4"]
    nuevo = previo | {"w": objetivo}
    if not np.isclose(medicion["piw_implicita"], previo["piw"], atol=1e-12, rtol=0):
        raise ValueError("El cambio de nivel salarial alteró la inflación salarial heredada")

    soluciones, raices_cortas, intentos = {}, {}, {}
    t = np.eye(modelo.n)
    for i, fechas in enumerate(ARRANQUES):
        nombre = f"s{i:02d}"
        intento = intentos[nombre] = dict(trimestres_perturbados_contando_desde_cero=fechas)
        try:
            x, _ = solve(modelo, t, aproximacion(modelo, referencia, fechas), modelo.estado_inicial(nuevo),
                         program=programa.hasta(64), tol=1e-11, max_iter=35)
        except PathFailure:
            intento["resultado"] = "sin convergencia a 64 trimestres"
            continue
        repetida = next((k for k, y in raices_cortas.items() if np.max(np.abs(x-y)) < TOL_SENDA), None)
        if repetida:
            intento["misma_raiz_corta_que"] = repetida
            continue
        raices_cortas[nombre] = x
        try:
            solucion = verificar(modelo, nuevo, programa, referencia, x, ipc, pronosticos)
        except (ValueError, PathFailure) as error:
            intento["resultado"] = str(error)
            continue
        repetida = next((k for k, otra in soluciones.items()
                         if otra[0].shape == solucion[0].shape and np.max(np.abs(otra[0]-solucion[0])) < TOL_SENDA), None)
        if repetida:
            intento["misma_senda_que"] = repetida
        else:
            soluciones[nombre] = solucion
            intento["resultado"] = "equilibrio local verificado"
    if not soluciones:
        raise ValueError("Ningún arranque produjo un equilibrio verificado")
    mas_cercanas = {h: min(soluciones, key=lambda k: abs(soluciones[k][3]["contraste_ipc"][h]["diferencia_pp"]))
                    for h in pronosticos}
    elegida = mas_cercanas["noviembre_eof"]
    uniforme = min(soluciones, key=lambda k: np.ptp(soluciones[k][2]["inflacion_trimestral_pct"][:4]))
    otras_bases, anteriores = {}, {}
    archivo = CARPETA/"regla_base/soluciones.npz"
    ficha = leer_json(archivo.parent/"verificacion.json")
    if hashlib.sha256(archivo.read_bytes()).hexdigest() != ficha["sha256"][archivo.name]:
        raise ValueError("La solución histórica difiere de la archivada")
    with np.load(archivo) as historicas:
        if list(modelo.names) != list(historicas["nombres"]):
            raise ValueError("Cambió el orden de las variables")
        for k in ("A","B"):
            niveles = historicas[k]
            pi = niveles[:, modelo.index["Pi"]]
            puntos = seguir_salario(modelo, previo, programa, niveles, objetivo)
            anteriores[k] = dict(contraste_ipc_con_salario_anterior=comparar_ipc(pi, ipc, pronosticos),
                                 menor_salario_alcanzado=min(puntos), llego_al_salario_medido=objetivo in puntos)
            if objetivo in puntos:
                x, _, _, _ = verificar(modelo, nuevo, programa, referencia, puntos[objetivo], ipc, pronosticos)
                dist = {a: float(np.max(np.abs(x-y[0]))) for a, y in soluciones.items()}
                pareja = min(dist, key=dist.get)
                anteriores[k].update(senda_coincidente=pareja if dist[pareja]<TOL_SENDA else None,
                                     distancia_minima_sendas=dist[pareja])
            for base in ("2019", "2022_2025"):
                w = medicion["w_por_referencia"][base]["2026-T4"]
                if w < min(puntos):
                    continue
                cercano = min(puntos, key=lambda z: abs(z-w))
                _, _, _, info = verificar(modelo, previo | {"w": w}, programa, referencia, puntos[cercano], ipc, pronosticos)
                otras_bases.setdefault(base, {})[k] = dict(w=w, contraste_ipc=info["contraste_ipc"],
                    trimestres_2027=info["trimestres_2027"], estacionario=info["estacionario"],
                    ultimo_horizonte=info["extension"][-1], continuacion=info["continuacion"])

    informe = dict(corte="2026-11-30", estado_inicial=nuevo, salario_previo=previo["w"], medicion=medicion,
                   base_externa="sin choques nuevos", suplemento_fiscal_pp=0, pago="íntegro", arranques=intentos,
                   equilibrios={k: v[3] for k, v in soluciones.items()}, mas_cercana_por_horizonte=mas_cercanas,
                   referencia_segun_encuesta_a_doce_meses=elegida, menor_amplitud_inflacion_trimestral=uniforme,
                   continuacion_desde_las_dos_sendas_previas=anteriores, sensibilidades_por_periodo_base=otras_bases)
    return guardar_resultados(destino, modelo, nuevo, ipc, inv_cierre, soluciones, informe)


def guardar_resultados(destino, modelo, previo, ipc, inv_cierre, soluciones, informe, *, conciliacion=None,
                       condiciones_iniciales=None):
    elegida = informe["referencia_segun_encuesta_a_doce_meses"]
    x, fijo, series, _ = soluciones[elegida]
    apertura = dict(pib_deflactado_ipc_por_unidad_de_tendencia=previo["y"], balance_primario_pct_pib=-100*previo["deficit_primario"],
                    tarifa_iva_efectiva_pct=100*previo["tau_vat"], inversion_publica_ejecutada_pct_pib=100*inv_cierre,
                    deuda_bruta_pct_cuatro_pib_trimestrales=25*modelo.deuda_sobre_pib(previo), cambio_real_indice_2026t4_100=100.,
                    inflacion_trimestral_pct=100*(media_trimestral(ipc, 2026, 4)/media_trimestral(ipc, 2026, 3)-1),
                    tasa_politica_efectiva_anual_pct=100*(previo["R"]**4-1))
    destino.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=destino) as temp:
        etapa = Path(temp)
        if condiciones_iniciales is not None:
            guardar_json(etapa/"apertura_2027t1.json", condiciones_iniciales)
        if conciliacion is not None:
            cierre = conciliacion["cierre_gnc_2026t4"]["estimacion_t4_ajustada_pct_pib"]
            apertura.update(ingresos_gnc_pct_pib=cierre["ingresos"], gasto_primario_gnc_pct_pib=cierre["gasto_primario"])
            guardar_json(etapa/"conciliacion_t1.json", conciliacion)
        np.savez_compressed(etapa/"referencia.npz", nombres=np.array(modelo.names), niveles=modelo.base+modelo.scales*x,
                            estacionario=modelo.base+modelo.scales*fijo)
        with (etapa/"trayectoria.csv").open("w", newline="", encoding="utf-8") as f:
            wri = csv.DictWriter(f, fieldnames=["periodo", *series], lineterminator="\n")
            wri.writeheader()
            wri.writerow(dict(periodo="2026-T4", **apertura))
            wri.writerows(dict(periodo=trimestre(t), **{k: v[t] for k, v in series.items()}) for t in range(40))
            wri.writerow(dict(periodo="Largo plazo", **soluciones[elegida][3]["estacionario"]))
        with (etapa/"contraste.csv").open("w", newline="", encoding="utf-8") as f:
            wri = csv.DictWriter(f, fieldnames=["senda","horizonte",*next(iter(soluciones[elegida][3]["contraste_ipc"].values()))],
                                 lineterminator="\n")
            wri.writeheader()
            for k, sol in soluciones.items():
                wri.writerows(dict(senda=k, horizonte=h, **v) for h,v in sol[3]["contraste_ipc"].items())
        informe["sha256"] = {f.name: hashlib.sha256(f.read_bytes()).hexdigest() for f in etapa.iterdir()}
        guardar_json(etapa/"verificacion.json", informe)
        for f in etapa.iterdir():
            f.replace(destino/f.name)
    return informe


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--salida", type=Path)
    parser.add_argument("--techo-historico", action="store_true", help="Reproducir la corrida con holgura fiscal.")
    args = parser.parse_args()
    if args.techo_historico:
        informe = ejecutar(args.salida or CARPETA/"salario_por_hora")
    else:
        from resolver_meta_exacta import ejecutar as resolver_igualdad
        informe = resolver_igualdad(args.salida or CARPETA/"inversion_residual")
    print("Equilibrios verificados:", len(informe["equilibrios"]), "Referencia:", informe["referencia_segun_encuesta_a_doce_meses"])
