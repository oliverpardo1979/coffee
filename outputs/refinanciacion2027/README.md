# Colombia · refinanciación difícil y default desde 2027

![Trayectorias del modelo](comparacion.png)

En 2027, la media del escenario de estrés queda 2,10 % por debajo del control en PIB y 1,39 % en consumo privado. El tipo de cambio real se deprecia 0,81 % frente al control. El déficit total pasa de 6,36 % a 5,31 % del PIB y la deuda neta de 66,07 % a 66,61 %. Si el default sucede en 2027-T2, la deuda neta cierra 2027 en 59,55 %. Las probabilidades incondicionales del primer default son 9,85 %, 8,90 % y 8,05 % en las tres revisiones. La probabilidad de atravesarlas pagando es 73,20 %.

La simulación arranca desde el mismo estado de 2026-T4 y las mismas metas de déficit primario que el [control de pago íntegro](../financiamiento2027/README.md). Se recalcula el control y se cotejan los niveles de PIB, consumo y deuda anual con los publicados. Los cuatro años 2027–2030 comparten la regla de estabilización posterior a 2030 del control.

## Choque y decisión de pago

Se supone que en 2027 el mercado retira capacidad equivalente al 20 % de los 94,93 billones de vencimientos heredados. La brecha inicial equivale a 18,99 billones o 0,904 % del PIB anual de referencia. En cada trimestre de 2027 el límite de colocación de COFFEE es la financiación bruta del control como fracción del PIB trimestral menos 0,00904, con igual intensidad relativa los cuatro trimestres. La traducción usa la brecha como proporción del PIB porque COFFEE representa la deuda con amortización geométrica. La necesidad bruta en pesos del ejercicio de tesorería es 256,63 billones. El acceso vuelve a su regla habitual desde 2028 salvo en las ramas con acceso restringido después del default.

Si el límite se alcanza mientras el Gobierno paga, el consumo público se ajusta para cerrar el presupuesto. Hay una revisión en el segundo trimestre de cada año entre 2027 y 2029. Se supone una oportunidad de reestructurar con probabilidad 0,10 en cada revisión, condicional a seguir pagando. Si hay oportunidad, el Gobierno elige según el valor de pagar, el valor de reestructurar y un costo de ejecución aleatorio exponencial (escala 0,25 en unidades de utilidad). El modelo pondera esas decisiones al valorar los bonos antes de cada revisión. Las probabilidades dependen de la calibración del juego.

El evento aplica una quita única del 10 % sobre la deuda doméstica y externa. Durante ocho trimestres, la capacidad de colocación queda en el 85 % de la financiación del control en cada fecha, y la productividad tiene una pérdida de 0,005 en logaritmos. Si coincide el choque de 2027, rige el menor de ambos límites. Es una reestructuración con acceso parcial. El modelo permite un solo episodio.

## Lectura de las series

Las tres series reales se presentan en unidades ajustadas por tendencia e indexadas al promedio de 2027 bajo pago íntegro. La subida del tipo de cambio real indica depreciación. Para cada rama se calcula primero la media anual de PIB, consumo y tipo de cambio, el déficit total anual como fracción del PIB nominal anual y la deuda neta a valor facial al cierre respecto del mismo PIB. La quita reduce el saldo de deuda y se registra fuera del déficit. Después se promedian las series de las ramas con sus probabilidades incondicionales. El CSV conserva también las trayectorias de pago bajo estrés y de default tardío. El déficit de equilibrio refleja los intereses y precios del modelo. La proyección fiscal del CARF usada en el módulo de tesorería incorpora su propia senda de intereses.

## Reproducción

Desde la raíz del repositorio, ejecutar `python outputs/refinanciacion2027/simular.py` y `python outputs/refinanciacion2027/graficar.py` con NumPy, SciPy y Matplotlib. El diagnóstico incluye residuos de las ecuaciones, balances privados y públicos, probabilidades, cumplimiento del límite de financiación y sensibilidad al horizonte numérico. El gráfico muestra el pago íntegro, la media de la economía con estrés y la realización en que el default ocurre en 2027-T2.

La variante histórica de quita de 50 % y cierre total de los mercados durante ocho trimestres no convergió desde este cierre fiscal. Las cifras del gráfico corresponden únicamente a la calibración de acceso parcial descrita arriba.
