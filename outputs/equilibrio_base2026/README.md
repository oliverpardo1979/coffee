# Ejercicio previo con balance total constante desde 2027-T1

Estas gráficas corresponden a la especialización con inversión pública como instrumento y meta de balance fijada en −3,15 % del PIB cada trimestre. El ejercicio con la regla fiscal general publicada se documenta en [COFFEE original desde 2026-T4](../coffee_original_2026t4/README.md).

Corte informativo del 29 de noviembre de 2026. Las gráficas muestran una trayectoria trimestral de previsión perfecta, sin innovaciones, con las 38 ecuaciones de coffee_dynamics y la calibración steady_state_g26_r31. El mismo cierre de 2026 admite al menos dos soluciones de las ecuaciones. Ambas dan inversión pública bruta negativa en el primer trimestre. La [prueba de factibilidad y sensibilidad](#resultado-y-prueba-de-factibilidad) precisa el alcance económico de las gráficas.

## Trayectorias desde el cierre de T4 2026 hasta T4 2036

[Finanzas públicas](fiscal.svg) · [PIB, consumo y cambio real](actividad.svg) · [Datos del cierre y de la trayectoria, con los tres trimestres de historia previa](panel_trimestral.csv) · [Inflación y política monetaria](precios.svg)

Cada gráfica empieza en T4 2026 y une ese punto con el primer trimestre resuelto por COFFEE, T1 2027. Los 40 trimestres simulados se muestran con puntos llenos. Los datos de T1 a T3 de 2026 se conservan en el CSV como historia para construir el cierre, los rezagos y las tasas interanuales.

En T4 2026 los rombos representan estimaciones de cierre o la base del índice cambiario. Hay dos cuadrados que usan referencias de la calibración, debido a que falta una medición comparable del cierre para esos flujos. El consumo privado arranca en 70,25 % del PIB trimestral y la inversión pública en 2,80 %. Ambos valores se calculan con el vector de [inicialización](inicial.csv). Para el consumo se agrega el de los dos tipos de hogares. Para la inversión se valora la cantidad de inversión al precio final doméstico. Estos dos puntos sirven de referencia gráfica. COFFEE determina ambos flujos en T1 2027. En las cuentas fiscales, el primer tramo enlaza la referencia del GNC con el sector público estilizado de COFFEE.

### Cómo se obtiene el gasto primario en 2027

En porcentaje del PIB de cada trimestre, las cuentas del modelo son las siguientes.

| Trimestre | Ingresos | Intereses | Balance total | Gasto primario | Inversión pública | Consumo público |
|---|---:|---:|---:|---:|---:|---:|
| T1 2027 | 17,01 | 6,67 | −3,15 | 13,50 | −1,33 | 14,82 |
| T2 2027 | 17,00 | 5,70 | −3,15 | 14,45 | 0,18 | 14,27 |
| T3 2027 | 17,18 | 4,09 | −3,15 | 16,24 | 1,94 | 14,30 |
| T4 2027 | 17,14 | 3,29 | −3,15 | 17,01 | 2,88 | 14,13 |

La regla fija el balance total, por lo que el gasto primario equivale a los ingresos menos los intereses menos el balance total. De T1 a T4 los intereses caen 3,38 puntos del PIB y los ingresos suben 0,13. El gasto primario aumenta 3,52 puntos. La inversión aporta +4,21 y el consumo público −0,69. Los cambios se calculan antes del redondeo. La cantidad de consumo público por unidad de tendencia es fija, aunque su precio relativo y el PIB del trimestre cambian. Las transferencias son cero en esta calibración. La deuda doméstica de un trimestre transmite la tasa heredada al servicio de la deuda y la inversión pública ajusta para cumplir la regla.

La caída grande del gasto primario se encuentra entre T4 2026 estimado (20,99 % del PIB del trimestre) y T1 2027 (13,50 %). Son dos coberturas y regímenes distintos. En 2026 se muestra el GNC, con estacionalidad y transferencias efectivas. COFFEE resuelve el presupuesto del sector público estilizado desde 2027. La inversión presupuestal observada del GNC hasta septiembre figura en una columna separada del CSV. El valor negativo de la inversión bruta de COFFEE en T1 2027 limita la interpretación económica de toda esta rama.

### Referencias de 2026

* **Cuentas fiscales.** Los flujos observados de T1 a T3 provienen de la hoja «Trimestral ($MM)», en miles de millones de pesos. Se dividen por el PIB nominal original del trimestre. Se suma el préstamo neto al gasto para conciliar el balance publicado. Los flujos de T4 se calculan como el monto anual compatible con los cocientes del CARF menos la suma observada a septiembre. El PIB nominal anual es el del ejercicio. Su suma menos el PIB original observado hasta septiembre da el denominador de T4. La inversión presupuestal incluye pagos y deuda flotante y su cobertura difiere de la formación de capital del modelo. [Balance fiscal del GNC a septiembre de 2026, Ministerio de Hacienda](https://www.minhacienda.gov.co/documents/20119/421881/Balance+Fiscal+GNC+2004-2026+%28mensual+y+trimestral%29+P%C3%A1gina+web+%28sin+links%29+-+Septiembre+2026.xlsx) · [Cierre anual proyectado, CARF](https://www.carf.gov.co/documents/d/guest/pronunciamiento-ley-de-rescate-economico)
* **Deuda.** Los datos de marzo y junio usan la deuda neta del GNC y el PIB acumulado de los últimos cuatro trimestres que reporta Hacienda en el gráfico 2 de cada cierre. En septiembre falta una referencia neta verificada. Diciembre usa el 60,2 % proyectado por el CARF. En COFFEE, el saldo al cierre se divide por la suma móvil del PIB nominal de cuatro trimestres. En T1, T2 y T3 de 2027 ese denominador todavía incluye trimestres de 2026, expresados en las unidades de la corrida. [Cierre fiscal T1](https://www.minhacienda.gov.co/documents/20119/3442874/Cierre%2BFiscal%2BSPNF%2B1T-2026%2B%281%29.pdf/27fd991f-7fe1-65c7-cc0a-426af3c7d69f) · [Cierre fiscal T2](https://www.minhacienda.gov.co/documents/20119/3637274/Cierre%2BFiscal%2BSPNF%2B2T-2026.pdf/c8c3ff82-e0c5-b37a-0d89-b43402cfd87d)
* **Actividad.** El PIB real está ajustado por estacionalidad y calendario. Su promedio estimado de 2026 vale 100. La variación trimestral es frente al trimestre inmediato anterior y la interanual se calcula frente al mismo trimestre del año anterior. El consumo de hogares e ISFLH y su denominador usan precios corrientes y datos originales del DANE. Su última observación es T3 2026. El cambio real utiliza el nivel calibrado de T4 2026 como base. [PIB real](https://www.dane.gov.co/files/operaciones/PIB/anex-GastoConstantes-IIItrim2026.xlsx) · [PIB y consumo nominales](https://www.dane.gov.co/files/operaciones/PIB/anex-GastoCorriente-IIItrim2026.xlsx)
* **Precios y tasas.** Se emplea el IPC de los meses de cierre. Las variaciones acumuladas desde diciembre de 2025 son 3,07 %, 4,77 % y 5,74 % a marzo, junio y septiembre de 2026. La proyección para diciembre es 7,1 %. La inflación interanual de los primeros tres trimestres de 2027 enlaza esas referencias con el índice de precios simulado. La tasa de política observada es la vigente en el último día del trimestre. Para T4 2026 se conserva la tasa de octubre. [IPC de marzo](https://www.dane.gov.co/files/operaciones/IPC/mar2026/graf-IPC-mar2026.html) · [IPC de junio](https://www.dane.gov.co/files/operaciones/IPC/jun2026/bol-IPC-jun2026.pdf) · [IPC de septiembre](https://www.dane.gov.co/files/operaciones/IPC/sep2026/bol-IPC-sep2026.pdf) · [Tasas de política del Banco de la República](https://suameca.banrep.gov.co/descarga-multiple-de-datos/) · [Informe de octubre](https://www.banrep.gov.co/sites/default/files/publicaciones/archivos/presentacion-informe-politica-monetaria-octubre-2026.pdf)

Los insumos trimestrales están en [historia.csv](historia.csv). Para reproducir las figuras, ejecutar los dos scripts desde la raíz una vez instalados NumPy, SciPy y Matplotlib.

```sh
python scripts/equilibrio_base2026.py
python scripts/graficar_equilibrio_base2026.py
```

## Condiciones iniciales

* La deuda neta proyectada por el CARF (60,2 % del PIB anual) aproxima el pasivo público agregado de COFFEE. Se distribuye según la composición interna/externa de la deuda bruta de octubre (938,780 y 261,459 billones de pesos). El modelo carece de una cuenta separada de activos del Tesoro. Referencia fiscal: [CARF, pronunciamiento 20](https://www.carf.gov.co/documents/d/guest/pronunciamiento-ley-de-rescate-economico).
* El PIB trimestral real y nominal proviene del cuadro 2 (series ajustadas) de los [anexos de volumen](https://www.dane.gov.co/files/operaciones/PIB/anex-GastoConstantes-IIItrim2026.xlsx) y [precios corrientes](https://www.dane.gov.co/files/operaciones/PIB/anex-GastoCorriente-IIItrim2026.xlsx) del DANE. Para 2026-T4 se cierra la suma real con 2 % de crecimiento anual y se mantiene el deflactor de T3. Se fija la brecha de producto en cero al cierre y se reconstruyen los rezagos reales descontando la tendencia. El consumo nominal privado de enero-septiembre equivale al 73,2 % del PIB con datos originales.
* La tasa nominal anual de política se mantiene en 12,25 % hasta el cierre como supuesto. Fuentes: [minutas de octubre](https://www.banrep.gov.co/es/noticias/junta-directiva/minutas-banrep-octubre-2026) e [informe de política monetaria](https://banrep.gov.co/sites/default/files/publicaciones/archivos/presentacion-informe-politica-monetaria-octubre-2026.pdf).
* Los otros rezagos, incluidos capital público y privado, inversión privada, salarios, precios relativos e inflaciones sectoriales, activos privados externos, costo externo y registros petroleros, toman valores calibrados. El cambio real se inicia en su nivel de largo plazo. inicial.csv permite inspeccionar cada valor. Los flujos fiscales de 2026 son referencias anuales del GNC. El modelo determina los siguientes flujos con su propia cobertura y regla.

## Resultado y prueba de factibilidad

La regla de esta réplica fija el balance total en −3,1537 % del PIB desde el primer trimestre simulado. El bono doméstico es de un trimestre, de modo que la tasa de política heredada se transmite enseguida al servicio de la deuda interna. En la trayectoria graficada, los intereses alcanzan el 6,67 % del PIB de T1 2027. Cumplir la meta requiere un superávit primario de 3,52 % del PIB de ese trimestre. El consumo público real por unidad de tendencia está fijo y la inversión pública absorbe el ajuste. El artículo de COFFEE utiliza este mecanismo en uno de los experimentos de su figura 5. Su regla general también admite otros instrumentos y un ajuste gradual. [Artículo original, ecuación 48 y figura 5](https://repositorio.banrep.gov.co/server/api/core/bitstreams/55a2ff84-61be-4a3e-ad3d-7421b7dff87c/content)

Con idéntico estado en T4 2026, deuda inicial de 60,2 % del PIB y tasa inicial de 12,25 % efectiva anual, dos puntos de partida del algoritmo conducen a dos soluciones distintas de las mismas ecuaciones.

| Variable | Trayectoria graficada | Segunda solución |
|---|---:|---:|
| PIB real, variación de T4 2026 a T1 2027 | −5,33 % | −6,58 % |
| PIB real, variación de T1 a T2 2027 | +5,32 % | +3,95 % |
| Inflación de T1 2027, trimestral | −1,93 % | −2,61 % |
| Inflación de T2 2027, trimestral | +4,85 % | +0,03 % |
| Inversión pública bruta en T1 2027, % del PIB trimestral | −1,33 % | −1,58 % |

Las dos soluciones satisfacen las ecuaciones con residuo escalado máximo inferior a 5 × 10⁻¹⁴. Las identidades del presupuesto y de la balanza de pagos cierran con error inferior a 10⁻⁸. Al ampliar el horizonte de 192 a 384 trimestres bajo la misma condición terminal, cada resultado de la tabla cambia menos de 0,0001 puntos porcentuales. En la trayectoria graficada, reducir el horizonte de 192 a 96 trimestres cambia las coordenadas de los primeros 40 trimestres como máximo en 1,47 × 10⁻⁵.

Para hallar la segunda solución se usaron trayectorias calculadas con tasas de cierre próximas como aproximaciones numéricas. La última corrida vuelve al vector original completo de T4 2026. En tres intentos con inversión estrictamente positiva el algoritmo terminó sin converger. Sigue abierta la existencia de una trayectoria con inversión bruta no negativa para ese cierre. [Resultados trimestrales](sensibilidad_cierre.csv) · [Intentos con inversión positiva](factibilidad_cierre.csv)

Para aislar el papel de las condiciones iniciales, se cambió una sola a la vez. Al sustituir la tasa de 12,25 % por la de largo plazo calibrada de 6,193 %, manteniendo la deuda, el cálculo da intereses de 3,52 % del PIB e inversión de +2,77 % en T1. Al llevar únicamente la deuda de 60,2 % a 57,5 %, manteniendo su composición y la tasa de 12,25 %, la inversión aún llega a −0,90 % del PIB. Estas comparaciones describen las soluciones encontradas con la misma aproximación inicial. El control que parte de todos los valores de largo plazo reproduce exactamente la senda de crecimiento balanceado.

Las pruebas se pueden reproducir con `python scripts/sensibilidad_cierre2026.py` desde la raíz del repositorio, con NumPy y SciPy. [Código de las pruebas](../../scripts/sensibilidad_cierre2026.py)

## Lectura de los archivos

anual.csv cubre 2027–2036. El PIB real usa promedio 2026 = 100. Las participaciones son porcentajes del PIB nominal anual, y la deuda corresponde al saldo al cierre dividido por el PIB del año. Déficit positivo significa faltante. La tasa de política es efectiva anual al cierre. El cambio real usa 2026-T4 = 100, con aumento como depreciación. trimestres.csv usa fracciones para los cocientes de flujos, tasa de política en porcentaje, y saldo de deuda y PIB nominal en unidades de PIB de 2026-T4. COFFEE determina horas trabajadas y carece de una variable de desempleo.
