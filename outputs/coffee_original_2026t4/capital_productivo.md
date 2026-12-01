# Capital privado y público al cierre de 2026-T4

**Colombia. Información al 30 de noviembre de 2026 y decisiones al 1 de diciembre de 2026.** Se reconstruye el capital disponible para la producción de 2027-T1. La referencia acordada aplica las leyes de acumulación de COFFEE a la inversión histórica. La baja extraordinaria por el sismo de agosto se evalúa como sensibilidad.

| Stock al terminar 2026-T4 | Billones de pesos de 2015 | % del PIB real anual de 2026 |
|---|---:|---:|
| Capital privado productivo, ecuación 26 | 2.075,81 | 199,31 |
| Capital público productivo, eficiencia acordada de 50 % sobre el inventario inicial y la inversión posterior | 149,32 | 14,34 |
| Capital público productivo si se reconoce íntegro el inventario inicial | 224,14 | 21,52 |
| Inventario neto privado antes de costos de ajuste, con depreciación de COFFEE | 2.079,68 | 199,68 |
| Inventario neto del gobierno general antes de eficiencia, con depreciación de COFFEE | 298,64 | 28,67 |

El denominador es el PIB real de los **cuatro trimestres de 2026**, estimado en 1.041,49 billones de pesos con la proyección de crecimiento de 2,00 % del cierre. El 1 de diciembre se adoptó la cobertura institucional común del FMI y el DANE. El capital público físico corresponde al gobierno general, incluidos los niveles nacional y territorial. El agregado privado incluye viviendas y sociedades públicas de mercado. El balance fiscal del ejercicio corresponde al GNC. [Cierre y denominador](estado_2026t4.json) · [Cálculo con precisión completa](estimacion_capital.json)

## Stocks de 2019

El FMI sitúa el capital al **comienzo** del período. En 2019 era 176,4441 % del PIB real anual para el privado y 38,1760 % para el gobierno general. Multiplicamos ambas razones por el PIB anual del DANE en volumen de 2019, 881,224 billones de pesos de 2015. Así se obtienen 1.554,87 y 336,42 billones al entrar en 2019-T1. Este empalme conserva la razón stock/producto del FMI y usa la escala de las cuentas nacionales colombianas. [FMI, ICSD](https://data.imf.org/Datasets/ICSD) · [DANE, PIB y formación de capital en volumen](https://www.dane.gov.co/files/operaciones/PIB/anex-GastoConstantes-IIItrim2026.xlsx)

Comprobamos la fecha con stocks y flujos en las mismas unidades PPP del FMI. Su método usa $K_{a+1}=(1-d_a)K_a+(1-d_a/2)I_a$. Para Colombia, los saldos de 2016 y 2017 y la inversión de **2016** reproducen las depreciaciones de la tabla metodológica para economías de ingreso medio, 5,40 % privada y 3,52 % pública. La actualización empieza en 2019-T1 e incluye 32 trimestres de inversión. Se corrigió la fecha de diciembre que figuraba en el inventario de fuentes. [FMI, manual ICSD, pp. 2–4](https://stg-infrastructuregovern.imf.org/content/dam/PIMA/Knowledge-Hub/dataset/InvestmentandCapitalStockDatabaseUserManualandFAQ_May2021.pdf#page=2) · [Método del FMI, anexo I](https://www.elibrary.imf.org/abstract/journals/007/2015/003/article-A001-en.xml) · [Extracto de Colombia 2015–2019](fuentes_20261130/capital_icsd_2015_2019.csv)

## Inversión real

Usamos formación bruta de **capital fijo**. En cada trimestre, la participación del gobierno general en la FBCF nominal de las cuentas institucionales, $s_t=I^{nom}_{S13,t}/I^{nom}_{S1,t}$, distribuye el volumen total del anexo de PIB. El resto corresponde a hogares, sociedades y demás sectores fuera del gobierno general. Esta aproximación usa un deflactor común y conserva el total de inversión real del DANE cuando los anexos difieren por revisiones. Las asociaciones público-privadas ya contabilizadas quedan en su sector institucional. [DANE, P51g por sector](https://www.dane.gov.co/files/operaciones/CNTSI/anex-CNTSI-Serie-IItrim2026.xlsx) · [DANE, FBCF y PIB en volumen](https://www.dane.gov.co/files/operaciones/PIB/anex-GastoConstantes-IIItrim2026.xlsx) · [FMI, cobertura institucional, p. 8](https://stg-infrastructuregovern.imf.org/content/dam/PIMA/Knowledge-Hub/dataset/InvestmentandCapitalStockDatabaseUserManualandFAQ_May2021.pdf#page=8)

La inversión total se observa hasta septiembre, y el reparto institucional hasta junio. Para 2026-T3 y T4 usamos las participaciones medianas de los mismos trimestres de 2022–2025, 15,41 % y 21,03 %. Para T4 mantenemos el nivel desestacionalizado de inversión total de T3 y recuperamos su nivel original con el factor estacional mediano de T4 en 2016–2019 y 2022–2025. Así estimamos una FBCF original en T4 de 48,40 billones. La mitad inicial de 2026 conserva las participaciones publicadas. [Panel de datos y vacíos al corte](fuentes_20261130/inversion_para_capital.csv)

La ejecución pública se concentra en T4. Para obtener flujos compatibles con un modelo sin calendario fiscal estacional, estimamos la participación habitual de cada trimestre en la inversión pública anual en esos ocho años. Dividimos la inversión pública original de cada trimestre por su participación habitual y la reescalamos para conservar el total de cada año. La inversión privada es el resto de la FBCF desestacionalizada del DANE, conciliada con sus totales anuales originales. 2020 y 2021 entran en la acumulación con su inversión efectiva. En 2026-T4 se obtienen **37,66 billones de inversión privada y 6,48 billones de inversión pública**. El segundo importe mide inversión del gobierno general realizada o proyectada en 2026. El programa de inversión fiscal de 2027 requiere una estimación propia. [Serie trimestral de flujos y stocks](capital_trimestral.csv)

## Acumulación y unidades de COFFEE

En volúmenes sin dividir por la tendencia, y con eficiencia tecnológica privada $z^I=1$, las ecuaciones 26 y 38 se escriben como

$$K_t=(1-\delta)K_{t-1}+I_t\left[1-\frac{\zeta_I}{2}\left(\frac{I_t}{G I_{t-1}}-1\right)^2\right],\qquad K^g_t=(1-\delta_g)K^g_{t-1}+\phi I^g_t.$$

Usamos la calibración del artículo, $\delta=0{,}011$, $\delta_g=0{,}025$, $\zeta_I=1{,}05$ y $\phi=0{,}5$. Las depreciaciones equivalen a 4,33 % y 9,63 % anuales. La tendencia acordada, $G=1{,}026^{1/4}$, entra en el costo de cambiar el ritmo de inversión. Se utiliza la inversión privada de 2018-T4 como primer rezago. La depreciación actúa sobre el capital existente y la inversión del trimestre entra al cierre. [COFFEE, ecuación 26](https://repositorio.banrep.gov.co/server/api/core/bitstreams/55a2ff84-61be-4a3e-ad3d-7421b7dff87c/content#page=14) · [Ecuación 38](https://repositorio.banrep.gov.co/server/api/core/bitstreams/55a2ff84-61be-4a3e-ad3d-7421b7dff87c/content#page=17) · [Calibración del repositorio](../steady_state_g26_r31/solution.json)

Para la primera corrida se acordó aplicar el 50 % también al inventario público de 2019. Así, el capital productivo heredado en 2027 es la mitad del inventario público neto. Como sensibilidad, si el stock público inicial ya representaba íntegramente capacidad productiva utilizable y solo los flujos posteriores tenían eficiencia de 50 %, quedan 74,82 billones adicionales de capital público en 2026. Esta diferencia es exactamente el 50 % del inventario inicial que sobrevive los 32 trimestres.

Para el algoritmo se requieren $k=K/A$, $k^g=K^g/A$ e $i=I/A$, con una escala y precios coherentes con el PIB del modelo. El deflactor agregado de la FBCF de T3 es 1,8087. Al mantenerlo en T4 y aplicarlo también a los bienes públicos, las razones de valor de reposición al PIB nominal trimestral original, antes del impuesto selectivo (522,60 billones), son 7,18430 para el capital privado, 0,51679 para el público y 0,13034 para la inversión privada. [DANE, FBCF a precios corrientes](https://www.dane.gov.co/files/operaciones/PIB/anex-GastoCorriente-IIItrim2026.xlsx) · [Cálculo del denominador nominal](estimacion_deuda_gnc.json)

El estado usa el PIB ajustado por estacionalidad, antes del mismo impuesto (505,70 billones). Multiplicamos las tres razones por el cociente entre el PIB original y el ajustado, $f=1{,}03343284$, para recuperar los valores al cierre de 2026-T4.

$$k=7{,}18430\,f\,y/p^I,\qquad k^g=0{,}51679\,f\,y/p^{d,F},\qquad i=0{,}13034\,f\,y/p^I.$$

Aquí $y$ es el PIB trimestral a precios corrientes dividido por el IPC y por la productividad tendencial del trimestre. Los dos precios relativos valoran, respectivamente, la canasta de inversión privada y el bien doméstico final que adquiere el gobierno. La estimación conserva los coeficientes con toda su precisión. [Magnitudes para el algoritmo](estimacion_capital.json)

## Precios y escala del producto

En el cuadro 6 del CARF, el PIB tendencial real anual de 2026 asciende a 1.039,003 billones de pesos de 2015, frente a 1.013,269 en 2025. Distribuimos el total de 2026 entre trimestres con crecimiento geométrico uniforme. Cada trimestre recibe un peso proporcional a $h^{q-1}$, con $h=(1.039.003/1.013.269)^{1/4}$. Este perfil es una hipótesis para fechar el cierre. El crecimiento de largo plazo de la calibración sigue siendo 2,6 % anual. [CARF, escenario central, cuadro 6](https://www.carf.gov.co/documents/d/guest/documento-tecnico-pib-tendencial-2026?download=true#page=35)

| 2026 | PIB real ajustado por estacionalidad | PIB tendencial distribuido | Brecha de volumen |
|---|---:|---:|---:|
| T1 | 258,42 | 257,31 | 0,43 % |
| T2 | 261,59 | 258,93 | 1,03 % |
| T3 | 259,55 | 260,56 | −0,39 % |
| T4 estimado | 261,94 | 262,20 | −0,10 % |
| Año | 1.041,49 | 1.039,00 | 0,24 % |

Los niveles están en billones de pesos de 2015. La comparación de T4 usa el cierre proyectado con crecimiento anual de 2,0 %. La referencia trimestral del CARF es una distribución nuestra de su estimación anual. [PIB trimestral de partida](estado_2026t4.json) · [Cálculo reproducible](estimacion_escala_capital.json)

Medimos cuánto cambia el precio de los bienes de inversión frente a la canasta de los hogares dividiendo el deflactor de la FBCF por el IPC nacional promedio del trimestre. Para T4 mantenemos el deflactor de inversión de T3, 1,8087. Octubre tiene un IPC observado de 161,32 (diciembre de 2018 = 100). La proyección de 7,1 % entre diciembres da 163,08 en diciembre de 2026. Para noviembre distribuimos el crecimiento restante en dos meses a una tasa uniforme. El promedio trimestral resultante es 162,20. [DANE, serie de empalme del IPC](https://www.dane.gov.co/files/operaciones/IPC/oct2026/anex-IPC-Indices-oct2026.xlsx) · [IPC mensual observado](fuentes_20261130/ipc_nacional_mensual.csv)

Tomamos el precio de la inversión en el estacionario guardado, 0,67707 unidades de la canasta de consumo. En cada opción se vincula ese mismo nivel inicial al promedio aritmético de los precios relativos medidos en el período elegido. Se actualiza con la variación hasta el cierre. Las ecuaciones 12 y 31 del artículo determinan entonces los precios doméstico e importado compatibles con el IPC y el precio de la inversión. Usamos las elasticidades publicadas de 1,5, los pesos domésticos de 0,9 para consumo y 0,5 para inversión y el subsidio a la inversión de cero de la calibración. El precio de la inversión agregado es una aproximación al precio de la inversión privada. [COFFEE, ecuación 12](https://repositorio.banrep.gov.co/server/api/core/bitstreams/55a2ff84-61be-4a3e-ad3d-7421b7dff87c/content#page=10) · [Ecuación 31](https://repositorio.banrep.gov.co/server/api/core/bitstreams/55a2ff84-61be-4a3e-ad3d-7421b7dff87c/content#page=15)

| Referencia de precios | Variación inversión/consumo hasta 2026-T4 | Precio de la inversión | Capital privado $k$ | Capital público $k^g$ | Inversión privada $i$ |
|---|---:|---:|---:|---:|---:|
| Promedio 2017–2019 (central) | −1,49 % | 0,66697 | 11,39628 | 0,48712 | 0,20675 |
| Solo 2019 (sensibilidad) | −2,49 % | 0,66019 | 11,51320 | 0,48550 | 0,20887 |

Para aislar la elección de precios, ambas columnas de capital usan la misma unidad de producto. Valoramos el PIB tendencial de T4 en unidades de consumo de 2017–2019. El factor de valoración es la suma del PIB corriente antes del impuesto selectivo, deflactado trimestre a trimestre por el IPC, dividida por la suma del PIB real original de esos años. El factor es 1,16147. Multiplicado por el PIB tendencial de T4 y dividido por el PIB estacionario del modelo (1), da una escala de 304,54 billones en unidades del IPC de referencia. Esta es la unidad de producto utilizada en el estado inicial colombiano.

El numerador de $y$ usa el PIB nominal desestacionalizado de T4 y conserva el porcentaje del impuesto selectivo utilizado en el PIB original. Así se obtiene un PIB de 505,70 billones antes del selectivo. Al deflactarlo por el IPC medio relativo a diciembre de 2018 y dividirlo por la escala anterior se obtiene $y=1,02376$. Este nivel incluye la variación del precio del producto frente al consumo. La comparación de volúmenes en T4 da la brecha de −0,10 % de la primera tabla. Antes de convertir los stocks se cambia el denominador de sus razones de 522,60 a 505,70 billones. La recuperación del mismo valor de los activos bajo ambos denominadores se verifica para cada referencia. Los cocientes fiscales y externos guardados conservan su denominador original como referencia histórica. Al incorporar los bonos al vector del algoritmo se aplicó la misma conversión. [Bonos](estados_heredados.md#cambio-bonos-e-importaciones) [Entradas y precisiones](estimacion_escala_capital.json) · [Cálculo](../../scripts/estimar_escala_capital_2026t4.py)

El promedio de tres años reduce la dependencia de un año particular. Usar solo 2019 eleva el capital privado expresado en unidades de COFFEE en 1,03 % y reduce el público en 0,33 %, manteniendo fijos los stocks estimados en pesos constantes. El estado inicial incorpora los valores de la primera fila junto con el PIB de T4 y los precios antes de IVA de los bienes doméstico (1,06181) e importado (0,41762). La segunda fila documenta la sensibilidad. [Estado inicial parcial](estado_2026t4.json)

## Sensibilidad

| Variante de proyección para los datos que faltan en 2026 | Capital privado productivo | Capital público productivo |
|---|---:|---:|
| Nivel total de T3 y cuotas sectoriales medianas | 2.075,81 | 149,32 |
| T4 total con el mismo crecimiento interanual que enero–septiembre | 2.076,79 | 149,45 |
| Cuotas sectoriales de T3 y T4 de 2025 | 2.075,28 | 149,58 |
| Ambas variaciones | 2.076,26 | 149,71 |

Las cifras están en billones de pesos de 2015. Para comparar la depreciación económica con la de COFFEE calculamos también un inventario a costo real que prolonga las tasas implícitas del FMI de 2018 y reconoce medio trimestre de desgaste en la inversión nueva. Da 1.934,45 billones privados y 437,28 públicos, antes de costos de ajuste y eficiencia. Son una extrapolación de la metodología estadística. Para reproducir las ecuaciones 26 y 38 se mantienen los parámetros publicados por COFFEE. [Resultados del cálculo](estimacion_capital.json)

El sismo del 10 de agosto exige distinguir daños al patrimonio de pérdidas de ingreso y gastos de reconstrucción. El PAE reporta daños por 38,66 billones de pesos corrientes. Una sensibilidad parcial asigna 20,09 billones de daños de vivienda al sector privado, y 11,47 billones de educación, justicia y defensa al gobierno general. Supone que cada peso de daño seleccionado equivale a un peso de baja neta. Quedan sin asignar 7,10 billones de otros daños. La tabla del PAE clasifica por actividad y carece de un saldo de capital neto por propietario. [UNGRD, PAE, tabla 8, pp. 56–57](https://portal.gestiondelriesgo.gov.co/pae/Documents/PAE-SISMO-2026.pdf#page=56) · [Montos transcritos](fuentes_20261130/danos_capital_pae.json)

En la sensibilidad registramos la baja en 2026-T3 al deflactor de la FBCF y depreciamos su efecto un trimestre hasta diciembre. Para el capital público efectivo suponemos que los activos afectados tienen la eficiencia media. Así, los stocks productivos pasarían a **2.064,82 y 146,23 billones**, equivalentes a **198,26 % y 14,04 %** del PIB anual. La reconstrucción registrada como FBCF entra en ambas estimaciones. Las pérdidas de ingreso y los presupuestos de recuperación se excluyen del cálculo. Se acordó revisar la referencia cuando exista una valoración de la pérdida de capital fijo neto por propietario. [Registro de decisiones](registro_decisiones.md#historial-y-uso-de-los-datos)

## Reproducción

Los extractos versionados permiten regenerar los saldos con la biblioteca estándar de Python. Para reconstruir los extractos desde los anexos del DANE y el servicio SDMX del FMI se necesita además `openpyxl`. El catálogo conserva las URL y las huellas de la descarga. Los niveles de FBCF y PIB del panel del DANE están en billones (10¹²) de pesos de su respectiva base, originales cuando la columna no indica ajuste. Las tasas y participaciones del CSV de resultados están expresadas como fracciones. [Catálogo de anexos](fuentes_20261130/catalogo.json) · [Extracción](../../scripts/extraer_capital_2026t4.py) · [Acumulación](../../scripts/estimar_capital_2026t4.py)

```sh
python scripts/estimar_capital_2026t4.py
python scripts/test_capital_2026t4.py
# Opcional, para volver a los originales
python scripts/extraer_capital_2026t4.py ./cache_anexos
python scripts/preparar_cierre_coffee_original.py
```
