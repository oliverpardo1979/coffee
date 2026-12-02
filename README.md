# COFFEE — objetivo y protocolo de la réplica

El objetivo es reconstruir el modelo de Herrera-Rojas, López-Valenzuela, Ospina-Tejeiro y Bejarano (2025), verificar su calibración e intentar reproducir la Figura 5. La aplicación posterior compara ajuste fiscal ordenado y ajuste impuesto por financiamiento, sin imponer de antemano cuál tiene menor costo de consumo.

El manuscrito de la aplicación colombiana se mantiene en [paper/index.html](paper/index.html) y se lee en la [página de investigación de Oliver Pardo](https://oliverpardoeconomia.com/investigacion/coffee). Al incorporar una decisión o un resultado verificado, se actualizan el registro de decisiones y la sección correspondiente del manuscrito. El sitio publica una copia del mismo archivo.

La [trayectoria de referencia con la regla fiscal vinculante](outputs/coffee_original_2026t4/README.md#meta-trimestral-de-balance-primario) se reproduce con `python scripts/resolver_equilibrio_largo_plazo.py`. En 2027-T1 el balance primario pasa de −4,66 % a −3,43 % del PIB trimestral, la inversión alcanza 6,52 % del PIB y la tarifa efectiva de IVA se conserva en 5,71 %. La inversión llega a cero en 2029-T1 y el IVA sube a 5,82 %. Entre las siete trayectorias verificadas el primer aumento ocurre entre 2028-T3 y 2029-T1. [Resultados](outputs/coffee_original_2026t4/inversion_residual/trayectoria.csv) · [Gráfica](outputs/coffee_original_2026t4/inversion_residual/balance_e_inversion.png) · [Verificación](outputs/coffee_original_2026t4/inversion_residual/verificacion.json)

La [definición de equilibrio desde la apertura de 2027-T1](https://oliverpardoeconomia.com/investigacion/coffee#equilibrio-apertura-2027) identifica los 28 estados heredados y las decisiones de cada trimestre. La inversión puede superar el programa. La tarifa aumenta únicamente cuando la inversión se agota y todavía falta ajuste. Se verifica el recaudo de IVA usando las ventas y los usos de los bienes a los precios de equilibrio. [Inventario, fechas y fuentes](outputs/coffee_original_2026t4/inversion_residual/apertura_2027t1.json) · [Cuentas fiscales de T1](outputs/coffee_original_2026t4/inversion_residual/conciliacion_t1.json)

La corrida anterior con regla vinculante y rebajas de IVA se reproduce con `python scripts/resolver_equilibrio_largo_plazo.py --rebaja-iva-historica`. [Resultados de esa política](outputs/coffee_original_2026t4/meta_exacta/trayectoria.csv)

La corrida anterior con el salario por hora y un techo al déficit se reproduce con `python scripts/refinar_equilibrio_salario.py --techo-historico`. [Resultados históricos](outputs/coffee_original_2026t4/salario_por_hora/trayectoria.csv)

La [corrida con la medición salarial anterior](outputs/coffee_original_2026t4/README.md#regla-fiscal-base) se reproduce con `python scripts/resolver_equilibrio_largo_plazo.py --techo-historico`. En los dos equilibrios documentados con esa medición, la mejora mínima exigida en 2027-T1 es 0,90 o 1,36 puntos del PIB trimestral y el déficit primario efectivo es 1,41 % o 1,22 % del PIB. [Series](outputs/coffee_original_2026t4/regla_base/trayectorias.csv) · [Verificación](outputs/coffee_original_2026t4/regla_base/verificacion.json)

La [comparación de los calendarios de ajuste en 2027](outputs/coffee_original_2026t4/README.md#balance-primario-con-ajuste-gradual) reproduce el equilibrio con cinco puntos desde T1 y encuentra dos equilibrios locales cuando la meta sube en pasos de 1,25 puntos. En ambos el GNC pasa de déficit en 2027-T1 a superávit en T2. [Balance por trimestre](outputs/coffee_original_2026t4/ajuste_gradual/comparacion.csv) · [Gráfica](outputs/coffee_original_2026t4/ajuste_gradual/balance_primario.png)

El [escenario de cinco puntos desde 2027-T1](outputs/coffee_original_2026t4/README.md#equilibrio-de-largo-plazo) se reproduce con `python scripts/resolver_equilibrio_largo_plazo.py --ajuste-inmediato`. La corrida conserva los 28 estados iniciales, resuelve las 41 condiciones trimestrales y verifica el enlace con un punto fijo de deuda bruta de 50,58 % de cuatro veces el PIB trimestral. [Series trimestrales](outputs/coffee_original_2026t4/trayectoria_equilibrio_2027.csv) · [Verificación numérica](outputs/coffee_original_2026t4/equilibrio_largo_plazo_2027.json)

Para el ejercicio desde 2026-T4, el [registro de decisiones e insumos](outputs/coffee_original_2026t4/registro_decisiones.md) reúne los 16 asuntos, las decisiones sobre crecimiento y tasas, los datos públicos incorporados y lo pendiente. La [aplicación colombiana de COFFEE](outputs/coffee_original_2026t4/README.md) documenta el cierre reconstruido y la meta de balance primario de la ecuación 48. Primero se recorta la inversión pública bruta programada hasta un piso de cero. Desde 2027-T1, si todavía falta ajuste, la tarifa efectiva del IVA sube sin tope y el recaudo entra en ese mismo trimestre. Las gráficas del ejercicio con balance total constante se conservan como antecedente. El [algoritmo de balance primario y sus pruebas de recaudo](outputs/coffee_original_2026t4/README.md#solución-y-verificación-del-recaudo) resuelve el IVA y la inversión junto con el consumo y los precios.

Estado al 28 de noviembre de 2026: [entrega vigente](ENTREGA.md), [comparación de las dos historias](outputs/news2027/history_comparison.png) y [diagnóstico de historia común y noticia de 2027](review/news2027/quantitative-model-diagnostics-REPORT.md). Se corrigió la inversión y se verificaron dos historias estilizadas, sus continuaciones sin default y un juego de default para B. No se eligió una historia. La reconstrucción con déficits observados y la comparación completa de default no están logradas. Los [scripts, logs y códigos de salida](outputs/news2027/run_receipt.json) documentan también las fallas.

## Criterio de salida de esta corrida

1. Fuente preservada y verificable.
2. Inventario de ecuaciones con definiciones, páginas y problemas de implementación.
3. Parámetros separados entre publicados, derivados, inferidos, supuestos y faltantes.
4. Comparación numérica con Figura 5, con unidades, horizonte, tolerancia y discrepancias. Una celda no calculada debe decir por qué falta. Digitalizar la figura no es reproducirla.
5. Documentación de scripts, resultados y pruebas ejecutadas.

## Extensión autorizada

Distinguir crédito más caro con acceso, cierre de refinanciación sin impago y default con quita o exclusión. Comparar primero manteniendo la misma regla monetaria. Dominancia fiscal es un experimento independiente. No enviar mensajes a autores sin instrucción explícita.

## Convenciones

Conservar source/banrep_original.pdf sin modificaciones. Identificar páginas impresas y páginas PDF, que difieren en una unidad a partir de la portada. No reemplazar silenciosamente ecuaciones ambiguas ni atribuir supuestos propios a los autores. Los porcentajes de recaudo sobre PIB no son tasas tributarias legales ni efectivas sin identificar su base.

## Estado

El módulo de [default endógeno](notes/default_endogeno.md) está implementado pero la comparación completa sigue pendiente. La [auditoría de candidatas](outputs/endogenous_default/candidate_audit.json) rechaza la raíz postergada de una revisión como óptimo privado de inversión, aunque sus ecuaciones tengan residuos pequeños. El 99,8% se conserva como resultado candidato de supuestos explícitos, sin interpretarlo como probabilidad estimada para Colombia. Estado, inventario, sensibilidad y comprobaciones en outputs/endogenous_default/; [revisión cuantitativa](review/endogenous_default/quantitative-model-diagnostics-REPORT.md). Esta revisión prevalece sobre validaciones históricas de las FOC. Los módulos anteriores no se modifican.

La entrega completa anterior es [deuda larga y ajuste desde 2027](notes/deuda_larga_y_ajuste_2027.md), con precios de bonos y cuatro trayectorias de ajuste gradual/postergación, acceso continuo/techo parcial. Todas parten del mismo estado heredado y déficit primario de 4,5% durante 2027, con Taylor y flotación. La fuente CARF aporta deuda neta proyectada de cierre 2026 y 2027; los activos, vencimientos y capacidad de colocación son supuestos explícitos. Las pruebas, parámetros, fuentes, estados y recibo de ejecución están en outputs/long_debt_2027/. Reproducción completa mediante scripts/run_long_debt_pipeline.py y scripts/verify_delivery.py. No hay default ni cierre completo de refinanciación en ese módulo.

Se conserva el [prototipo de quita exógena](notes/quita_exogena.md), con default externo, doméstico y conjunto. La quita cero recupera la trayectoria sin default. Hay comparaciones a igual quita proporcional y a igual alivio fiscal efectivo, preservando tipo de cambio flexible y Taylor. Ese prototipo de deuda de un trimestre conserva acceso posterior y no incluye decisión endógena de default ni sus costos adicionales.

El estado estacionario actualizado con crecimiento 2,6% y tasa real 3,1% y su dinámica inicial sin default están resueltos bajo supuestos explícitos. En esa referencia previa, la inversión pública cumple una regla de déficit total/PIB constante y QZ verifica estabilidad y unicidad local. Se preservan [el informe de dinámica](notes/dinamica_sin_default.md), [las respuestas al choque transitorio de prima](outputs/dynamics_g26_r31/irf_20_quarters.png) y el [estado estacionario](notes/estado_estacionario_g26_r31.md). Figura 5 autoral sigue sin replicarse.

## Acceso a la entrega

ENTREGA.md reúne los resultados y enlaces. La dinámica propia tiene una solución local verificada y comparación no lineal, pero no reproduce el experimento autoral de Figura5. notes/dinamica_sin_default.md contiene los comandos vigentes. outputs/delivery_check.json y outputs/artifact_manifest.json registran cobertura y procedencia. review/dynamics/quantitative-model-diagnostics-REPORT.md documenta la revisión de esta etapa. La revisión independiente histórica está en review/challenge-REPORT.md.

El objetivo confirmado es incorporar default soberano dentro de COFFEE. notes/coffee_con_default.md contiene la arquitectura inicial y las decisiones contractuales pendientes. NK-Default sirve como referencia para esa extensión.

## Referencia histórica de tasa real 4%, 26 de noviembre de 2026

notes/estado_estacionario_sin_default.md contiene la solución completa sin default, los supuestos y las discrepancias de calibración. Ejecutar scripts/solve_steady_state.py y scripts/check_ss_independent.py. Los61residuos y presupuestos adicionales pasan. La solución es condicional a la calibración completada. La dinámica y Figura5 siguen pendientes.

## Auditoría de tasas y réplica estática con2%

notes/convenciones_y_calibracion_2pct.md reúne la evidencia nueva. Se reconstruyen las tablas principales manteniendo2% y calibrando precios relativos/petróleo, pero sigue pendiente validar el problema intertemporal autoral. Los artefactos se guardan separados de la solución condicional4%, que permanece preservada.
