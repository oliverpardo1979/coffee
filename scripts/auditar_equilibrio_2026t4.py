"""Audit the equilibrium conditions and the numerical boundary with the dated Colombian state."""
from dataclasses import replace

import numpy as np
from scipy.sparse.linalg import spsolve

from programa_fiscal_2027 import CARPETA, preparar, guardar_json, leer_json
from coffee_primary_balance import comprobar_extension
from long_debt_path import PathFailure
from news_path import evaluate, from_coordinates, jacobian, solve, to_coordinates
from regla_fiscal_48 import COEFICIENTES_ADOPTADOS_COLOMBIA


def trimestre(modelo, estado, programa, x, adelanto):
    series, control = modelo.verificar(estado, programa, x, adelanto_terminal=adelanto)
    return dict(residuo_maximo_41_ecuaciones=max(control["residuos_por_ecuacion"].values()),
                presupuesto_publico_sobre_pib=control["identidades"]["presupuesto_publico_sobre_pib"],
                balanza_pagos_sobre_pib=control["identidades"]["balanza_de_pagos_sobre_pib"],
                iva_presupuesto_y_compras_sobre_pib=control["identidades"]["iva_presupuesto_y_compras_sobre_pib"],
                formacion_localmente_concava=control["formacion_localmente_concava"],
                curvatura_maxima_formacion_capital=control["curvatura_maxima_formacion_capital"],
                residuo_si_se_repite_ultimo_trimestre=control["residuo_estacionario_terminal"],
                balance_primario_pct_pib=(100*series["balance_primario_sobre_pib"]).tolist(),
                meta_balance_primario_pct_pib=(100*series["meta_balance_primario_sobre_pib"]).tolist())


def verificar_derivadas(modelo, estado, programa):
    """Check the entire stacked matrix off the steady state, on both sides of the fiscal kinks."""
    h, n = 4, modelo.n
    pr = programa.hasta(h)
    generador = np.random.default_rng(2027)
    x = generador.normal(0,.002,(h,n))
    x[:,modelo.index["tau_vat"]] = .063-modelo.ss["tau_vat"] + np.arange(h)*.0005
    z = to_coordinates(modelo,x)
    inicial = modelo.estado_inicial(estado)
    lag = np.vstack((inicial,x[:-1]))
    adelanto = np.vstack((x[1:],x[-1]))
    l, d = modelo.unpack(lag), modelo.unpack(x)
    _, etiquetas, _, v = modelo.residual(lag,x,adelanto,program=pr,details=True)
    antes = (v["dp"]-v["pdF"]*d["ig"]+(d["tau_vat"]-l["tau_vat"])*v["vat_base"])/d["y"] + pr.inversion_programada
    base = v["vat_base"]/d["y"]
    rebaja_plena = modelo.velocidad_retorno_iva*(l["tau_vat"]-modelo.s["tau_vat"])
    rho = COEFICIENTES_ADOPTADOS_COLOMBIA["rho_D"]
    terminal = np.eye(n)
    errores = {}
    rezagos_activos = set()
    for nombre,brecha in (("inversion_parcial",.5*pr.inversion_programada),
                          ("iva_al_alza",1.5*pr.inversion_programada),
                          ("rebaja_limitada_por_excedente",-.5*base*rebaja_plena),
                          ("rebaja_plena",-2*base*rebaja_plena)):
        meta = antes-brecha
        ajuste = (meta-modelo.meta(l,d,pr))/(1-rho)
        caso = replace(pr,deficit_tendencial=pr.deficit_tendencial+ajuste)
        np.testing.assert_allclose(modelo.meta(l,d,caso),meta,rtol=0,atol=1e-12)
        enlaces = ((None,nombre),((1,.35),"enlace_parcial")) if nombre=="inversion_parcial" else ((None,nombre),)
        for enlace,prueba in enlaces:
            J = jacobian(modelo,terminal,x,inicial,program=caso,link=enlace).toarray()
            diferencias = []
            for j in range(h*n):
                delta = np.zeros_like(z)
                delta.flat[j] = 1e-6
                mas = evaluate(modelo,terminal,from_coordinates(modelo,z+delta),inicial,program=caso,link=enlace)
                menos = evaluate(modelo,terminal,from_coordinates(modelo,z-delta),inicial,program=caso,link=enlace)
                columna = ((mas-menos)/2e-6).ravel()
                diferencias.append(float(np.max(abs(J[:,j]-columna))/max(1.,np.max(abs(columna)))))
            errores[prueba] = max(diferencias)
        for j,k in enumerate(modelo.names):
            pert = lag.astype(complex)
            pert[:,j] += 1e-20j
            deriv = modelo.residual(pert,x,adelanto,program=caso).imag/1e-20
            if np.max(abs(deriv))>1e-9:
                rezagos_activos.add(k)
    assert len(set(etiquetas))==n and rezagos_activos==set(modelo.estados_heredados)
    assert max(errores.values())<1e-6
    return dict(ecuaciones=etiquetas,coordenadas_rezagadas=sorted(rezagos_activos),
                paso_diferencia_central=1e-6,error_relativo_maximo_por_columna=errores)


def verificar_precios(modelo, estado, programa):
    """Differentiate the nominal profits of a single variety, holding aggregates fixed (13, 23, 34)."""
    n, p, s = modelo.n, modelo.p, modelo.s
    x = np.random.default_rng(23).normal(0,.012,(2,n))
    inicial = modelo.estado_inicial(estado)
    lag, hoy, sig = inicial[None,:], x[:1], x[1:]
    anterior, d, prox = (modelo.unpack(a) for a in (lag,hoy,sig))
    res, nombres, _, v = modelo.residual(lag,hoy,sig,details=True,program=programa.hasta(1))
    futuro = modelo.derive(prox,d)
    descuento = s["beta"]*(futuro["H"]/v["H"])**(-p["sigma"])/(prox["Pi"]*s["G"]**p["sigma"])
    errores = {}
    for tipo, clave, inf, elasticidad, zeta, iota, costo, cantidad, cantidad_f in (
            ("Phillips_wage","w","piw","theta_w","zeta_w","iota_w",d["v"],v["N"],futuro["N"]),
            ("Phillips_domestic","pd","pid","theta_d","zeta_d","iota_d",d["mc"],d["yd"],prox["yd"]),
            ("Phillips_imported","pf","pif","theta_f","zeta_f","iota_f",(1+s["tau_a"])*v["mcf"],v["yf"],futuro["yf"])):
        referencia = s["Pi"]*(s["G"] if clave=="w" else 1.)
        ajuste = d[inf]/(anterior[inf]**p[iota]*referencia**(1-p[iota]))
        ajuste_f = prox[inf]/(d[inf]**p[iota]*referencia**(1-p[iota]))
        ventas_f = prox["Pi"]*s["G"]*prox[clave]*cantidad_f/(d[clave]*cantidad)
        def beneficio(u):
            ingreso_neto = (u-costo/d[clave])*u**(-p[elasticidad])
            costo_hoy = .5*p[zeta]*(u*ajuste-1)**2
            costo_futuro = .5*p[zeta]*(ajuste_f/u-1)**2
            return ingreso_neto-costo_hoy-descuento*ventas_f*costo_futuro
        paso = 1e-4
        derivada = (beneficio(1-2*paso)-8*beneficio(1-paso)+8*beneficio(1+paso)-beneficio(1+2*paso))/(12*paso)
        errores[tipo] = float(abs(res[nombres.index(tipo),0]+derivada.item()))
    assert max(errores.values())<1e-8
    return errores


def probar_sin_auxiliar(modelo, estado, programa):
    """Eliminate d_t = (G_t - Rec_t) / Y_t exactly at each trial; the roots are unchanged."""
    h, n = len(programa.inversion_programada), modelo.n
    inicial = modelo.estado_inicial(estado); terminal = np.eye(n)
    x = np.zeros((h,n))
    etiquetas = modelo.residual(x,x,x,details=True,program=programa)[1]
    fila, col = etiquetas.index("realized_primary_deficit"), modelo.index["deficit_primario"]
    ids = np.arange(h*n).reshape(h,n)
    filas, cols = np.delete(ids,fila,axis=1).ravel(), np.delete(ids,col,axis=1).ravel()
    def imponer(z):
        trayectoria = from_coordinates(modelo,z)
        d = modelo.unpack(trayectoria)
        lag = modelo.unpack(np.vstack((inicial,trayectoria[:-1])))
        v = modelo.derive(d,lag,oil_factor=programa.dotacion_petrolera_relativa)
        trayectoria[:,col] = (v["dp"]/d["y"]-modelo.base[col])/modelo.scales[col]
        return trayectoria
    z = to_coordinates(modelo,x)
    for it in range(51):
        x = imponer(z)
        f = evaluate(modelo,terminal,x,inicial,program=programa)
        if np.max(np.abs(f))<1e-10 or it==50: break
        J = jacobian(modelo,terminal,x,inicial,program=programa)
        diag = J[ids[:,fila]][:,ids[:,col]].diagonal()
        inv = J[ids[:,fila]][:,cols].multiply((1/diag)[:,None])
        reducido = J[filas][:,cols] - J[filas][:,ids[:,col]] @ inv
        dz = np.zeros_like(z)
        dz.flat[cols] = spsolve(reducido.tocsc(),-f.ravel()[filas])
        paso = 1.
        while paso>=1/16384:
            ff = evaluate(modelo,terminal,imponer(z+paso*dz),inicial,program=programa)
            if np.isfinite(ff).all() and np.linalg.norm(ff)<np.linalg.norm(f): break
            paso /= 2
        if paso<1/16384: break
        z += paso*dz
    t,j = np.unravel_index(np.argmax(abs(f)),f.shape)
    lag = np.vstack((inicial,x[:-1]))
    v = modelo.derive(modelo.unpack(x),modelo.unpack(lag),oil_factor=programa.dotacion_petrolera_relativa)
    d = modelo.unpack(x)
    return dict(horizonte=h,converge=bool(np.max(abs(f))<1e-10),iteraciones=it,
                error_maximo_identidad_deficit_pp=float(100*np.max(abs(d["deficit_primario"]-v["dp"]/d["y"]))),
                mayor_residuo_escalado=float(abs(f[t,j])),ecuacion=etiquetas[j],periodo=f"{2027+t//4}-T{1+t%4}")


def auditar():
    m,e,p,_ = preparar(128)
    ini, T = m.estado_inicial(e), np.eye(m.n)
    p1,p2 = p.hasta(1),p.hasta(2)
    corto = {}
    for nombre,fin in (("adelanto_igual_a_T1",T),("adelanto_de_referencia",np.zeros_like(T))):
        x,_ = solve(m,fin,np.zeros((1,m.n)),ini,program=p1,tol=1e-11)
        corto[nombre] = trimestre(m,e,p1,x,fin@x[-1])
    dos,_,enlaces = m.resolver_por_enlace(e,p2,2,tolerancia=1e-11)
    etapas = enlaces[-1]["pesos"]
    control_dos = trimestre(m,e,p2,dos,dos[-1])
    p4 = p.hasta(4)
    cuatro,_,enlaces_cuatro = m.resolver_por_enlace(e,p4,4)
    control_cuatro = trimestre(m,e,p4,cuatro,cuatro[-1])
    def intento_directo(h):
        try:
            x,_ = solve(m,T,np.zeros((h,m.n)),ini,program=p.hasta(h),tol=1e-10)
            return dict(converge=True,controles=trimestre(m,e,p.hasta(h),x,x[-1]))
        except PathFailure as exc:
            actual = m.unpack(exc.x[:1])
            v = m.derive(actual,m.unpack(ini[None,:]),oil_factor=p.dotacion_petrolera_relativa[:1])
            fiscal = m.accounting(ini[None,:],exc.x[:1],oil_factor=p.dotacion_petrolera_relativa[:1])
            return dict(converge=False,residuo_maximo=float(abs(exc.residual).max()),
                        diferencia_identidad_deficit_T1_pp=float(100*abs(actual["deficit_primario"]-v["dp"]/actual["y"])[0]),
                        residuo_presupuesto_publico_T1_pp=float(100*abs(fiscal["government_budget"]/actual["y"])[0]))
    inicial = m.ss | e
    pd, pf = (inicial[k]*(1+e["tau_vat"]) for k in ("pd","pf"))
    theta = m.p["theta_c"]; omega=m.p["omega_c"]
    cpi = (omega*pd**(1-theta)+(1-omega)*pf**(1-theta))**(1/(1-theta))
    assert abs(cpi-1)<1e-12
    diagnostico = leer_json(CARPETA/"diagnostico_retorno_iva_2027.json")
    sensibilidad = diagnostico["sensibilidad_margen_salarial"]
    largo = sensibilidad["ensayos"][-1]
    comparacion = sensibilidad["comparaciones"][-1]
    controles = dict(formacion_localmente_concava=largo["curvatura_maxima_capital"]<=0,
                     residuo_estacionario_terminal=largo["residuo_estacionario_terminal"])
    verificacion = comprobar_extension(comparacion["diferencia_maxima"],diagnostico["tolerancia_entre_horizontes"],
                                       controles,diagnostico["tolerancia_residuo_estacionario_terminal"])
    return dict(estados_iniciales=e,indice_precios_heredados=float(cpi),
                comprobacion_jacobiano=verificar_derivadas(m,e,p),
                derivada_beneficio_por_variedad=verificar_precios(m,e,p),
                un_trimestre_condicional=corto,
                dos_trimestres=dict(newton_desde_estacionario=intento_directo(2),
                    valor_final_del_enlace=etapas[-1],etapas_enlace=etapas,controles=control_dos),
                cuatro_trimestres=dict(enlaces=enlaces_cuatro,controles=control_cuatro),
                intento_central_128=intento_directo(128),identidad_deficit_eliminada=probar_sin_auxiliar(m,e,p),
                verificacion_sensibilidad_salarial=dict(horizontes=comparacion["horizontes"],**controles,**verificacion),
                factor_de_descuento_de_patrimonio_acotado=m.s["beta"]*m.s["G"]**(1-m.p["sigma"]))


if __name__=="__main__":
    with np.errstate(over="ignore",invalid="ignore",divide="ignore"):
        resumen = auditar()
    guardar_json(CARPETA/"auditoria_equilibrio_2026t4.json",resumen)
