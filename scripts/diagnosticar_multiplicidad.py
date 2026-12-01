"""Test whether the two COFFEE solutions require a fiscal instrument switch."""
import argparse
import hashlib
from pathlib import Path

import numpy as np
from scipy.sparse import bmat, csc_matrix
from scipy.sparse.linalg import spsolve

from resolver_equilibrio_largo_plazo import CARPETA, guardar_json, insumos, leer_json
from coffee_long_run_equilibrium import TOL_ECUACIONES, TOL_ESTACIONARIA, TOL_SENDA, concavidad_local
from news_path import evaluate, from_coordinates, jacobian, solve, to_coordinates


TRIMESTRES_COMUNES = 40
RESPUESTA_IVA_DEUDA = .10


def instrumentos(modelo, niveles):
    datos = dict(zip(modelo.names, niveles.T))
    inversion = (1 + datos["tau_vat"]) * datos["pd"] * datos["ig"] / datos["y"]
    return inversion, datos["tau_vat"], modelo.deuda_sobre_pib(datos) / 4


class PoliticaDePrueba:
    """Only the two instrument equations change. Shares and rates are fractions."""
    def __init__(self, modelo, referencias, fijo, trimestres=TRIMESTRES_COMUNES):
        self.modelo = modelo
        self.names, self.n, self.level_coordinates = modelo.names, modelo.n, modelo.level_coordinates
        self.inversion, self.iva = referencias[:2]
        self.trimestres = trimestres
        self.inversion_final, self.iva_final, self.deuda_final = fijo

    def residual(self, lag, x, lead, *, program):
        r, nombres, _, v = self.modelo.residual(lag, x, lead, details=True, program=program)
        d = self.modelo.unpack(x)
        deuda_previa = self.modelo.deuda_sobre_pib(self.modelo.unpack(lag)) / 4
        h = len(x)
        temprano = np.arange(h) < self.trimestres
        inversion = np.where(temprano, self.inversion[:h], self.inversion_final)
        iva = np.where(temprano, self.iva[:h], self.iva_final + RESPUESTA_IVA_DEUDA*(deuda_previa-self.deuda_final))
        r[nombres.index("primary_rule_investment")] = (v["pdF"]*d["ig"]/d["y"]-inversion) / .03
        r[nombres.index("primary_rule_vat")] = (d["tau_vat"]-iva) / .05
        return r


def verificar_control(modelo, estado, programa, politica, estacionaria, referencia):
    inicial, terminal = modelo.estado_inicial(estado), np.eye(modelo.n)
    soluciones = []
    for h in (1536, 2048):
        tramo = programa.hasta(h)
        x, _ = solve(politica, terminal, referencia[:h], inicial, program=tramo, tol=1e-12)
        soluciones.append(x)
    corto, largo = soluciones
    lag = np.vstack((inicial, largo[:-1]))
    actual, previo = modelo.unpack(largo), modelo.unpack(lag)
    v = modelo.derive(actual, previo, oil_factor=programa.dotacion_petrolera_relativa)
    cuentas = modelo.accounting(lag, largo, oil_factor=programa.dotacion_petrolera_relativa)
    residuo = float(np.max(np.abs(evaluate(politica, terminal, largo, inicial, program=programa))))
    fijo = largo[-1]
    # The public control and the external program both repeat exactly in this test.
    ultimos = type(programa)(**{k: a[-1:] for k,a in vars(programa).items()})
    repetido = fijo[None, :]
    residuo_fijo = float(np.max(np.abs(estacionaria.residual(repetido,repetido,repetido,program=ultimos))))
    dif_h = float(np.max(np.abs(largo[:len(corto)]-corto)))
    dif_terminal = float(np.max(np.abs(largo[-16:]-fijo)))
    presupuesto, exterior = (float(np.max(np.abs(cuentas[k]/actual["y"])))
                             for k in ("government_budget","balance_of_payments"))
    minimos = {k:float(np.min(v[k])) for k in ("c","H","Hl","yf","vat_base")}
    inv, iva, deuda = instrumentos(modelo, modelo.base + modelo.scales*largo)
    limite = politica.trimestres
    control = max(np.max(np.abs(inv[:limite]-politica.inversion[:limite])),
                  np.max(np.abs(iva[:limite]-politica.iva[:limite])),
                  np.max(np.abs(inv[limite:]-politica.inversion_final)),
                  np.max(np.abs(iva[limite:]-politica.iva_final-
                                RESPUESTA_IVA_DEUDA*(deuda[limite-1:-1]-politica.deuda_final))))
    factores = (modelo.s["beta"]*modelo.s["G"]**(1-modelo.p["sigma"]),
                actual["Pi"][-1]*modelo.s["G"]/actual["R"][-1],
                modelo.s["Pistar"]*modelo.s["G"]/actual["Rf"][-1])
    if (max(residuo,presupuesto,exterior,control)>TOL_ECUACIONES or residuo_fijo>TOL_ESTACIONARIA
            or max(dif_h,dif_terminal)>TOL_SENDA or min(minimos.values())<=0
            or min(np.min(inv),np.min(iva)) < -TOL_ECUACIONES or not all(0 < z < 1 for z in factores)):
        raise ValueError("El contrafactual no supera las pruebas de equilibrio y continuación")
    return dict(inflacion_2027t1_pct=float(100*(actual["Pi"][0]-1)),
                crecimiento_pib_deflactado_ipc_2027t1_pct=float(100*(modelo.s["G"]*actual["y"][0]/estado["y"]-1)),
                iva_2027t1_pct=float(100*iva[0]), inversion_2027t1_pct_pib=float(100*inv[0]),
                balance_primario_2027t1_pct_pib=float(-100*v["dp"][0]/actual["y"][0]),
                deuda_final_pct_cuatro_pib=float(100*deuda[-1]), iva_final_pct=float(100*iva[-1]),
                diferencia_horizontes_1536_2048=dif_h, distancia_terminal=dif_terminal, residuo_41_ecuaciones=residuo,
                residuo_punto_fijo=residuo_fijo, discrepancia_instrumentos=float(control), presupuesto=presupuesto,
                balanza_de_pagos=exterior, minimos=minimos, factores_de_descuento=tuple(map(float,factores)),
                optimalidad_local=concavidad_local(modelo,estado,largo,fijo,programa))


def curva_salario(modelo, estado, programa, raices, puntos=17):
    """Trace the original policy equations, treating the inherited wage as unknown between the two endpoints."""
    h, n = raices["A"].shape
    j_pi, j_w = modelo.index["Pi"], modelo.index["w"]
    terminal, base = np.eye(n), modelo.estado_inicial(estado)
    selector = csc_matrix(([1.], ([0], [j_pi])), shape=(1, h*n))
    extremos = [modelo.unpack(raices[k])["Pi"][0] for k in ("A", "B")]
    objetivos = np.linspace(*extremos,puntos)
    z, salario = to_coordinates(modelo,raices["A"]), estado["w"]

    def evaluar(zz, w, meta):
        x = from_coordinates(modelo,zz)
        inicial = base.copy()
        inicial[j_w] = (w-modelo.base[j_w])/modelo.scales[j_w]
        r = evaluate(modelo,terminal,x,inicial,program=programa)
        condicion = zz[0,j_pi]-np.log(meta/modelo.base[j_pi])
        return np.r_[r.ravel(),condicion],x,inicial

    filas, anteriores = [], []
    for meta in objetivos:
        if len(anteriores)==2:
            (z0,w0),(z1,w1)=anteriores
            z,salario=z1+(z1-z0),w1+(w1-w0)
        for _ in range(25):
            residuo,x,inicial=evaluar(z,salario,meta)
            if np.max(np.abs(residuo))<1e-11:
                break
            matriz=jacobian(modelo,terminal,x,inicial,program=programa)
            inicial_c=inicial.astype(complex)
            inicial_c[j_w]+=1e-20j/modelo.scales[j_w]
            derivada=evaluate(modelo,terminal,x,inicial_c,program=programa).imag.ravel()/1e-20
            ampliada=bmat([[matriz,csc_matrix(derivada[:,None])],[selector,None]],format="csc")
            paso=spsolve(ampliada,-residuo)
            dz,dw=paso[:-1].reshape(h,n),paso[-1]
            factor=1.
            while factor>=1/16384:
                error,_,_=evaluar(z+factor*dz,salario+factor*dw,meta)
                if np.isfinite(error).all() and np.linalg.norm(error)<np.linalg.norm(residuo):
                    z=z+factor*dz
                    salario+=factor*dw
                    break
                factor/=2
            else:
                raise ValueError("Falló la continuación en el salario heredado")
        else:
            raise ValueError("La solución del punto de continuación no convergió")
        anteriores=(anteriores+[(z.copy(),salario)])[-2:]
        filas.append(dict(inflacion_2027t1_pct=float(100*(meta-1)), salario_heredado=float(salario),
                          diferencia_salario_pct=float(100*(salario/estado["w"]-1)),
                          residuo_maximo=float(np.max(np.abs(residuo)))))
    error_final=float(np.max(np.abs(from_coordinates(modelo,z)-raices["B"])))
    if max(error_final, abs(salario-estado["w"]))>TOL_SENDA:
        raise ValueError("La curva no llega a la segunda trayectoria con el salario del cierre")
    return filas, error_final


def ejecutar(carpeta):
    modelo, estado, programa, _, _ = insumos()
    salida = leer_json(carpeta/"verificacion.json")
    archivo = carpeta/"soluciones.npz"
    if hashlib.sha256(archivo.read_bytes()).hexdigest()!=salida["sha256"][archivo.name]:
        raise ValueError("Las soluciones publicadas no coinciden con el archivo de verificación")
    with np.load(archivo) as datos:
        if list(datos["nombres"])!=list(modelo.names):
            raise ValueError("El orden de las variables del archivo no coincide con el modelo")
        niveles={k:datos[k] for k in ("A","B")}
        fijos=[instrumentos(modelo,datos["fijo_"+k][None,:]) for k in niveles]
    comun=np.mean([instrumentos(modelo,x) for x in niveles.values()],axis=0)
    fijo=np.mean(fijos,axis=0)[:,0]
    politica=PoliticaDePrueba(modelo,comun,fijo)
    estacionaria=PoliticaDePrueba(modelo,comun,fijo,trimestres=0)
    coordenadas={k:(x-modelo.base)/modelo.scales for k,x in niveles.items()}
    pruebas={k:verificar_control(modelo,estado,programa,politica,estacionaria,x) for k,x in coordenadas.items()}
    base={}
    for k,x in niveles.items():
        d=dict(zip(modelo.names,x.T))
        base[k]=dict(inflacion_2027t1_pct=100*(d["Pi"][0]-1),
                     inflacion_2027t4_sobre_2026t4_pct=100*(np.prod(d["Pi"][:4])-1),
                     costo_marginal_sobre_precio_productor_2027t1_pct=100*d["mc"][0]/d["pd"][0])
    if abs(pruebas["A"]["inflacion_2027t1_pct"]-pruebas["B"]["inflacion_2027t1_pct"]) < 1e-6:
        raise ValueError("Los arranques identifican la misma trayectoria del contrafactual")
    base_inv,base_iva,_=zip(*(instrumentos(modelo,x) for x in niveles.values()))
    def primera_diferencia(series):
        diferencia=np.flatnonzero(np.abs(series[0]-series[1])>1e-9)
        return int(diferencia[0]+1) if len(diferencia) else None
    curvas={}
    for h in (512,1024):
        tramo=programa.hasta(h)
        raices={k:solve(modelo,np.eye(modelo.n),x[:h],modelo.estado_inicial(estado),
                        program=tramo,tol=1e-11)[0] for k,x in coordenadas.items()}
        filas,error=curva_salario(modelo,estado,tramo,raices)
        curvas[str(h)]=dict(puntos=filas,distancia_a_B_en_toda_la_senda=error)
    informe=dict(trimestres_comunes=TRIMESTRES_COMUNES,respuesta_iva_a_deuda=RESPUESTA_IVA_DEUDA,
                 salario_real_heredado=estado["w"],regla_base=base,
                 primer_trimestre_distinto_contando_desde_2027t1=dict(inversion=primera_diferencia(base_inv),
                                                                     iva=primera_diferencia(base_iva)),
                 inversion_fija_desde_2037_pct_pib=100*fijo[0],iva_referencia_desde_2037_pct=100*fijo[1],
                 deuda_referencia_desde_2037_pct_cuatro_pib=100*fijo[2],
                 contrafactual=pruebas,curva_regla_original=curvas)
    guardar_json(carpeta/"multiplicidad.json",informe)
    return informe


def graficar(informe, archivo):
    import matplotlib.pyplot as plt
    from matplotlib.ticker import FuncFormatter

    puntos = informe["curva_regla_original"]["1024"]["puntos"]
    salario = [p["diferencia_salario_pct"] for p in puntos]
    inflacion = [p["inflacion_2027t1_pct"] for p in puntos]
    fig, ax = plt.subplots(figsize=(7.0, 4.1))
    fig.subplots_adjust(left=.11, right=.96, top=.85, bottom=.26)
    ax.set_axisbelow(True)
    ax.grid(axis="y", color="#e3e8e9", linewidth=.8)
    ax.axvline(0, color="#67787e", linestyle="--", linewidth=1)
    ax.plot(salario, inflacion, color="#155e69", linewidth=2, marker="o", markersize=3)
    for i, label in [(0, "A"), (-1, "B")]:
        ax.scatter(salario[i], inflacion[i], color="#123e46", s=34, zorder=3)
        ax.annotate(label, (salario[i], inflacion[i]), xytext=(-7, 0), textcoords="offset points",
                    color="#123e46", weight="bold", va="center", ha="right")
    ax.set(xlim=(-.12, 2.03), ylim=(3.8,7.0), xticks=[0,.5,1,1.5,2], yticks=[4,4.5,5,5.5,6,6.5,7])
    formato = FuncFormatter(lambda x, pos: f"{x:g}".replace(".",","))
    ax.xaxis.set_major_formatter(formato)
    ax.yaxis.set_major_formatter(formato)
    ax.tick_params(length=0, pad=6)
    ax.spines[["left","right","top"]].set_visible(False)
    ax.spines["bottom"].set_color("#9caaad")
    ax.set_xlabel("Salario real de las firmas en 2026-T4 (% de diferencia frente al cierre estimado)", fontsize=10, labelpad=11)
    ax.set_title("Inflación de 2027-T1, % trimestral", loc="left", fontsize=14, pad=12, weight="bold")
    fig.text(.11,.065,"A y B parten del mismo salario. En los puntos intermedios solo cambia ese dato inicial.",
             fontsize=9, color="#495c62")
    fig.savefig(archivo, dpi=165, facecolor="white")
    plt.close(fig)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--carpeta",type=Path,default=CARPETA/"regla_base")
    parser.add_argument("--grafica",action="store_true",help="Guardar también la figura de salario e inflación.")
    args=parser.parse_args()
    resultado=ejecutar(args.carpeta)
    if args.grafica:
        graficar(resultado,args.carpeta/"salario_inflacion.png")

