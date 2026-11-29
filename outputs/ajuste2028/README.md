# Colombia. Política fiscal desde 2028

![Trayectorias fiscales y macroeconómicas](comparacion.png)

## Experimento

Ambos escenarios parten del mismo estado de 2026-T4 y ejecutan el déficit primario inercial de 4,5 % del PIB en 2027. El cierre estimado por el CARF sitúa la deuda neta en 60,2 % del PIB y los déficits primario y total de 2026 en 3,9 % y 7,8 %. Se mantiene el método del repositorio para aproximar la deuda inicial con PIB trimestral anualizado. Las demás variables iniciales proceden del estado heredado de COFFEE. El cierre fiscal y los saldos primarios inerciales tienen como fuente el [pronunciamiento del CARF de noviembre de 2026](https://www.carf.gov.co/documents/d/guest/pronunciamiento-ley-de-rescate-economico).

* **Ajuste creíble.** A partir de 2028 el Gobierno reduce el déficit primario en 1,9562 puntos del PIB por año durante tres años. Se escoge el tamaño del paso resolviendo el equilibrio y buscando que la deuda neta como proporción del PIB al cierre de 2030 sea igual a la de 2029. Los déficits primarios quedan en 2,54 % en 2028 y 0,59 % en 2029. En 2030 se alcanza un superávit de 1,37 %, que se mantiene en 2031 y 2032. El consumo público es el instrumento de ajuste del modelo.
* **Sin ajuste.** Se mantiene el escenario inercial del CARF con déficits primarios de 4,9 %, 5,2 % y 4,9 % en 2028–2030. Para el ejercicio se prolonga el 4,9 % hasta 2032.

Los agentes conocen desde 2027-T1 la política futura de cada escenario y creen que se ejecutará. Las dos trayectorias son condicionales. Los impuestos y demás parámetros son comunes, mientras que los precios, intereses y PIB pueden diferir en 2027 aun con idéntico objetivo primario. El cálculo usa la especificación existente de COFFEE que transmite el endeudamiento neto al costo del financiamiento externo (GlobalInvestmentModel con separation=0 y Phi=0,01). Se recalcula la solución terminal local por QZ bajo esa especificación. Esta elección permite que varíe el precio del bono externo con el balance de deuda. Las tasas en el CSV son rendimientos implícitos de títulos largos de amortización geométrica en su respectiva moneda. Su nivel depende de la calibración.

## Resultado

En 2030, la deuda neta llega a 73,23 % del PIB con ajuste y 94,17 % sin él. La financiación bruta anual necesaria para pagar íntegramente los contratos es 10,57 % y 19,50 % del PIB, respectivamente. Para 2032 llega a 9,96 % y 20,98 %. Los resultados derivados de COFFEE no son proyecciones del CARF. Los vencimientos se calculan con los contratos del modelo y pueden diferir de los vencimientos de caja publicados por Hacienda.

No se introduce tope de colocación, calendario de impago ni reestructuración. El modelo calcula los fondos que tendrían que aportar los mercados y los rendimientos consistentes con esas trayectorias de pago. La viabilidad real de colocar ese volumen y la probabilidad de cesación no quedan identificadas. Para cerrar el problema de horizonte largo vuelve a operar una regla estabilizadora a partir de 2033 en ambas ramas. Por ello la rama sin ajuste describe seis años de inacción fiscal; no representa un déficit permanente sin respaldo fiscal. El diagnóstico incluye una sensibilidad que desplaza esa regla un año, manteniendo iguales los programas fiscales hasta 2032.

## Reproducción y unidades

Desde la raíz ejecutar `python outputs/ajuste2028/simular.py` y `python outputs/ajuste2028/graficar.py`. Se requieren NumPy, SciPy, Matplotlib y Pillow. La convergencia se compara a 160 y 320 trimestres y se comprueban las ecuaciones, los balances del Gobierno, hogares y sector externo, las metas primarias y los dominios de consumo, inversión y precios de bonos.

En trayectorias.csv el PIB, consumo y tipo de cambio real son promedios anuales en unidades ajustadas por tendencia, expresados como índice con base 100 en 2027 sin ajuste. Un aumento del cambio real indica depreciación. Los déficits e intereses son flujos anuales en proporción del PIB nominal anual. La deuda es neta a valor facial al cierre de diciembre sobre el PIB del año. La financiación bruta es el valor de las colocaciones positivas y los rendimientos efectivos anuales son promedios de las observaciones trimestrales.
