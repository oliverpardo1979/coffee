"""Condiciones conocidas antes de las decisiones del primer trimestre de 2027."""
import json
from dataclasses import fields

import numpy as np

from medir_salario_por_hora_2026t4 import ipc_cierre, medir
from resolver_equilibrio_largo_plazo import insumos, trimestre
from coffee_long_run_equilibrium import TOL_ECUACIONES
from regla_fiscal_48 import COEFICIENTES_ADOPTADOS_COLOMBIA


# El trimestre de medición puede ser anterior al de disponibilidad del estado.
# En las filas con varios rezagos cada fecha corresponde a la variable en la misma posición.
INVENTARIO = (
    ("Capital instalado", ("k", "kg"), ("2026-T4",)*2,
     "Capital privado y público productivo, en unidades de inversión por unidad de tendencia.", "capital_productivo.md"),
    ("Deuda pública", ("b", "bgf"), ("2026-T4",)*2,
     "Bonos públicos internos en unidades domésticas y externos en unidades extranjeras, por unidad de tendencia.",
     "deuda_y_activos.md"),
    ("Posición externa privada", ("bf",), ("2026-T4",),
     "Activos externos netos privados en unidades extranjeras por unidad de tendencia.", "posicion_externa.md"),
    ("Rendimientos contratados", ("R", "Rf"), ("2026-T4",)*2,
     "Factores brutos trimestrales interno y externo aplicables a posiciones heredadas.", "estado_2026t4.json"),
    ("Regla fiscal", ("deficit_primario", "tau_vat"), ("2026-T4", "2026-T1 a 2026-T4"),
     "Déficit primario desestacionalizado sobre el PIB del trimestre y tarifa efectiva de IVA heredada, "
     "ambos en fracción. La tarifa heredada se estimó sobre cuatro trimestres.", "balance_primario_iva.md"),
    ("Actividad pasada", ("y", "y1", "y2", "y3"), ("2026-T4", "2026-T3", "2026-T2", "2026-T1"),
     "PIB antes del impuesto selectivo, deflactado por IPC y dividido por la tendencia de cada trimestre.",
     "estados_heredados.md"),
    ("Inversión y materiales", ("I", "md"), ("2026-T4",)*2,
     "Inversión privada e insumos intermedios importados en volumen por unidad de tendencia. "
     "Entran rezagados en los costos de ajuste.", "estado_2026t4.json"),
    ("Salarios", ("v", "w"), ("2026-T4",)*2,
     "Salario real recibido por el hogar y costo laboral real pagado por la firma. "
     "Para el segundo se usa el costo por hora con referencia 2017–2019.", "salario_por_hora/verificacion.json"),
    ("Precios relativos", ("pd", "pf"), ("2026-T4",)*2,
     "Precios doméstico e importado antes de IVA, relativos al IPC.", "capital_productivo.md"),
    ("Indexación", ("pid", "pif", "piw"), ("2026-T4",)*3,
     "Factores brutos de inflación trimestral doméstica, importada y salarial.", "estados_heredados.md"),
    ("Cambio real e IPC", ("Z", "ipc_relativo"), ("2026-T4",)*2,
     "Cambio real con el exterior e IPC relativo a su senda de referencia.", "estados_heredados.md"),
    ("Ingresos petroleros diferidos", ("oil1", "oil2", "oil3"), ("2026-T3", "2026-T2", "2026-T1"),
     "Valor de producción acumulado en las unidades de T4. El valor de producción de T4 entra "
     "por el cambio heredado y la dotación petrolera previa del programa.", "programa_fiscal_2027.md"),
    ("Riesgo", ("u",), ("2026-T4",),
     "Componente persistente de la prima externa, en logaritmos.", "estados_heredados.md"),
)


def preparar_apertura(modelo, cierre, programa, medicion):
    estado = cierre | {"w": medicion["w_por_referencia"]["2017_2019"]["2026-T4"]}
    fichas = {}
    for grupo, nombres, fechas, descripcion, fuente in INVENTARIO:
        for nombre, fecha in zip(nombres, fechas, strict=True):
            if nombre in fichas:
                raise ValueError(f"Estado duplicado en la apertura: {nombre}")
            fichas[nombre] = dict(grupo=grupo, periodo=fecha, definicion=descripcion, fuente=fuente)
    if fichas.keys() != set(modelo.estados_heredados) or fichas.keys() != estado.keys():
        raise ValueError("El inventario de apertura debe contener exactamente los rezagos de la primera transición")
    modelo.estado_inicial(estado)

    # El programa se conoce antes de resolver. Se guardan todas las fechas en que cambia.
    cambios = []
    previo = None
    for t in range(len(programa.inversion_programada)):
        fila = {f.name: float(getattr(programa, f.name)[t]) for f in fields(programa)}
        if fila != previo:
            cambios.append(dict(desde=trimestre(t), **fila))
        previo = fila
    return dict(periodo_inicial="2027-T1", momento="Antes de las decisiones del trimestre",
                corte_de_informacion="2026-11-30", estado_inicial=estado, medicion_por_estado=fichas,
                directorio_de_las_fuentes="outputs/coffee_original_2026t4",
                calibracion_estructural="outputs/steady_state_g26_r31/solution.json",
                politica_fiscal=dict(balance="primario, igualdad en cada trimestre",
                    instrumentos=("Inversión hasta cero y después aumento de IVA. En sentido inverso se ejecuta "
                                  "el programa, se reduce el IVA hasta cero y, si procede, se amplía la inversión."
                                  if modelo.permitir_rebaja_iva else
                                  "La inversión puede superar el programa. Con inversión positiva se mantiene el IVA "
                                  "heredado. Solo se sube la tarifa para cubrir un faltante con inversión cero."),
                    regla_ecuacion_48=COEFICIENTES_ADOPTADOS_COLOMBIA | modelo.coeficientes,
                    inversion_y_referencias=cambios,
                    continuacion="La última fila del programa se mantiene en adelante.",
                    compras_publicas_en_volumen_por_unidad_de_tendencia=modelo.s["cg"],
                    transferencia_directa_real_a_hogares_restringidos=modelo.s["tl"],
                    gravamen_fijo_real_sobre_hogares_optimizadores=modelo.s["to"],
                    origen_de_las_tres_partidas="Calibración estacionaria. La identificación de estas tres partidas "
                                               "con los compromisos de enero sigue pendiente."),
                escenario_externo=dict(pago_integro=True, innovaciones_desde_2027t1=0.,
                    expectativas="Previsión perfecta", prima="Ecuación 53 con deuda pública interna",
                    factor_bruto_tasa_mundial=modelo.s["Rstar"], factor_bruto_inflacion_externa=modelo.s["Pistar"]),
                variables_contemporaneas_del_sistema=list(modelo.names))


def verificar_apertura(modelo, estado, programa, senda):
    """Comprueba las ecuaciones de T1 usando únicamente los rezagos declarados y la solución de T1 y T2."""
    lag = modelo.estado_inicial(estado)
    sin_relleno = lag.copy()
    sin_uso = [k for k in modelo.names if k not in modelo.estados_heredados]
    sin_relleno[[modelo.index[k] for k in sin_uso]] = np.nan
    p = type(programa)(**{f.name: getattr(programa, f.name)[0] for f in fields(programa)})
    base = modelo.residual(lag, senda[0], senda[1], program=p)
    limitado = modelo.residual(sin_relleno, senda[0], senda[1], program=p)
    if not np.all(np.isfinite(limitado)) or not np.array_equal(base, limitado):
        raise ValueError("Una ecuación de 2027-T1 depende de un rezago ajeno al estado de apertura")
    maximo = float(np.max(np.abs(limitado)))
    if maximo > TOL_ECUACIONES:
        raise ValueError(f"Las condiciones de 2027-T1 tienen un residuo de {maximo:g}")
    return dict(ecuaciones_en_2027t1=len(limitado), residuo_maximo_escalado=maximo,
                rezagos_omitidos_sin_efecto=sin_uso)


if __name__ == "__main__":
    modelo, cierre, programa, _, _ = insumos()
    modelo.igualdad_balance = True
    apertura = preparar_apertura(modelo, cierre, programa, medir(modelo.s, ipc_cierre()))
    print(json.dumps(apertura, indent=2, ensure_ascii=False, allow_nan=False))
