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


def insumos(*, mejora_balance_2027=.05):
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


def ejecutar(destino):
    modelo, estado, programa, referencia, inversion_cierre = insumos()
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


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--salida", type=Path, default=CARPETA)
    args = parser.parse_args()
    resultado = ejecutar(args.salida)
    print("Equilibrio verificado. Trimestres calculados:", resultado["comparacion_horizontes"][-1]["horizonte"])
