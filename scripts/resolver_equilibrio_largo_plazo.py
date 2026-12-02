"""Compute, verify and save the no-default COFFEE equilibrium from the estimated 2026-T4 close."""
import argparse
import csv
import hashlib
from dataclasses import fields
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np

from programa_fiscal_2027 import CARPETA, ProgramaFiscal, guardar_json, leer_json, preparar
from coffee_long_run_equilibrium import (HORIZONTES, TOL_ECUACIONES, TOL_ESTACIONARIA, TOL_NEWTON, TOL_SENDA,
                                        resolver_largo_plazo)
from diagnosticar_cierre_fiscal import presupuesto_terminal
from sensibilidad_inversion_estacionaria import estacionario, preparar_transicion


def trimestre(t):
    return f"{2027+t//4}-T{1+t%4}"


def insumos(*, mejora_balance_2027=0.):
    modelo, _, prog, detalle = preparar(12)
    final = ProgramaFiscal(**{f.name: float(getattr(prog, f.name)[-1]) for f in fields(prog)})
    guess = modelo.pack(modelo.ss | {"ipc_relativo": final.pib_referencia/modelo.ss["y"]})
    referencia, ancla = estacionario(modelo, final, .026, guess)
    modelo, estado, programa = preparar_transicion(.026, ancla["iva_efectivo_pct"]/100, HORIZONTES[-1],
                                                  mejora_balance_2027=mejora_balance_2027,
                                                  rebaja_iva_con_deuda_baja=True)
    return modelo, estado, programa, referencia, detalle["inversion_2027_sobre_pib"]


def observables(modelo, lag, d, v, programa, cierre):
    y = d["y"]
    return dict(pib_deflactado_ipc_por_unidad_de_tendencia=y,
                crecimiento_pib_deflactado_ipc_trimestral_pct=100*(modelo.s["G"]*y/lag["y"]-1),
                consumo_privado_pct_pib=100*v["c"]/y, inversion_privada_pct_pib=100*v["pI"]*d["I"]/y,
                ingresos_gnc_pct_pib=100*v["rec"]/y, gasto_primario_gnc_pct_pib=100*v["gp"]/y,
                intereses_gnc_pct_pib=100*v["gb"]/y, balance_primario_pct_pib=-100*v["dp"]/y,
                balance_total_pct_pib=-100*v["dt"]/y, meta_balance_primario_pct_pib=-100*modelo.meta(lag,d,programa),
                inversion_publica_programada_pct_pib=100*programa.inversion_programada,
                inversion_publica_ejecutada_pct_pib=100*v["pdF"]*d["ig"]/y,
                tarifa_iva_efectiva_pct=100*d["tau_vat"], recaudo_iva_pct_pib=100*v["vat_revenue"]/y,
                deuda_bruta_pct_cuatro_pib_trimestrales=25*modelo.deuda_sobre_pib(d),
                cambio_real_indice_2026t4_100=100*d["Z"]/cierre["Z"],
                inflacion_trimestral_pct=100*(d["Pi"]-1), tasa_politica_efectiva_anual_pct=100*(d["R"]**4-1))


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


def ejecutar_ajuste_inmediato(destino):
    """Reproduce the previously published five-point policy experiment."""
    modelo, estado, programa, referencia, inversion_cierre = insumos(mejora_balance_2027=.05)
    senda, fijo, _, controles, extension, prueba = resolver_largo_plazo(modelo, estado, programa, referencia)
    h = len(senda)
    programa = programa.hasta(h)
    final = ProgramaFiscal(**{f.name: float(getattr(programa, f.name)[-1]) for f in fields(programa)})
    lag = modelo.unpack(np.vstack((modelo.estado_inicial(estado), senda[:-1])))
    d = modelo.unpack(senda)
    v = modelo.derive(d, lag, oil_factor=programa.dotacion_petrolera_relativa)
    series = observables(modelo, lag, d, v, programa, estado)
    s = modelo.unpack(fijo)
    largo = observables(modelo, s, s, modelo.derive(s, s, oil_factor=final.dotacion_petrolera_relativa), final, estado)
    series["pib_deflactado_ipc_indice_2026t4_100"] = 100*d["y"]/estado["y"]*modelo.s["G"]**np.arange(1,h+1)
    # The CPI-deflated level grows at G on the balanced-growth path; it has no finite unscaled limit.
    cierre_datos = leer_json(CARPETA/"estado_2026t4.json")
    apertura = dict(periodo="2026-T4", pib_deflactado_ipc_por_unidad_de_tendencia=estado["y"],
                    pib_deflactado_ipc_indice_2026t4_100=100., balance_primario_pct_pib=-100*estado["deficit_primario"],
                    inversion_publica_ejecutada_pct_pib=100*inversion_cierre,
                    deuda_bruta_pct_cuatro_pib_trimestrales=25*modelo.deuda_sobre_pib(estado),
                    cambio_real_indice_2026t4_100=100., tarifa_iva_efectiva_pct=100*estado["tau_vat"],
                    tasa_politica_efectiva_anual_pct=100*(estado["R"]**4-1),
                    inflacion_trimestral_pct=100*(cierre_datos["actividad_precios_politica"]["ipc_general_t4_factor_trimestral_estimado"]-1))
    filas = [dict(periodo=trimestre(t), **{k: float(arr[t]) for k,arr in series.items()}) for t in range(h)]
    deuda = series["deuda_bruta_pct_cuatro_pib_trimestrales"]
    dist = np.maximum.accumulate(np.abs(deuda-largo["deuda_bruta_pct_cuatro_pib_trimestrales"])[::-1])[::-1]
    bandas = {str(pp): trimestre(int(np.flatnonzero(dist <= pp)[0])) for pp in (1., .5, .1)}
    presupuesto = presupuesto_terminal(modelo, fijo[None, :], final)
    if abs(presupuesto["excedente_para_amortizar_deuda_pp"]) > 100*TOL_ECUACIONES:
        raise ValueError("El balance primario de largo plazo no estabiliza ambas deudas")
    informe = dict(
        equilibrio_verificado=True, primer_trimestre="2027-T1", corte_estimacion=cierre_datos["corte_de_revision"],
        supuestos=dict(pago="íntegro", choques_nuevos=False, mejora_meta_2027_pp=5.,
                       retiro_del_suplemento="cuatro pasos iguales en 2028",
                       inversion_programada_largo_plazo_pct_pib=100*final.inversion_programada,
                       deuda_de_referencia_pct_cuatro_pib_trimestrales=25*final.deuda_pib_referencia_previa,
                       tarifa_de_referencia_pct=100*modelo.s["tau_vat"], velocidad_rebaja=modelo.velocidad_retorno_iva,
                       piso_rebaja_iva_bajo_referencia_deuda_pct=0., coeficientes_regla=modelo.coeficientes,
                       crecimiento_anual_tendencia_pct=100*(modelo.s["G"]**4-1)),
        estados_heredados=estado, cierre=apertura, trimestres_2027=filas[:4], trimestre_2030t4=filas[15],
        estacionario_endogeno=dict(variables_modelo=s, indicadores=largo,
                                   pib_nominal_sobre_referencia=s["ipc_relativo"]*s["y"]/final.pib_referencia,
                                   presupuesto_gnc=presupuesto),
        primer_trimestre_desde_el_que_la_deuda_permanece_en_banda_pp=bandas,
        tolerancias=dict(newton=TOL_NEWTON, ecuaciones_e_identidades=TOL_ECUACIONES,
                         distancia_en_coordenadas=TOL_SENDA, estacionariedad=TOL_ESTACIONARIA),
        comparacion_horizontes=extension, verificacion_del_fijo_y_del_enlace=prueba,
        residuos_por_ecuacion=controles["residuos_por_ecuacion"], identidades=controles["identidades"],
        minimos_de_dominio=controles["minimos"])
    destino.mkdir(parents=True, exist_ok=True)
    # All 41 allocations at every date are available for audit and subsequent model extensions.
    with TemporaryDirectory(dir=destino) as temporal:
        etapa = Path(temporal)
        solucion = etapa / "solucion_equilibrio_2027.npz"
        tabla = etapa / "trayectoria_equilibrio_2027.csv"
        verificacion = etapa / "equilibrio_largo_plazo_2027.json"
        np.savez_compressed(solucion, nombres=np.array(modelo.names), valores=np.column_stack([d[k] for k in modelo.names]),
                            estacionario=np.array([s[k] for k in modelo.names]))
        with tabla.open("w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=["periodo", *series], lineterminator="\n")
            writer.writeheader()
            writer.writerows([apertura, *filas[:40], dict(periodo="Largo plazo", **largo)])
        informe["sha256"] = {a.name: hashlib.sha256(a.read_bytes()).hexdigest() for a in (solucion, tabla)}
        guardar_json(verificacion, informe)
        for archivo in (solucion, tabla, verificacion):
            archivo.replace(destino / archivo.name)
    return informe


def ejecutar(destino):
    """Solve the base fiscal rule. The first balance and all subsequent balances are endogenous."""
    modelo, estado, programa, referencia, inversion_cierre = insumos()
    # Compare every dated deficit reference to the agreed fiscal program before any supplement.
    _, _, ordinario, detalle = preparar(HORIZONTES[-1], rebaja_iva_con_deuda_baja=True)
    np.testing.assert_array_equal(programa.deficit_tendencial, ordinario.deficit_tendencial)
    apertura = dict(balance_primario_pct_pib=-100*estado["deficit_primario"], tarifa_iva_efectiva_pct=100*estado["tau_vat"],
                    inversion_publica_ejecutada_pct_pib=100*inversion_cierre, cambio_real_indice_2026t4_100=100.,
                    deuda_bruta_pct_cuatro_pib_trimestrales=25*modelo.deuda_sobre_pib(estado),
                    pib_deflactado_ipc_por_unidad_de_tendencia=estado["y"])
    ramas = {"A": (1,), "B": (4, 0)}
    soluciones = {k: calendario(modelo, estado, programa, referencia, fechas) for k, fechas in ramas.items()}
    diferencia = (soluciones["A"]["niveles"][:4] - soluciones["B"]["niveles"][:4]) / modelo.scales
    if np.max(np.abs(diferencia)) <= TOL_SENDA:
        raise ValueError("Las dos aproximaciones convergieron al mismo equilibrio")
    for caso in soluciones.values():
        datos = caso["datos"]
        t1 = datos["trimestres_2027"][0]
        meta, balance = t1["meta_balance_primario_pct_pib"], t1["balance_primario_pct_pib"]
        datos["ajuste_inicial_pp_del_pib_trimestral"] = dict(
            mejora_minima_frente_al_cierre=meta-apertura["balance_primario_pct_pib"],
            mejora_realizada_frente_al_cierre=balance-apertura["balance_primario_pct_pib"],
            margen_sobre_la_meta=balance-meta)
    informe = dict(equilibrios_locales_verificados=True,
                   suplemento_a_la_meta_en_todos_los_trimestres_pp=0., pago="íntegro", choques_nuevos=False,
                   referencia_balance_primario_2027_pct_pib=-100*programa.deficit_tendencial[0],
                   balance_primario_anual_carf_2026_pct_pib=-100*detalle["deficit_primario_anual_2026_sobre_pib"],
                   reduccion_del_margen_trasladada_a_la_referencia_pp=100*detalle["reduccion_margen_2027"],
                   coeficientes_regla=detalle["coeficientes"], estados_heredados=estado,
                   cierre_2026t4=apertura, equilibrios={k: caso["datos"] for k, caso in soluciones.items()},
                   tolerancias=dict(newton=TOL_NEWTON, ecuaciones_e_identidades=TOL_ECUACIONES,
                                    distancia_en_coordenadas=TOL_SENDA, estacionariedad=TOL_ESTACIONARIA))
    destino.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=destino) as temporal:
        etapa = Path(temporal)
        archivo = etapa/"soluciones.npz"
        np.savez_compressed(archivo, nombres=np.array(modelo.names),
                            **{k: caso["niveles"] for k, caso in soluciones.items()},
                            **{"fijo_"+k: caso["fijo"] for k, caso in soluciones.items()})
        tabla = etapa/"trayectorias.csv"
        with tabla.open("w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=["equilibrio", "periodo", *soluciones["A"]["series"]], lineterminator="\n")
            writer.writeheader()
            for k, caso in soluciones.items():
                writer.writerow(dict(equilibrio=k, periodo="2026-T4", **apertura))
                for t in range(40):
                    writer.writerow(dict(equilibrio=k, periodo=trimestre(t),
                                         **{nombre: values[t] for nombre, values in caso["series"].items()}))
                writer.writerow(dict(equilibrio=k, periodo="Largo plazo", **caso["datos"]["estacionario"]))
        informe["sha256"] = {f.name: hashlib.sha256(f.read_bytes()).hexdigest() for f in (archivo, tabla)}
        guardar_json(etapa/"verificacion.json", informe)
        for f in etapa.iterdir():
            f.replace(destino/f.name)
    return informe


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    historicos = parser.add_mutually_exclusive_group()
    historicos.add_argument("--ajuste-inmediato", action="store_true", help="Reproducir el suplemento histórico de cinco puntos.")
    historicos.add_argument("--techo-historico", action="store_true", help="Reproducir el ejercicio previo con techo de déficit.")
    historicos.add_argument("--rebaja-iva-historica", action="store_true", help="Reproducir la meta exacta con rebajas de IVA.")
    parser.add_argument("--salida", type=Path, help="Directorio de resultados del escenario seleccionado.")
    args = parser.parse_args()
    if args.ajuste_inmediato:
        resultado = ejecutar_ajuste_inmediato(args.salida or CARPETA)
        print("Ajuste inmediato verificado. Trimestres calculados:", resultado["comparacion_horizontes"][-1]["horizonte"])
    elif args.techo_historico:
        resultado = ejecutar(args.salida or CARPETA/"regla_base")
        for k, datos in resultado["equilibrios"].items():
            print("Regla base, equilibrio", k, "balance primario en 2027-T1 (% del PIB):",
                  round(datos["trimestres_2027"][0]["balance_primario_pct_pib"], 4))
    else:
        from resolver_meta_exacta import ejecutar as resolver_igualdad
        destino = CARPETA/("meta_exacta" if args.rebaja_iva_historica else "inversion_residual")
        resultado = resolver_igualdad(args.salida or destino, permitir_rebaja_iva=args.rebaja_iva_historica)
        print("Meta fiscal exacta. Equilibrios locales verificados:", len(resultado["equilibrios"]))
