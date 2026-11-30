# COFFEE desde el cierre estimado de 2026

Corte informativo: 29 de noviembre de 2026. Una trayectoria trimestral de previsión perfecta, sin innovaciones, con las 38 ecuaciones de coffee_dynamics y la calibración steady_state_g26_r31. Ejecutar python scripts/equilibrio_base2026.py desde el repositorio con NumPy y SciPy.

## Condiciones iniciales

* La deuda neta proyectada por el CARF (60,2 % del PIB anual) aproxima el pasivo público agregado de COFFEE. Se distribuye según la composición interna/externa de la deuda bruta de octubre (938,780 y 261,459 billones de pesos). El modelo carece de una cuenta separada de activos del Tesoro. Referencia fiscal: [CARF, pronunciamiento 20](https://www.carf.gov.co/documents/d/guest/pronunciamiento-ley-de-rescate-economico).
* El PIB trimestral real y nominal proviene del cuadro 2 (series ajustadas) de los [anexos de volumen](https://www.dane.gov.co/files/operaciones/PIB/anex-GastoConstantes-IIItrim2026.xlsx) y [precios corrientes](https://www.dane.gov.co/files/operaciones/PIB/anex-GastoCorriente-IIItrim2026.xlsx) del DANE. Para 2026-T4 se cierra la suma real con 2 % de crecimiento anual y se mantiene el deflactor de T3. Se fija la brecha de producto en cero al cierre y se reconstruyen los rezagos reales descontando la tendencia. El consumo nominal privado de enero-septiembre equivale al 73,2 % del PIB con datos originales.
* La tasa nominal anual de política se mantiene en 12,25 % hasta el cierre como supuesto. Fuentes: [minutas de octubre](https://www.banrep.gov.co/es/noticias/junta-directiva/minutas-banrep-octubre-2026) e [informe de política monetaria](https://banrep.gov.co/sites/default/files/publicaciones/archivos/presentacion-informe-politica-monetaria-octubre-2026.pdf).
* Los otros rezagos, incluidos capital público y privado, inversión privada, salarios, precios relativos e inflaciones sectoriales, activos privados externos, costo externo y registros petroleros, toman valores calibrados. El cambio real se inicia en su nivel de largo plazo. inicial.csv permite inspeccionar cada valor. Los flujos fiscales de 2026 son referencias anuales del GNC. El modelo determina los siguientes flujos con su propia cobertura y regla.

## Resultado y prueba de factibilidad

La solución algebraica exige inversión pública bruta de −1,3265 % del PIB en 2027-T1. La regla fija el déficit total en 3,1537 % del PIB, el consumo público real está fijado y el bono doméstico es de un trimestre. En T1 los intereses son 6,6715 % del PIB trimestral y el superávit primario requerido es 3,5178 %. La corrida con inversión estrictamente positiva no convergió. El resultado con signo libre es un diagnóstico de la rama calculada y no demuestra inexistencia de otras soluciones globales.

Las ecuaciones se resolvieron durante 192 trimestres con condición terminal estable local. Residuo escalado máximo 4,42e−14. Las identidades del presupuesto y la balanza de pagos cierran con error inferior a 1e−8. Reducir el horizonte a 96 trimestres cambia las coordenadas de los primeros 40 trimestres como máximo en 1,47e−5.

## Lectura de los archivos

anual.csv cubre 2027–2036. El PIB real usa promedio 2026 = 100. Las participaciones son porcentajes del PIB nominal anual, y la deuda corresponde al saldo al cierre dividido por el PIB del año. Déficit positivo significa faltante. La tasa de política es efectiva anual al cierre. El cambio real usa 2026-T4 = 100, con aumento como depreciación. trimestres.csv usa fracciones para los cocientes de flujos, tasa de política en porcentaje, y saldo de deuda y PIB nominal en unidades de PIB de 2026-T4. COFFEE determina horas trabajadas y carece de una variable de desempleo.
