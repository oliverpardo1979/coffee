"""Measure the remaining 18 opening conditions in COFFEE units without solving any 2027 variables."""
import calendar
import csv
from math import isclose, log
from statistics import mean, median

from estimar_capital_2026t4 import FUENTES, ROOT, TRIMESTRES, leer_csv, leer_json
from estimar_escala_capital_2026t4 import precios_comprador


BASE = (2017, 2018, 2019)
HISTORIA = (*BASE, 2022, 2023, 2024, 2025)


def media_trimestral(serie, anio, trimestre):
    return mean(serie[f"{anio}-{m:02d}"] for m in range(3*trimestre-2, 3*trimestre+1))


def factores_estacionales(serie):
    """Median quarter / annual mean across complete years; normalize the four factors to mean one."""
    factores = {q: median(serie[f"{a}-T{q}"]/mean(serie[f"{a}-T{j}"] for j in TRIMESTRES)
                          for a in HISTORIA) for q in TRIMESTRES}
    promedio = mean(factores.values())
    return {q: v/promedio for q, v in factores.items()}


def salario_horario(datos, ipc):
    nominal = datos["ingreso_medio_hora_asalariados_cop"]
    real_mensual = {mes: v/(ipc[mes]/100) for mes,v in nominal.items()}
    real = {(a,q): media_trimestral(real_mensual,a,q) for a in (*HISTORIA,2026) for q in TRIMESTRES
            if (a,q) < (2026,4)}
    # A centered four-quarter average separates within-year seasonality from the underlying wage trend.
    por_fecha = {4*a+q-1: valor for (a,q),valor in real.items()}
    razones = {q: [] for q in TRIMESTRES}
    for a in HISTORIA:
        for q in TRIMESTRES:
            j = 4*a+q-1
            if all(k in por_fecha for k in range(j-2,j+3)):
                tendencia = sum(por_fecha[j+h]*peso for h,peso in zip(range(-2,3),(1,2,2,2,1)))/8
                razones[q].append(real[a,q]/tendencia)
    assert min(map(len,razones.values())) >= 4
    factores = {q: median(valores) for q,valores in razones.items()}
    centro = mean(factores.values())
    factores = {q: x/centro for q,x in factores.items()}
    paso = median(real[a,4]/real[a,3] for a in HISTORIA)
    real[2026,4] = real[2026,3]*paso
    return {q: real[2026,q]/factores[q] for q in (2,3,4)}, factores, paso


def trabajo_y_salarios(datos, pib_original, actividad, ipc, s, p):
    to = datos["ocupacion_sa_pct"].copy()
    for mes in ("11", "12"):
        to["2026-"+mes] = to["2026-10"]
    horas = datos["horas_semanales_por_ocupado"]
    h = {f"{a}-T{q}": media_trimestral(horas, a, q) for a in (*HISTORIA, 2026)
         for q in TRIMESTRES if (a, q) < (2026, 4)}
    fh = factores_estacionales(h)
    h["2026-T4"] = h["2026-T3"]*fh[4]/fh[3]
    esfuerzo = {t: media_trimestral(to, int(t[:4]), int(t[-1]))/100 * v/fh[int(t[-1])] for t, v in h.items()}
    horas_base = mean(esfuerzo[f"{a}-T{q}"] for a in BASE for q in TRIMESTRES)
    d1 = datos["remuneracion_asalariados_gasto_s1_mm_cop"].copy()
    crecimiento = sum(d1[f"2026-T{q}"] for q in (1,2))/sum(d1[f"2025-T{q}"] for q in (1,2))
    for q in (3,4):
        d1[f"2026-T{q}"] = d1[f"2025-T{q}"]*crecimiento
    participacion = {t: monto/pib_original[t] for t, monto in d1.items()}
    fs = factores_estacionales(participacion)
    base = [f"{a}-T{q}" for a in BASE for q in TRIMESTRES]
    cuota_base = sum(d1[t] for t in base)/sum(pib_original[t] for t in base)
    if p["eta_o"] != p["eta_l"]:
        raise ValueError("La inversión analítica de la oferta de trabajo requiere las dos curvaturas iguales")
    medicion = {}
    for q in (2,3,4):
        t = f"2026-T{q}"
        n = s["N"] * esfuerzo[t]/horas_base
        v = s["v"]*(n/s["N"])**p["eta_o"]
        cuota = participacion[t]/fs[q]
        # Normalize the observed domestic employer-compensation share to the model wage bill in the reference period.
        w = (s["w"]*s["N"]/s["GDP"]) * (cuota/cuota_base) * actividad[t]["y"]/n
        n_o = ((1-s["tau_N_o"])*v/((1+s["tau_c"])*s["zN"]))**(1/p["eta_o"])
        n_l = ((1-s["tau_N_l"])*v/((1+s["tau_c"])*s["zN"]))**(1/p["eta_l"])
        assert isclose(n, (1-p["f"])*n_o+p["f"]*n_l)
        medicion[t] = dict(N=n, v=v, w_por_masa_salarial=w, cuota_D1_sa=cuota, D1_mm_cop=d1[t],
                           horas_semanales_sa=h[t]/fh[q], ocupacion_sa_pct=media_trimestral(to,2026,q))
    ingreso_hora, fs_hora, paso_hora = salario_horario(datos, ipc)
    t2 = medicion["2026-T2"]
    for q in (2,3,4):
        t = f"2026-T{q}"
        # Anchor the employer price to observed Q2 compensation, then update its real level with hourly employee earnings.
        medicion[t]["w"] = (t2["w_por_masa_salarial"] * ingreso_hora[q]/ingreso_hora[2]
                           * actividad["2026-T2"]["escala"]/actividad[t]["escala"])
        medicion[t]["ingreso_hora_real_sa_pesos_dic2018"] = ingreso_hora[q]
    t3, t4 = medicion["2026-T3"], medicion["2026-T4"]
    pi = actividad["2026-T4"]["ipc"]/actividad["2026-T3"]["ipc"]
    # The fixed markup is a sensitivity, not a wage-setting condition imposed on the initial state.
    return (dict(v=t4["v"], w=t4["w"], piw=pi*s["G"]*t4["w"]/t3["w"]),
            dict(trimestres=medicion, horas_por_persona_base=horas_base, cuota_D1_base=cuota_base,
                 crecimiento_D1_primer_semestre=crecimiento-1, factores_horas=fh, factores_cuota_D1=fs,
                 factores_ingreso_hora_real=fs_hora, paso_historico_ingreso_hora_real_T4_T3=paso_hora,
                 piw_si_salario_real_sa_constante=pi,
                 piw_si_masa_salarial=pi*s["G"]*t4["w_por_masa_salarial"]/t3["w_por_masa_salarial"],
                 w_si_margen_salarial_estacionario=t4["v"]*s["w"]/s["v"],
                 piw_si_margen_estacionario=pi*s["G"]*t4["v"]/t3["v"]))


def estimar_heredados(cierre, escala, pib_nominal_sa):
    datos = leer_json(FUENTES/"series_estados_heredados.json")
    calibracion = leer_json(ROOT/"outputs/steady_state_g26_r31/solution.json")
    s, p = calibracion["state"], calibracion["parameters"]
    base = cierre["estado_inicial_parcial"]
    with (FUENTES/"observaciones.csv").open(encoding="utf-8", newline="") as f:
        obs = {(r["serie"],r["periodo"]): float(r["valor"]) for r in csv.DictReader(f)}
    panel = leer_csv("panel_fiscal_pib.csv","periodo")
    tributos = leer_csv("tributos_e_importaciones.csv","periodo")
    pib_original = {t: panel[t]["pib_nominal_original_mm_cop"]-v["dian_impuesto_consumo_bruto"]
                    for t,v in tributos.items() if t in panel and v["dian_impuesto_consumo_bruto"] is not None}
    razones = cierre["deuda_y_activos_gnc_estimados_2026t4"]["razones_para_coffee"]
    pib_original["2026-T4"] = razones["pib_trimestral_antes_de_impuesto_selectivo_billones_cop"]*1000
    ipc = {m: v["ipc_nacional_dic2018_100"] for m,v in leer_csv("ipc_nacional_mensual.csv","mes").items()}
    ipc.update({f"2026-{m}": v for m,v in zip((10,11,12),escala["ipc_oct_nov_dic"],strict=True)})
    ipc_us = datos["ipc_eeuu_1982_84_100"].copy()
    ipc_us.update({"2026-11": ipc_us["2026-10"], "2026-12": ipc_us["2026-10"]})
    a4 = escala["escala_t4_en_billones_deflactados_por_ipc_base100"]
    actividad = {}
    for q in TRIMESTRES:
        t = f"2026-T{q}"
        pi_m = media_trimestral(ipc,2026,q)
        bruto = (panel[t]["pib_nominal_original_mm_cop"] if q < 4 else
                 cierre["gnc_trimestre_estimado_sin_desestacionalizar"]["pib_nominal_t4_miles_de_millones_cop"])
        nominal_sa = pib_nominal_sa[q-1]/1000 * pib_original[t]/bruto
        a = a4/s["G"]**(4-q)
        actividad[t] = dict(ipc=pi_m, ipc_us=media_trimestral(ipc_us,2026,q), escala=a,
                            pib_sa_sin_selectivo_billones=nominal_sa, y=nominal_sa/(pi_m/100*a))
    t3, t4 = actividad["2026-T3"], actividad["2026-T4"]
    assert isclose(t4["y"],base["y"])
    ipc_ref = media_trimestral(ipc,2025,4)*s["Pi"]**4
    nuevos = {f"y{j}": actividad[f"2026-T{4-j}"]["y"] for j in (1,2,3)}
    nuevos["ipc_relativo"] = t4["ipc"]/ipc_ref
    pi = t4["ipc"]/t3["ipc"]
    precios = {}
    for ref, o in escala["opciones"].items():
        # The capital measurement carries the Q3 investment deflator into Q4. Hold the effective VAT rate across these two quarters.
        pd3, pf3 = precios_comprador(o["pI"]*pi, p)
        precios[ref] = dict(pd_t3=pd3/(1+base["tau_vat"]), pf_t3=pf3/(1+base["tau_vat"]),
                            pid=pi*o["pdF"]/pd3, pif=pi*o["pfF"]/pf3)
    central = precios[escala["referencia_de_precios_adoptada"]]
    nuevos.update(pid=central["pid"], pif=central["pif"])

    ext = cierre["posicion_y_costo_externos_estimados_2026t4"]
    e = ext["unidades_modelo"]["trm_cop_usd"]
    bilateral = {m: valor*ipc_us[m]/ipc[m] for m, valor in datos["trm_media_mes_cop_usd"].items()}
    z = s["real_exchange_rate"]*e*t4["ipc_us"]/t4["ipc"]/mean(bilateral.values())
    en_modelo = t4["y"]/t4["pib_sa_sin_selectivo_billones"]
    deuda = cierre["deuda_y_activos_gnc_estimados_2026t4"]["saldos_billones_cop"]
    b = deuda["interna_bruta"]*en_modelo
    bgf = deuda["externa_bruta"]*en_modelo/z
    bf = ext["unidades_modelo"]["bf_neto_billones_cop"]*en_modelo/z
    brecha = (b+z*(bgf-bf))/base["y"] - (s["b"]+s["bgf"]-s["bf"])
    prima = base["Rf"]/ext["r_estrella_bruto_trimestral_cierre"]
    u = log(prima/(1+s["premium"]))-p["Phi"]*brecha
    nuevos.update(Z=z, b=b, bgf=bgf, bf=bf, u=u)

    importados = {}
    for q in (2,3):
        t = f"2026-T{q}"
        total = datos["importaciones_totales"][t]
        fob_cif = total["fob_millones_usd"]/total["cif_millones_usd"]
        assert 0 < fob_cif < 1
        cif = obs["importaciones_materias_primas_e_intermedios",t]
        usd = cif*fob_cif*t4["ipc_us"]/actividad[t]["ipc_us"]
        md = usd*e/1e6*en_modelo/(z*s["Pstar_M_real"])
        importados[t] = dict(cif_millones_usd=cif, fob_cif=fob_cif, fob_millones_usd=cif*fob_cif,
                             md_si_volumen_de_ese_trimestre=md)
    nuevos["md"] = importados["2026-T3"]["md_si_volumen_de_ese_trimestre"]
    salarios, laboral = trabajo_y_salarios(datos, pib_original, actividad, ipc, s, p)
    nuevos.update(salarios)

    trm = leer_csv("exportaciones_petroleras_trm.csv","mes")
    petroleo = {}
    for q in (1,2,3):
        t = f"2026-T{q}"
        precio = datos["canasta_venta_crudo_ecopetrol_usd_barril"][t]["precio"]
        monto = brent = 0.
        for m in range(3*q-2,3*q+1):
            mes = f"2026-{m:02d}"
            barriles = obs["produccion_fiscalizada_crudo",mes]*calendar.monthrange(2026,m)[1]
            monto += barriles*precio*trm[mes]["trm_media_calendario_cop_usd"]/1e12
            brent += obs["valor_produccion_a_brent_aproximado",mes]/1000
        petroleo[t] = dict(precio_crudo_usd_barril=precio, produccion_valorada_billones_cop=monto,
                           brent_billones_cop=brent, rezago_en_unidades_t4=monto*en_modelo,
                           rezago_si_brent=brent*en_modelo)
        nuevos[f"oil{4-q}"] = monto*en_modelo
    assert len(nuevos) == 18 and not nuevos.keys() & base.keys()
    return dict(corte=datos["corte"], revision="2026-12-01", estados_incorporados=nuevos, actividad=actividad,
                ipc_referencia_t4=ipc_ref, inflacion_ipc_t4_sobre_t3_bruta=pi, precios=precios,
                tipo_cambio_real_base_2017_2019=mean(bilateral.values()),
                Z_si_base_bilateral_2019=z*mean(bilateral.values())/mean(v for m,v in bilateral.items() if m.startswith("2019")),
                prima_bruta_cierre=prima, brecha_deuda_ec53=brecha,
                u_si_tasa_mundial_estacionaria=log(base["Rf"]/s["Rstar"]/(1+s["premium"]))-p["Phi"]*brecha,
                deuda_bruta_sobre_pib_ajustado=(b+z*bgf)/base["y"],
                insumos_importados=importados, trabajo_y_salarios=laboral, petroleo=petroleo)
