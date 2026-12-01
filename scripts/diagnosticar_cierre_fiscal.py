"""Check the steady debt anchor, the terminal public budget and the full-state Newton residual."""
from dataclasses import fields

import numpy as np
from scipy.optimize import root

from programa_fiscal_2027 import CARPETA, ProgramaFiscal, guardar_json, preparar
from long_debt_path import PathFailure
from news_path import solve


def comprobar_ancla(modelo, programa, tarifa):
    """Fix VAT and steady debt. Recover the investment share needed to satisfy the public budget."""
    cero = np.zeros(modelo.n)
    _, nombres, _, _ = modelo.residual(cero, cero, cero, program=programa, details=True)
    fila_iva = nombres.index("primary_rule_vat")
    fila_ig = nombres.index("primary_rule_investment")
    fila_ipc = nombres.index("relative_CPI_level")

    def condiciones(x):
        d = modelo.unpack(x)
        r = modelo.residual(x, x, x, program=programa)
        deuda = (d["b"] + d["Z"]*d["bgf"]) / d["y"]
        r[fila_iva] = (d["tau_vat"] - tarifa) / .05
        r[fila_ig] = deuda / programa.deuda_pib_referencia_previa - 1.
        # At trend inflation the CPI level is free. Set the nominal GDP gap to zero for this test.
        r[fila_ipc] = d["ipc_relativo"]*d["y"]/programa.pib_referencia - 1.
        return r

    resultado = root(condiciones, cero, tol=1e-10)
    if not resultado.success or np.max(np.abs(resultado.fun)) > 1e-9:
        raise ValueError("Falló la prueba estacionaria de deuda a IVA dado")
    x = resultado.x
    d = modelo.unpack(x)
    originales, _, _, v = modelo.residual(x, x, x, program=programa, details=True)
    inversion = v["pdF"]*d["ig"]/d["y"]
    otros = float(np.max(np.abs(np.delete(originales, fila_ig))))
    cuentas = modelo.accounting(x, x)
    if otros > 1e-8 or min(d["y"], d["k"], d["kg"], d["b"], d["bgf"], v["H"], v["Hl"]) <= 0:
        raise ValueError("La prueba del ancla incumple las demás condiciones del modelo")
    if max(abs(cuentas[k]/d["y"]) for k in ("government_budget", "balance_of_payments")) > 1e-8:
        raise ValueError("Las cuentas del candidato estacionario no cuadran")
    return dict(iva_pct=100*tarifa, deuda_sobre_pib_anual_representativo_pct=25*(
        d["b"]+d["Z"]*d["bgf"])/d["y"], balance_primario_pct_pib=-100*v["dp"]/d["y"],
        inversion_necesaria_pct_pib=100*inversion, inversion_programada_pct_pib=100*programa.inversion_programada,
        inversion_necesaria_menos_programada_pp=100*(inversion-programa.inversion_programada),
        residuo_maximo_original_excepto_regla_inversion=otros)


def presupuesto_terminal(modelo, x, programa_final):
    """Repeat final allocations once, comparing the actual primary balance with the debt-stabilizing one."""
    u = x[-1]
    d = modelo.unpack(u)
    v = modelo.derive(d, d, oil_factor=programa_final.dotacion_petrolera_relativa)
    s = modelo.s
    requerido = ((d["R"]/(d["Pi"]*s["G"])-1)*d["b"]
                 + (d["Rf"]/(s["Pistar"]*s["G"])-1)*d["Z"]*d["bgf"]) / d["y"]
    generado = -v["dp"]/d["y"]
    cuenta = modelo.accounting(u, u, oil_factor=programa_final.dotacion_petrolera_relativa)
    np.testing.assert_allclose(requerido-generado, cuenta["government_budget"]/d["y"], atol=1e-12, rtol=0)
    return dict(horizonte=len(x), balance_primario_si_se_repite_pct_pib=100*generado,
                balance_primario_para_deuda_constante_pct_pib=100*requerido,
                excedente_para_amortizar_deuda_pp=100*(generado-requerido),
                inversion_ejecutada_pct_pib=100*v["pdF"]*d["ig"]/d["y"],
                inversion_programada_pct_pib=100*programa_final.inversion_programada, iva_pct=100*d["tau_vat"])


def intento_central(modelo, estado, programa):
    """Locate residuals at the actual opening state, before any numerical continuation."""
    h = 128
    pr = programa.hasta(h)
    inicial = modelo.estado_inicial(estado)
    try:
        x, _ = solve(modelo, np.eye(modelo.n), np.zeros((h,modelo.n)), inicial, program=pr, tol=1e-10)
        converge = True
    except PathFailure as fallo:
        x = fallo.x
        converge = False
    lag = np.vstack((inicial,x[:-1]))
    r, nombres, _, v = modelo.residual(lag, x, np.vstack((x[1:],x[-1])), program=pr, details=True)
    d = modelo.unpack(x)
    indices = np.argsort(-np.max(np.abs(r),axis=1))[:3]
    principales = []
    for j in indices:
        t = int(np.argmax(np.abs(r[j])))
        principales.append(dict(ecuacion=nombres[j], trimestre=f"{2027+t//4}-T{1+t%4}",
                                residuo_escalado_absoluto=float(abs(r[j,t]))))
    return dict(horizonte=h, converge=converge, mayores_residuos=principales,
                diferencia_absoluta_deficit_realizado_2027t1_pp=float(100*abs(d["deficit_primario"][0]-v["dp"][0]/d["y"][0])))


def main():
    # Reproduce the published diagnosis of the previous upward-only instrument.
    modelo, estado, programa, _ = preparar(256, velocidad_retorno_iva=0.)
    final = ProgramaFiscal(**{f.name:float(getattr(programa,f.name)[-1]) for f in fields(programa)})
    anclas = [comprobar_ancla(modelo, final, tau) for tau in (modelo.s["tau_vat"], estado["tau_vat"])]
    np.testing.assert_allclose(anclas[0]["inversion_necesaria_menos_programada_pp"],0.,atol=1e-9)
    margen = modelo.p["theta_w"]/(modelo.p["theta_w"]-1.)
    sensibilidad = estado | {"w": margen*estado["v"]}
    corta, _, _ = modelo.resolver(sensibilidad, programa.hasta(128), 128)
    guess = np.vstack((corta,np.repeat(corta[-1:],128,axis=0)))
    larga, _, _ = modelo.resolver(sensibilidad, programa, 256, aproximacion=guess)
    guardar_json(CARPETA/"diagnostico_cierre_fiscal.json", dict(
        tasa_crecimiento_real_anual=modelo.s["G"]**4-1,
        fraccion_financiamiento_interno=modelo.p["phi_B"], prueba_deuda_estacionaria=anclas,
        sensibilidad_salarial_trimestre_adicional=[presupuesto_terminal(modelo,x,final) for x in (corta,larga)],
        intento_directo_cierre_central=intento_central(modelo,estado,programa)))


if __name__ == "__main__":
    main()
