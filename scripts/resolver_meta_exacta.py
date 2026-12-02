"""Compute equilibria with the quarterly primary balance equal to the endogenous target (48)."""
import argparse
from copy import copy
from itertools import chain
from pathlib import Path

import numpy as np

from medir_salario_por_hora_2026t4 import FUENTES, ipc_cierre, leer_json, medir
from apertura_2027t1 import preparar_apertura, verificar_apertura
from conciliar_cuentas_fiscales_t1 import conciliar
from refinar_equilibrio_salario import ARRANQUES, guardar_resultados, verificar
from resolver_equilibrio_largo_plazo import CARPETA, aproximacion, insumos, trimestre
from coffee_long_run_equilibrium import TOL_SENDA
from long_debt_path import PathFailure
from news_path import solve


def extender(modelo, estado, programa, x, h):
    inicial = np.vstack((x, np.repeat(x[-1:], h-len(x), axis=0)))
    return solve(modelo, np.eye(modelo.n), inicial, modelo.estado_inicial(estado), program=programa.hasta(h),
                 tol=1e-11, max_iter=40)[0]


def arranques(modelo_previo, estado, programa, referencia):
    # Old allocations are numerical guesses only. Every candidate is solved again under equality.
    for i, fechas in enumerate(ARRANQUES):
        x = aproximacion(modelo_previo, referencia, fechas)
        yield f"directo_{i:02d}", x
        try:
            antiguo = extender(modelo_previo, estado, programa, x, 64)
        except PathFailure:
            continue
        yield f"techo_{i:02d}", antiguo


def arranques_inversion(modelo, referencia):
    """Vary Newton's first eight iterates. The opening state and future innovations stay fixed."""
    archivo = CARPETA/"meta_exacta/referencia.npz"
    with np.load(archivo) as datos:
        if list(datos["nombres"]) != modelo.names:
            raise ValueError("La referencia anterior usa otro orden de variables")
        historica = (datos["niveles"][:64] - modelo.base) / modelo.scales
    plana = np.tile(referencia, (64, 1))
    cargas = {"Pi": .11, "pid": .10, "mc": 1., "yd": .17, "md": .17, "v": .11, "pf": .08}
    generador = np.random.default_rng(43218)
    # The second group repeats the directions found in the short-horizon search.
    direcciones = list(generador.normal(0., .75, size=(24, 8)))
    direcciones.extend((
        (-.59856011, .36136474, .74925777, .63459243, .24241809, .91539888, .92421092, -1.12130554),
        (1.00996596, -.12345372, .23162984, .55714552, .64000424, .26059496, -.64940518, .35918804),
        (.11753596, -.14635195, -.44921025, .08806324, -.26295987, 1.11308580, .82861154, -.85824362),
        (1.51358898, .77257186, -.76117823, -.39632005, -.73352951, -.61251945, -.06962529, -.69187712),
    ))
    for n, direccion in enumerate(direcciones):
        x = (historica if n % 2 else plana).copy()
        for nombre, carga in cargas.items():
            j = modelo.index[nombre]
            x[:8, j] = (1. + x[:8, j]) * np.exp(carga * np.asarray(direccion)) - 1.
        yield f"transicion_{n:02d}", x


def prueba_fiscal(modelo, estado, programa, x):
    """Reprice only VAT revenue and substitute planned investment on the realized allocation."""
    d = modelo.unpack(x)
    lag = modelo.unpack(np.vstack((modelo.estado_inicial(estado), x[:-1])))
    p = programa.hasta(len(x))
    v = modelo.derive(d, lag, oil_factor=p.dotacion_petrolera_relativa)
    y = d["y"]
    inv = v["pdF"]*d["ig"]/y
    base = v["vat_base"]/y
    saldo = (v["rec"]-v["gp"])/y
    meta = -modelo.meta(lag, d, p)
    cambio = d["tau_vat"]-lag["tau_vat"]
    saldo_programa = saldo - (p.inversion_programada-inv) - cambio*base
    brecha = meta-saldo_programa
    recorte = np.maximum(0., p.inversion_programada-inv)
    necesario = np.maximum(0., brecha)
    aumentos = cambio > 1e-9
    recortes = recorte > 1e-9
    errores = dict(
        saldo_reconstruido_menos_meta=np.max(np.abs(saldo-meta)),
        recorte_sobre_pib_menos_estrictamente_necesario=np.max(np.abs(recorte-np.minimum(necesario, p.inversion_programada))),
        exceso_aumento_iva_sobre_faltante=np.max(np.abs(np.maximum(cambio, 0.)*base - np.maximum(brecha-p.inversion_programada, 0.))),
        inversion_si_sube_iva=float(np.max(inv[aumentos], initial=0.)))
    if not modelo.permitir_rebaja_iva:
        errores["rebaja_de_iva"] = np.max(np.maximum(-cambio, 0.))
        errores["ampliacion_menos_margen"] = np.max(np.abs(np.maximum(inv-p.inversion_programada, 0.)
                                                           - np.maximum(-brecha, 0.)))
    if max(errores.values()) > 1e-9:
        raise ValueError(f"Incumple la igualdad o el orden de instrumentos: {errores}")
    series = dict(balance_con_programa_e_iva_heredado_pct_pib=100*saldo_programa, faltante_con_signo_pp_pib=100*brecha,
                  recorte_inversion_pp_pib=100*recorte, cambio_iva_pp=100*cambio)
    piso = np.abs(inv) < 1e-9
    return series, dict(errores_en_fracciones=errores, trimestres_con_recorte=int(recortes.sum()),
                        primer_trimestre_inversion_cero=trimestre(int(np.flatnonzero(piso)[0])) if piso.any() else None,
                        primer_aumento_iva=trimestre(int(np.flatnonzero(aumentos)[0])) if aumentos.any() else None,
                        trimestres_con_inversion_cero=int(piso.sum()),
                        trimestres_con_aumento_iva=int(aumentos.sum()), minimo_iva_pct=100*np.min(d["tau_vat"]),
                        maxima_inversion_sobre_programa_pp_pib=100*max(0., float(np.max(inv-p.inversion_programada))))


def ejecutar(destino, *, permitir_rebaja_iva=False):
    previo, inicial, programa, referencia, inv_cierre = insumos()
    ipc = ipc_cierre()
    medicion = medir(previo.s, ipc)
    modelo = copy(previo)
    modelo.igualdad_balance = True
    modelo.permitir_rebaja_iva = permitir_rebaja_iva
    apertura = preparar_apertura(modelo, inicial, programa, medicion)
    estado = apertura["estado_inicial"]
    pronosticos = leer_json(FUENTES/"referencias_salario_inflacion.json")["horizontes_2027"]
    cortas, soluciones, intentos = {}, {}, {}
    inicios = arranques(previo, estado, programa, referencia)
    if not permitir_rebaja_iva:
        inicios = chain(inicios, arranques_inversion(modelo, referencia))
    for nombre, inicio in inicios:
        info = intentos[nombre] = {}
        try:
            corta = extender(modelo, estado, programa, inicio, 64)
        except PathFailure as exc:
            info.update(resultado="sin convergencia inicial", residuo=exc.logs[-1]["max_scaled_residual"])
            continue
        repetida = next((k for k, v in cortas.items() if np.max(np.abs(corta-v)) < TOL_SENDA), None)
        if repetida:
            info["misma_raiz_a_64"] = repetida
            continue
        cortas[nombre] = corta
        try:
            try:
                mediana = extender(modelo, estado, programa, corta, 128)
            except PathFailure:
                mediana = extender(modelo, estado, programa, extender(modelo, estado, programa, corta, 96), 128)
            inicio_largo = extender(modelo, estado, programa, mediana, 256)
            resultado = verificar(modelo, estado, programa, referencia, inicio_largo, ipc, pronosticos)
        except (ValueError, PathFailure) as exc:
            info.update(resultado="sin continuación verificada", motivo=str(exc))
            continue
        x, fijo, series, ficha = resultado
        repetida = next((k for k, v in soluciones.items()
                         if v[0].shape == x.shape and np.max(np.abs(x-v[0])) < TOL_SENDA), None)
        if repetida:
            info["misma_senda"] = repetida
            continue
        adicionales, prueba = prueba_fiscal(modelo, estado, programa, x)
        series.update(adicionales)
        for t, trimestre in enumerate(ficha["trimestres_2027"]):
            trimestre.update({k: v[t] for k, v in adicionales.items()})
        ficha["orden_instrumentos"] = prueba
        ficha["primera_transicion"] = verificar_apertura(modelo, estado, programa, x)
        soluciones[nombre] = resultado
        info["resultado"] = "equilibrio local verificado"
    if not soluciones:
        raise ValueError("Ninguna aproximación satisface la igualdad fiscal y las pruebas de equilibrio")
    mas_cercanas = {h: min(soluciones, key=lambda k: abs(soluciones[k][3]["contraste_ipc"][h]["diferencia_pp"]))
                    for h in pronosticos}
    elegida = mas_cercanas["noviembre_eof"]
    uniforme = min(soluciones, key=lambda k: np.ptp(soluciones[k][2]["inflacion_trimestral_pct"][:4]))
    carpeta_anterior = "salario_por_hora" if permitir_rebaja_iva else "meta_exacta"
    historico = leer_json(CARPETA/carpeta_anterior/"verificacion.json")
    pasada = historico["equilibrios"][historico["referencia_segun_encuesta_a_doce_meses"]]["trimestres_2027"][0]
    informe = dict(corte="2026-11-30", estado_inicial=estado, medicion=medicion, pago="íntegro",
                   condiciones_iniciales="apertura_2027t1.json", referencia_anterior=carpeta_anterior,
                   permitir_rebaja_iva=permitir_rebaja_iva,
                   comparacion_historica_con_los_mismos_estados=estado == historico["estado_inicial"],
                   base_externa="sin choques nuevos", suplemento_fiscal_pp=0, coeficientes_regla=modelo.coeficientes,
                   cierre="Balance primario realizado igual a la ecuación 48 en cada trimestre.",
                   referencia_anterior_t1={k: pasada[k] for k in ("meta_balance_primario_pct_pib","balance_primario_pct_pib",
                       "inversion_publica_ejecutada_pct_pib","tarifa_iva_efectiva_pct")},
                   arranques=intentos, equilibrios={k: v[3] for k,v in soluciones.items()},
                   mas_cercana_por_horizonte=mas_cercanas, referencia_segun_encuesta_a_doce_meses=elegida,
                   menor_amplitud_inflacion_trimestral=uniforme)
    x, _, series, _ = soluciones[elegida]
    conciliacion = conciliar(modelo, estado, programa, x[0], series["balance_con_programa_e_iva_heredado_pct_pib"][0])
    return guardar_resultados(destino, modelo, estado, ipc, inv_cierre, soluciones, informe,
                              conciliacion=conciliacion, condiciones_iniciales=apertura)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--salida", type=Path)
    parser.add_argument("--rebaja-iva-historica", action="store_true")
    args = parser.parse_args()
    informe = ejecutar(args.salida or CARPETA/("meta_exacta" if args.rebaja_iva_historica else "inversion_residual"),
                       permitir_rebaja_iva=args.rebaja_iva_historica)
    print("Equilibrios locales:", len(informe["equilibrios"]), "Referencia:", informe["referencia_segun_encuesta_a_doce_meses"])
