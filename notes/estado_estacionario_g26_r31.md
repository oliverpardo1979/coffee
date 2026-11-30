# Estado estacionario actualizado de COFFEE sin default

27 de noviembre de 2026. Escenario solicitado por Oliver: crecimiento real de largo plazo **2,6% anual** y tasa real doméstica **3,1% anual**. **Resuelto y verificado para el cierre explícito de este informe.** No es la calibración autoral ni una réplica de Figura 5.

Confianza High en la satisfacción numérica del sistema y las comprobaciones intertemporales bajo estos supuestos. Confianza Medium como calibración económica para Colombia: los precios relativos, el petróleo, las remesas y varios niveles son una reconstrucción propia. La versión del código de los autores sigue sin recuperarse.

## Resultado principal

Se conservan los34parámetros estructurales de Tabla 3, incluidos los coeficientes de Taylor. El sistema reducido determina consumo, producción doméstica, renta corporativa, IVA, arancel y exportación no petrolera. Impuestos laborales, dividendo y consumo se calibran después sobre sus bases. Productividad y desutilidad laboral ajustan niveles para las horas elegidas. Las grandes participaciones de consumo, inversión y comercio son resultados, no objetivos impuestos.

El consumo privado es 70,2512% del PIB y el gasto en inversión privada 14,5731%. Para conservar deuda 57,5%, consumo/inversión públicos 14%/2,8% y transferencias cero, los otros ingresos de suma fija deben ser 2,8388% del PIB. El superávit primario requerido es 0,2797% del PIB.

## Frecuencia, descuento y criterio intertemporal

Las tasas se interpretan como efectivas anuales y se componen a trimestre:

- G=(1,026)^(1/4)=1.006437569335.
- Rreal=(1,031)^(1/4)=1.007661501511.
- Pi=(1,03)^(1/4)=1.007417071778.
- beta=G^sigma/Rreal=0.999426493615.
- rho=beta·G^(1−sigma)=G/Rreal=0.998785373685<1.
- Intercepto de política nominal anual=(1,031)(1,03)−1=6,1930%.

La inflación doméstica de 3% se toma de la referencia gráfica, no de la inflación observada en 2026. La inflación extranjera se iguala a ella y el tipo de cambio nominal es constante en la senda. No se suma otra prima a la tasa doméstica. La prima externa estacionaria de 1,5% anual se conserva como inferencia y el nivel externo libre de riesgo se deriva para satisfacer UIP y 52.

La utilidad de ambos hogares converge a un valor finito porque rho<1. Las riquezas financieras y el capital positivos crecen con A, de modo que sus valores descontados tienden a cero con ese mismo factor geométrico. Se impone no-Ponzi a las desviaciones admisibles del hogar y valor terminal descontado de capital no negativo. No se fuerza una tenencia final en un horizonte computacional finito para sostener el estado estacionario. El horizonte de400trimestres del certificado de capital sólo verifica una identidad con su término terminal explícito.

El verificador separado comprueba los dominios GHH, concavidad de preferencias, presupuestos de ambos hogares y tres perturbaciones de inversión que conservan la herencia inicial. El dividendo de capital es positivo y satisface Dk=q(Rreal−G)Klag. Estas comprobaciones respaldan el equilibrio condicional bajo la clase admisible documentada. No prueban determinación de transiciones o unicidad global.

## Supuestos retenidos y ajustes de cierre

| Objeto | Decisión | Procedencia |
|---|---|---|
|34 parámetros estructurales|Sin cambios|Tabla 3, p43/PDF44|
|g y r|2,6% y 3,1% anuales|Escenario autorizado, distinto de los valores del paper|
|Consumo/inversión públicos|14% y 2,8% del PIB|Tabla 1, p19/PDF20|
|Deuda|57,5% del PIB anualizado, 70/30 doméstica/externa|p20/PDF21 y phiB publicado|
|Precios finales|pdF=1.117009673, pfF=0.453820610|Niveles propios inferidos en el candidato algebraico anterior 2%, ahora congelados|
|Precio de inversión y q|pI=q=0.677069738|CES y zI=1. No se fuerza pI=1|
|Petróleo|6,1044% del PIB corriente|Nivel propio de aquella reconstrucción, congelado|
|Remesas|3,1914% del PIB|Nivel propio de aquella reconstrucción, congelado|
|Horas agregadas|1/3|Supuesto propio|
|Activos externos privados|Cero|Cierre propio|
|Transferencias a no ricardianos|Cero|Supuesto propio. No es el nivel de 0,3569% del candidato histórico 2%|
|Otros ingresos To|Residual fiscal positivo|Nivel derivado, no se retiene el 2,2% del texto|
|Precio de insumo importado y cambio real|1|Supuestos propios de precios relativos|
|zc,zI,zSW|1|Niveles estacionarios propios|
|Subsidio de inversión|Cero|Supuesto propio|
|Renta laboral no ricardiana|Cero|Nota 11, p20/PDF21|
|Rama de renta laboral ricardiana|Rama de menor tasa|Selección propia. La otra calibración se conserva en independent_check.json|
|PIB|Gasto en bienes con IVA, antes del impuesto separado al consumo|Convención operativa explícita, no ecuación publicada|

Con estos precios, I=0.215237398 es una cantidad física y pI·I=0.145730728 es el gasto comparable con 18,9% del paper. Los 14% y 2,8% públicos también se convierten a cantidades usando pdF. El precio relativo importado/doméstico es 0.406281719, una inferencia de cierre, no una estimación identificada de los autores.

Se ajustan z y zN para PIB normalizado y horas. La demanda extranjera y el nivel externo libre de riesgo se recuperan del cierre. Por eso esta comparación entre estados recalibrados no es un experimento de política manteniendo todos los parámetros no publicados constantes. Tampoco permite interpretar el mayor consumo como una ganancia de bienestar.

## Ajuste fiscal necesario

Con b=Btotal/(PIB trimestral)=4·0,575=2,3 y el tipo de cambio constante, el presupuesto estacionario exige

    DP/PIB = b·(1−Rreal/G) = -0.002797037881.

Por tanto, el déficit primario publicado de 0,7% se transforma en un superávit de 0,2797%. Ese cambio de signo es una consecuencia de este cierre con r>g, no una errata atribuida a los autores. El déficit total compatible con el crecimiento nominal y la deuda anclada es

    DT/PIB = b·(1−1/(Pi·G)) = 0.031537054362.

Para financiar las compras públicas retenidas, con los recaudos calibrados y transferencias cero, To debe subir de 2,2% a 2,8388%, un ajuste de0,6388pp del PIB. Si se insistiera en To 2,2% manteniendo las mismas bases, el presupuesto requeriría transferencias de −0,6388% del PIB. Se registra ese diagnóstico contable y no se lo disfraza como transferencia recibida positiva. Otra política fiscal, por ejemplo menor gasto, exige resolver otro estado estacionario.

Se conserva la forma de Taylor y sus coeficientes. Su intercepto nominal y la referencia de crecimiento cambian con los nuevos valores de equilibrio. Para verificar 48 se usa la especialización de déficit total/PIB constante con objetivo derivado de 3,1537%, no se mantiene simultáneamente el 3,5% del paper. Los coeficientes de reacción fiscal no quedan identificados por un estado estacionario con brechas nulas. No se ha seleccionado ni probado todavía una dinámica de ajuste o respuesta a shocks.

## Comparación con el paper

Los flujos se expresan como porcentaje del PIB del trimestre. La deuda usa PIB trimestral anualizado,4·PIB. Las diferencias son puntos porcentuales. No se cambió de denominador entre escenarios.

| Magnitud | Paper (%) | Actualizado (%) | Diferencia (pp) |
|---|---:|---:|---:|
| Consumo privado | 66,2000 | 70,2512 | 4,0512 |
| Inversión privada, gasto pI·I | 18,9000 | 14,5731 | -4,3269 |
| Consumo público | 14,0000 | 14,0000 | 0,0000 |
| Inversión pública | 2,8000 | 2,8000 | 0,0000 |
| Exportaciones | 18,7000 | 17,4368 | -1,2632 |
| Importaciones | 20,6000 | 19,0610 | -1,5390 |
| Balanza comercial, EXP−IMP | -1,9000 | -1,6243 | 0,2757 |
| Otros ingresos de suma fija | 2,2000 | 2,8388 | 0,6388 |
| Déficit primario (+) / superávit (−) | 0,7000 | -0,2797 | -0,9797 |
| Intereses | 2,7500 | 3,4334 | 0,6834 |
| Déficit total | 3,5000 | 3,1537 | -0,3463 |
| Gasto primario total | 16,0000 | 16,8000 | 0,8000 |
| Deuda / PIB anualizado | 57,5000 | 57,5000 | 0,0000 |

Fuente publicada: Tabla 1p19/PDF20, Tabla 2p20/PDF21 y párrafo fiscalp20/PDF21. El signo de balanza comercial se compara con EXP−IMP=−1,9%, aunque Tabla 1 imprime+1,9%. El gasto primario 16% sigue siendo ambiguo: consumo 14% más inversión 2,8% ya suman 16,8% antes de transferencias. No se corrige esa discrepancia sin evidencia de su alcance.

Los seis recaudos de Tabla 2 se igualan por calibración, con total 12,3% del PIB. No son momentos externos de validación. Sus tasas efectivas cambian al cambiar las bases:

| Tasa efectiva del modelo | Referencia algebraica anterior 2% (%) | Actualizado (%) |
|---|---:|---:|
| IVA | 5,2392 | 5,3144 |
| Renta corporativa | 20,1414 | 18,7082 |
| Renta laboral ricardiana | 5,2327 | 5,2070 |
| Consumo adicional | 0,1511 | 0,1423 |
| Dividendos | 0,1209 | 0,1036 |
| Arancel | 3,8352 | 4,2606 |

Estas tasas son tasas del modelo, no tasas legales. La columna anterior pertenece a nuestra reconstrucción algebraica, no a una tabla de tasas autoral.

## Dependencia de los supuestos y controles

El cierre alternativo reproduce el esquema inicial con precios finales iguales, petróleo 4% del PIB y remesas 2,5%. Con los mismos g/r, los resultados son

| Magnitud | Cierre principal (%) | Cierre de paridad (%) |
|---|---:|---:|
| Consumo privado | 70,2512 | 69,4935 |
| Inversión privada, gasto pI·I | 14,5731 | 15,1507 |
| Exportaciones | 17,4368 | 14,1397 |
| Importaciones | 19,0610 | 15,5838 |
| Otros ingresos de suma fija | 2,8388 | 3,5079 |

Esta diferencia mide dependencia de la calibración completada, no un intervalo estadístico. El cierre principal conserva los precios/petróleo/remesas de la reconstrucción más reciente, para evitar volver por defecto a la igualdad de precios que ya habíamos identificado como restrictiva.

controlled_rate_growth_grid.csv compara cuatro pares r/g bajo el mismo cierre de precios/petróleo/remesas, inflación 3%, transferencias cero y los mismos objetivos tributarios. Las tasas tributarias y niveles calibrados se recuperan en cada punto. Los tres puntos donde rho>=1 están marcados ALGEBRAIC_DIAGNOSTIC_ONLY y no se promueven a equilibrio económico. La fila histórica 2% con inflación 3% y transferencias cero no es idéntica al candidato anterior que ajustaba inflación y transferencias para reproducir los objetivos fiscales.

Se preservaron tres intentos numéricos de imponer también todas las participaciones de gasto y comercio publicadas con el nuevo r/g. No convergieron dentro de la parametrización con petróleo no negativo. Ese resultado no demuestra inexistencia global. La solución principal deja esas participaciones como resultados y conserva sus discrepancias.

## Verificaciones efectivamente ejecutadas

- 61 ecuaciones y13condiciones adicionales en t=0,4,20 de la misma senda nominal. Pasan 222 residuos, tolerancia 1e-10, máximo escalado5.746e-16.
- Verificador separado sin importar solver ni checker nominal: 85 residuos, tolerancia 1e-9, máximo absoluto1.776e-15. Dominios, concavidad GHH, certificados de capital y envolventes de precios pasan.
- 12 inicializaciones convergen al mismo núcleo. Jacobiano reducido de rango 6. No es una prueba Blanchard-Kahn ni de unicidad global.
- Seis perturbaciones deliberadas de cantidades, deuda, bases e ingresos fueron detectadas por el checker.
- 206 comparaciones de variables recuperan la reconstrucción anterior de precios generales y la implementación original del cierre de paridad. Mayor diferencia escalada9.208e-13. Concordancia de implementaciones, no verificación del código autoral.
- Hash del PDF y siete archivos históricos adicionales preservados. Ver preserved_files.json.

## Archivos y reproducción

- replication/coffee_updated_ss.py: solver actualizado con precios CES generales.
- scripts/solve_updated_steady_state.py: resuelve, registra comparaciones, controles, intentos descartados y ejecuta el checker separado.
- scripts/check_updated_ss.py: verificador separado parametrizado por archivo de solución. Incluye q/pI en las cuentas del certificado de capital.
- scripts/write_updated_ss_report.py: genera este informe a partir de resultados guardados.
- outputs/steady_state_g26_r31/solution.json, levels.csv y parameter_provenance.csv: solución, niveles y procedencia completa.
- equilibrium_residuals.csv, equilibrium_check.json e independent_check.json: evidencia de equilibrio condicional.
- intertemporal_check.json y fiscal_closure_adjustment.json: descuento, transversalidad y ajuste fiscal.
- published_targets_comparison.csv: comparación completa, unidades, papel de cada objetivo y fuentes.
- parity_closure/: solución y verificación del cierre alternativo.
- controlled_rate_growth_grid.csv, implementation_regression.csv, multistart.csv, checker_mutation_tests.csv y all_expenditure_target_attempts.json: controles y límites.
- outputs/steady_state_g26_r31_run.log e independent_console.log: logs de las ejecuciones.

Desde la raíz del proyecto, usar el Python del runtime que consta en PROGRESS.md:

    python scripts/solve_updated_steady_state.py
    python scripts/write_updated_ss_report.py
    python scripts/verify_delivery.py

Para comprobar únicamente la solución guardada:

    python scripts/check_updated_ss.py outputs/steady_state_g26_r31/solution.json

Se preservaron el benchmark 4%, la reconstrucción algebraica 2% y el inventario original de108 registros. La procedencia del escenario actualizado se guarda separadamente para no atribuir valores propios al paper.

## Lo que falta antes de default

La Figura 5 sigue sin reproducirse. Los20trimestres de esa figura no se simularon en esta etapa y no hay predicciones nuevas en su archivo de comparación. Evaluar el mismo estado estacionario en t0,t4,t20 sólo comprueba escalas y tendencia, no genera una transición. Falta implementar dinámica, comprobar determinación y definir el experimento de expectativas. Tampoco se ha recuperado el cierre terminal de los autores. No se ha incorporado default ni dominancia fiscal.
