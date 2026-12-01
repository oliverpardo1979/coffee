"""Test a zero 2027 public investment program and further adjustment through endogenous VAT."""
from dataclasses import fields

import numpy as np

from programa_fiscal_2027 import CARPETA, ProgramaFiscal, guardar_json, preparar
from coffee_primary_balance import TOLERANCIA_ESTACIONARIA, comprobar_extension
from diagnosticar_cierre_fiscal import presupuesto_terminal
from long_debt_path import PathFailure
from news_path import solve
from sensibilidad_inversion_estacionaria import estacionario, preparar_transicion


def controles(modelo, estado, programa, senda):
    series, control = modelo.verificar(estado, programa, senda)
    final = ProgramaFiscal(**{f.name: getattr(programa, f.name)[-1] for f in fields(programa)})
    ultimo = senda[-1]
    cola, nombres, _, _ = modelo.residual(ultimo, ultimo, ultimo, program=final, details=True)
    j = int(np.argmax(np.abs(cola)))
    d = modelo.unpack(ultimo)
    return dict(
        horizonte_trimestres=len(senda), convergencia=True,
        trimestres=[f"2027-T{i+1}" for i in range(min(4, len(senda)))],
        fiscal={k: (100 * series[k][:4]).tolist() for k in (
            "inversion_programada_sobre_pib", "inversion_publica_sobre_pib", "tarifa_iva",
            "meta_balance_primario_sobre_pib", "balance_primario_sobre_pib", "recaudo_iva_sobre_pib")},
        residuo_maximo_41_ecuaciones=max(control["residuos_por_ecuacion"].values()),
        identidades=control["identidades"], formacion_localmente_concava=control["formacion_localmente_concava"],
        residuo_estacionario_terminal=float(abs(cola[j])), ecuacion_terminal_mayor_residuo=nombres[j],
        deuda_final_sobre_cuatro_veces_pib_trimestral_pct=25 * (d["b"] + d["Z"] * d["bgf"]) / d["y"],
        presupuesto_al_repetir_el_ultimo=presupuesto_terminal(modelo, senda, final))


def ensayar(inversion_lp, tarifa_lp, estacionario_lp, inversion_2027, mejora):
    m, e, p = preparar_transicion(inversion_lp, tarifa_lp, 1536, inversion_2027=inversion_2027,
                                  mejora_balance_2027=mejora)
    ini = m.estado_inicial(e)
    terminal = np.eye(m.n)
    corto, _ = solve(m, terminal, estacionario_lp[None, :], ini, program=p.hasta(1), tol=1e-10)
    resultado = dict(inversion_programada_2027_pct_pib=100 * p.inversion_programada[0],
                     mejora_adicional_meta_2027_pp=100 * mejora,
                     iva_heredado_pct=100 * e["tau_vat"], numero_estados_heredados=len(e),
                     un_trimestre_condicional=controles(m, e, p.hasta(1), corto), horizontes=[])
    anterior = None
    for h in (64, 72, 80, 88, 128, 192, 256, 384, 512, 768, 1024, 1536):
        programa = p.hasta(h)
        aproximacion = (np.tile(estacionario_lp, (h, 1)) if anterior is None else
                        np.vstack((anterior, np.repeat(anterior[-1:], h-len(anterior), axis=0))))
        try:
            if h in (72, 80, 88):
                senda, _ = solve(m, terminal, aproximacion, ini, program=programa, tol=1e-10)
            else:
                senda, _, _ = m.resolver(e, programa, h, aproximacion=aproximacion)
        except PathFailure as exc:
            directo = getattr(exc, "error_directo_cierre_completo", float(np.max(np.abs(exc.residual))))
            resultado["horizontes"].append(dict(horizonte_trimestres=h, convergencia=False,
                                                residuo_maximo_intento_directo=directo, motivo=str(exc)))
            if anterior is None or h >= 128:
                break
            continue
        calidad = controles(m, e, programa, senda)
        resultado["horizontes"].append(calidad)
        if anterior is not None:
            diferencia = float(np.max(np.abs(senda[:12] - anterior[:12])))
            calidad.update(comparado_con_trimestres=len(anterior), diferencia_maxima_primeros_12=diferencia,
                           **comprobar_extension(diferencia, 1e-5, calidad))
            if calidad["ventana_verificada"]:
                break
        anterior = senda
    return resultado


def main():
    modelo, _, programa, _ = preparar(12)
    final = ProgramaFiscal(**{f.name: float(getattr(programa, f.name)[-1]) for f in fields(programa)})
    inicio = modelo.pack(modelo.ss | {"ipc_relativo": final.pib_referencia / modelo.ss["y"]})
    inversion_lp = .026
    punto, referencia = estacionario(modelo, final, inversion_lp, inicio)
    tarifa_lp = referencia["iva_efectivo_pct"] / 100
    pruebas = {nombre: ensayar(inversion_lp, tarifa_lp, punto, apertura, mejora)
               for nombre, apertura, mejora in (
                   ("programa_anterior", None, 0.), ("inversion_cero", 0., 0.),
                   ("inversion_cero_meta_mas_exigente", 0., .05),
                   ("inversion_endogena_meta_mas_exigente", None, .05))}
    guardar_json(CARPETA / "diagnostico_ajuste_2027.json", dict(
        estacionario=dict(inversion_pct_pib=100*inversion_lp, iva_efectivo_pct=100*tarifa_lp),
        unidades="Porcentajes del PIB de cada trimestre, salvo el IVA efectivo en porcentaje de las ventas antes de IVA.",
        politica=("El suplemento a la meta rige en los cuatro trimestres de 2027, manteniendo fijas las brechas y el déficit rezagado. "
                  "Se retira en cuatro pasos iguales durante 2028. El programa converge a la inversión de largo plazo."),
        adelanto_terminal="Repetición del último trimestre en unidades de tendencia.",
        umbrales=dict(residuos_o_identidades=1e-8, primeros_12_entre_horizontes=1e-5,
                      estacionariedad_terminal=TOLERANCIA_ESTACIONARIA), pruebas=pruebas))


if __name__ == "__main__":
    main()
