# COFFEE desde el cierre estimado de 2026-T4

El [registro de decisiones e insumos](registro_decisiones.md) conserva el historial de crecimiento y tasas, el estado de los 16 asuntos y sus fuentes. El [corte del 30 de noviembre](fuentes_20261130/observaciones.csv) reúne los datos para medir el cierre. El [panel histórico de balances y PIB](fuentes_20261130/panel_fiscal_pib.csv) cubre 87 trimestres, desde 2005-T1 hasta 2026-T3.

La aplicación usa la ecuación fiscal publicada y añade un orden de instrumentos para Colombia. El archivo de cierre registra las observaciones y estimaciones hasta 2026-T4 y las decisiones para 2027-T1 en adelante. Los insumos disponibles todavía dejan indeterminada la trayectoria de equilibrio. [Datos de partida](estado_2026t4.json)

## Qué se conoce del cierre

| Magnitud | 2026 completo | Solo 2026-T4 | Procedencia |
|---|---:|---:|---|
| Balance primario del GNC | −3,90 % | −8,26 % | Proyección anual del CARF. T4 estimado con la ejecución hasta septiembre |
| Balance total del GNC | −7,80 % | −11,67 % | Misma construcción |
| Intereses del GNC | 3,90 % | 3,41 % | Diferencia entre los dos balances |
| Deuda neta del GNC | 60,20 % del PIB anual al cierre | Mismo saldo de diciembre | Proyección del CARF |
| PIB real | Crecimiento de 2,00 % | Crecimiento trimestral de 0,92 % | DANE hasta T3 y proyección anual del Banco |
| IPC | 7,10 % entre diciembres | 1,29 % entre septiembre y diciembre | IPC del DANE y proyección del Banco |
| Tasa de política | | 12,25 % efectiva anual | Supuesto de mantener la tasa de octubre hasta diciembre |

El cierre central del CARF ya contempla un recorte adicional de gasto antes de terminar 2026. Esto forma parte de la proyección de partida. La política fiscal de 2027 queda por determinar en el modelo. [CARF, primera página](https://www.carf.gov.co/documents/d/guest/pronunciamiento-ley-de-rescate-economico#page=1)

El ejercicio convierte los porcentajes anuales del CARF a pesos con su propia proyección de PIB nominal. Para el PIB de T4 mantiene el deflactor de T3 en la serie ajustada y obtiene el valor de T4 en la serie original restando al PIB anual los tres trimestres publicados por el DANE. [PIB nominal del DANE](https://www.dane.gov.co/files/operaciones/PIB/anex-GastoCorriente-IIItrim2026.xlsx) · [Historia trimestral utilizada](../equilibrio_base2026/historia.csv)

El archivo conserva los niveles del PIB real ajustado desde 2025-T1 para construir las tasas de crecimiento con la tendencia que utilice la versión original. La inflación general sirve de referencia para medir el cierre. La indexación salarial y los precios sectoriales requieren sus propias series o estimaciones. [PIB del DANE](https://www.dane.gov.co/files/operaciones/PIB/anex-GastoConstantes-IIItrim2026.xlsx) · [IPC de septiembre](https://www.dane.gov.co/files/operaciones/IPC/sep2026/bol-IPC-sep2026.pdf) · [Informe de Política Monetaria de octubre](https://www.banrep.gov.co/es/publicaciones-investigaciones/informe-politica-monetaria/octubre-2026) · [Decisión de tasa de octubre](https://www.banrep.gov.co/es/noticias/junta-directiva/minutas-banrep-octubre-2026)

## Cómo se obtiene el balance primario de 2026-T4

El CARF proyecta un balance primario de −3,9 % del PIB para todo 2026. Para aislar octubre a diciembre, se resta del saldo anual proyectado la ejecución acumulada a septiembre. En la tabla los montos están en billones de pesos y los tres porcentajes usan el mismo PIB anual estimado de 1.992,85 billones. [CARF, pronunciamiento 20](https://www.carf.gov.co/documents/d/guest/pronunciamiento-ley-de-rescate-economico) · [Ejecución del GNC, Ministerio de Hacienda](https://www.minhacienda.gov.co/documents/20119/421881/Balance+Fiscal+GNC+2004-2026+%28mensual+y+trimestral%29+P%C3%A1gina+web+%28sin+links%29+-+Septiembre+2026.xlsx)

| Período del balance primario | Billones de COP | % del PIB anual estimado |
|---|---:|---:|
| Enero a diciembre, proyección | −77,72 | −3,90 % |
| Enero a septiembre, ejecución | −34,46 | −1,73 % |
| Octubre a diciembre, saldo implícito | −43,26 | −2,17 % |

El PIB estimado **del cuarto trimestre** es de 523,64 billones de pesos. Al dividir −43,26 por 523,64, el balance primario resulta **−8,26 % del PIB trimestral**. Al expresar ese mismo faltante como déficit, su magnitud es 8,26 %. Para comparar con el mismo trimestre de otros años, los balances primarios de 2023-T4, 2024-T4 y 2025-T4 fueron −7,39 %, −5,36 % y −6,85 % de sus respectivos PIB trimestrales. El saldo estimado de 2026-T4 conserva la estacionalidad de la ejecución. [Cierre reconstruido](estado_2026t4.json) · [Serie trimestral](fuentes_20261130/panel_fiscal_pib.csv)

Como comprobación, el CARF había publicado en septiembre un balance primario anual de **−77,764 billones**. Con ese monto y la misma ejecución, el saldo implícito de T4 es −43,30 billones. Con nuestro PIB trimestral da −8,27 %. Si se toma también el PIB anual de 2.012 billones usado en aquel informe y se le resta el PIB observado hasta septiembre, se obtiene un PIB de T4 de unos 542,79 billones y un balance de alrededor de −8,0 % del PIB trimestral. La diferencia muestra cuánto depende el porcentaje del PIB que se proyecte. Al corte del 30 de noviembre, tanto el saldo de T4 como su PIB seguían siendo estimaciones. [CARF, cuadro 8, montos en pesos](https://www.carf.gov.co/documents/d/guest/informe-al-congreso-2s-2026#page=30) · [CARF, cuadro 4, PIB nominal de referencia](https://www.carf.gov.co/documents/d/guest/informe-al-congreso-2s-2026#page=26)

## Qué se puede aplicar de la ecuación 48

En la aplicación colombiana elegimos el **balance primario del GNC** para la ecuación 48. La regla lo expresa como déficit primario (DP), positivo cuando hay faltante. La meta del trimestre depende del déficit primario de largo plazo y del déficit primario del trimestre anterior. También responde a las brechas del PIB contemporáneo, de la deuda sobre PIB del trimestre previo y del precio del petróleo en pesos de ese mismo trimestre previo. Para 2027-T1 el PIB se determina junto con las demás variables de equilibrio. Los intereses se descuentan del balance primario para obtener el balance total. [Ecuaciones 46–48, página impresa 17](https://repositorio.banrep.gov.co/server/api/core/bitstreams/55a2ff84-61be-4a3e-ad3d-7421b7dff87c/content#page=18) · [Decisión del 30 de noviembre](registro_decisiones.md#historial-y-uso-de-los-datos)

La sección 3 publica un déficit primario estacionario redondeado de 0,7 % del PIB. Si se usa esa referencia y el déficit primario estimado de 2026-T4, de 8,26 % del PIB trimestral sin ajuste estacional, la parte de la regla que depende de la referencia y del rezago para 2027-T1 es `0,7 + 7,56 × ρ_D` puntos del PIB. Para calcular la meta completa hacen falta la persistencia y los términos de las tres brechas. La correspondencia entre el saldo del GNC y el del modelo sigue pendiente. En el cálculo de la deuda de largo plazo, el artículo reporta crecimiento de 3,3 % y tasa real de 2 %. El estacionario de la réplica anterior usa 2,6 % y 3,1 % respectivamente. [Calibración publicada, página impresa 20](https://repositorio.banrep.gov.co/server/api/core/bitstreams/55a2ff84-61be-4a3e-ad3d-7421b7dff87c/content#page=21) · [Configuración de la réplica anterior](../steady_state_g26_r31/solution.json) · [Implementación de la ecuación](../../replication/regla_fiscal_48.py)

## Primero inversión pública y luego IVA

Para la aplicación colombiana se acordó el 30 de noviembre que la ecuación 48 fija la meta de déficit primario. El ajuste sigue un orden. Esta secuencia y la posibilidad de desviarse de la meta cuando los instrumentos están restringidos son una extensión del ejercicio. La figura 5 del artículo usa inversión pública en una variante con meta de déficit total. [Artículo, ecuación 48](https://repositorio.banrep.gov.co/server/api/core/bitstreams/55a2ff84-61be-4a3e-ad3d-7421b7dff87c/content#page=18) · [Figura 5](https://repositorio.banrep.gov.co/server/api/core/bitstreams/55a2ff84-61be-4a3e-ad3d-7421b7dff87c/content#page=24)

1. **Se aplaza inversión hasta un piso de cero.** Con la tarifa de IVA heredada del trimestre anterior se recorta solo la inversión pública bruta necesaria para alcanzar la meta. Si la meta ya se cumple, se ejecuta toda la inversión programada. Si aplazarla permite cumplir la meta, incluso cuando eso deja la inversión en cero, se conserva la tarifa heredada.
2. **Desde 2027-T1, el IVA efectivo puede subir sin tope en el mismo trimestre.** Si después de agotar la inversión queda un faltante y hay base gravable positiva, el aumento de la tarifa es el faltante dividido por la base del IVA. Ambos se miden como fracción del mismo PIB nominal trimestral. La tarifa resultante se aplica a las compras gravadas de ese trimestre.
3. **El recaudo entra al balance del mismo trimestre.** Si la base gravable es cero, se registra el faltante que persiste después del recorte de inversión. La restricción presupuestaria y la regla del trimestre siguiente utilizan el déficit efectivo. Durante el ajuste, cada trimestre hereda la tarifa aplicada en el anterior.

En el artículo, la base del IVA es la suma del valor antes del impuesto de los bienes domésticos y de los importados, según la ecuación 43. El 5,7 % del PIB de la tabla 2 mide el recaudo calibrado. En un equilibrio, precios y cantidades responden a la tarifa. Por eso la tarifa, la base gravable, el PIB y el valor de la inversión deben ser coherentes entre sí. [Ecuación 43](https://repositorio.banrep.gov.co/server/api/core/bitstreams/55a2ff84-61be-4a3e-ad3d-7421b7dff87c/content#page=18) · [Tabla 2](https://repositorio.banrep.gov.co/server/api/core/bitstreams/55a2ff84-61be-4a3e-ad3d-7421b7dff87c/content#page=21)

`PresupuestoPrimarioTrimestral.para_colombia` fija el piso de inversión en cero. `aplicar_ajuste_colombia` recibe el año, el trimestre, la tarifa efectiva heredada y el presupuesto evaluado con los precios y cantidades del equilibrio candidato. Devuelve la inversión ejecutada, la tarifa vigente, el recaudo y el saldo fiscal. La resolución conjunta con los hogares, las empresas y los mercados sigue pendiente. [Implementación](../../replication/regla_fiscal_48.py) · [Pruebas](../../scripts/test_regla_fiscal_48.py)

**Qué falta para calibrar los instrumentos.** Se necesitan la inversión pública que habría estado programada en cada trimestre antes del ajuste y la tarifa efectiva del IVA al cierre de 2026-T4. La primera determina cuánto gasto puede aplazarse. La segunda determina cuánto se recauda antes de cualquier alza. [Configuración y campos pendientes](estado_2026t4.json)

## Parámetros que aporta la regla fiscal colombiana

El artículo 60 de la Ley 2155 de 2021, que modificó el artículo 5 de la Ley 1473 de 2011, fija un **piso anual para el balance primario neto estructural** (BPNE) del GNC. Mide la deuda neta al cierre del año anterior. Cuando la deuda es igual o inferior a 70 % del PIB, el piso es `0,2 + 0,1 × (deuda neta en % del PIB − 55)` puntos del PIB. Por encima de 70 %, el piso es 1,8 % del PIB. El ancla es 55 % y el límite legal de deuda es 71 %. [Ley 1473, artículo 5](https://jurinfo.jep.gov.co/Normograma/Compilacion/docs/ley_1473_2011.htm) · [CARF, fórmula por tramos](https://www.carf.gov.co/documents/d/guest/situacion-finanzas-publicas-en-colombia-un-fce-1?download=true)

| Término de la ecuación 48 | Información que se puede trasladar |
|---|---|
| Deuda, `ρ_B` | Un punto adicional de deuda neta eleva el piso ordinario del BPNE en 0,10 puntos del PIB en el tramo relevante. Al escribir la regla en torno al ancla **legal** de 0,55, `−0,10 × (b − 0,55) = −0,055 × (b/0,55 − 1)`. El artículo normaliza la deuda por su propio estacionario de 0,575. La [calibración del efecto directo](#coeficiente-de-deuda-en-la-ecuación-48) conserva ese estacionario. |
| PIB, `ρ_PIB` | Para 2026 el CARF estima elasticidades del recaudo no petrolero de 1,157 para tributos distintos de cuotas de renta y de 1,031 para cuotas. El primer grupo responde al PIB del año corriente y el segundo al del año anterior. El CARF reporta una elasticidad agregada de 1,140 con ponderaciones históricas. Para usar esta evidencia en el coeficiente trimestral se necesitan las participaciones de esos ingresos en el PIB, sus rezagos y una hipótesis sobre cuánto del cambio en el recaudo se refleja en el déficit objetivo. [CARF, ecuación 1](https://www.carf.gov.co/documents/d/guest/documento-tecnico-elasticidades-2026?download=true) · [CARF, cuadro 13 y nota 16](https://www.carf.gov.co/documents/d/guest/documento-tecnico-elasticidades-2026?download=true#page=16) |
| Petróleo, `ρ_oil` | La regla legal mide el ciclo a partir de los ingresos petroleros del GNC y su referencia histórica. La ecuación 48 responde al precio del crudo en pesos del trimestre anterior. Hacienda estima que un dólar adicional en el precio promedio del Brent en 2026 mejora directamente el balance primario en COP 83 mil millones en 2026 y COP 175 mil millones en 2027. En 2027, COP 613 mil millones de ingresos adicionales cubren también COP 438 mil millones de mayores gastos del Fondo de Estabilización de Precios de los Combustibles. Para identificar `ρ_oil` hay que medir cuánto cambia la meta de déficit ante la variación relativa del precio en pesos. El ingreso petrolero efectivo ya entra con cuatro trimestres de rezago en la ecuación 42. [Ley 1473, artículo 5](https://jurinfo.jep.gov.co/Normograma/Compilacion/docs/ley_1473_2011.htm) · [MFMP 2026, tabla 4.6](https://www.pte.gov.co/documents/d/portal/mfmp-2026?download=true#page=148) · [COFFEE, ecuaciones 42 y 48](https://repositorio.banrep.gov.co/server/api/core/bitstreams/55a2ff84-61be-4a3e-ad3d-7421b7dff87c/content#page=17) |
| Persistencia del déficit, `ρ_D` | La fórmula ordinaria del piso anual usa la deuda heredada. La senda del desvío autorizado permite calcular [ritmos trimestrales condicionales](#velocidad-trimestral-compatible-con-la-senda-anual). La persistencia del déficit efectivo requiere evidencia sobre la ejecución. |

Con la deuda neta de cierre de 2026 proyectada por el CARF (60,2 % del PIB), el piso ordinario calculado para 2027 es **+0,72 % del PIB**. El CONFIS autorizó una desviación de **0,8 puntos** en 2027 bajo la cláusula de escape, con retorno al mecanismo ordinario previsto en 2028. Aplicar esa desviación a nuestra referencia de deuda arroja **−0,08 % del PIB** de BPNE anual. Es un cálculo condicional a esa proyección de deuda. El balance primario observado también incorpora los ciclos económico y petrolero, las transacciones de única vez y los rendimientos financieros. El balance total incluye, además, el gasto en intereses. [Proyección de deuda del CARF](https://www.carf.gov.co/documents/d/guest/pronunciamiento-ley-de-rescate-economico#page=22) · [MFMP 2026, sección 2.2.1.3](https://www.pte.gov.co/documents/d/portal/mfmp-2026?download=true)

Al llevar esta información al modelo, el cumplimiento se evalúa sumando los flujos de los cuatro trimestres, dividiendo por el PIB nominal anual y efectuando los ajustes de la definición legal. El Gobierno puede distribuir el esfuerzo dentro del año. Si se interpreta la pendiente legal como una **respuesta de largo plazo** a una brecha permanente, la respuesta de impacto sería `(1 − ρ_D)` veces la de largo plazo. Esa interpretación añade una hipótesis sobre la dinámica del ajuste. La atribución de valores exactos a la corrida de los autores requiere evidencia de su configuración.

### Coeficiente de deuda en la ecuación 48

El coeficiente mide el efecto de variar la deuda manteniendo fijos los demás términos. Para calcularlo comparamos dos cierres de 2026 con deuda neta de **60,2 % y 61,2 %** del PIB, el mismo margen de escape y los mismos ajustes cíclicos. Si el piso es vinculante, ese punto adicional de deuda eleva el balance estructural exigido en **0,10 puntos del PIB anual**. A cuatro aportes iguales corresponden **0,025 puntos del PIB anual por trimestre**. Si cada trimestre representa el 25 % del PIB nominal anual, el déficit primario objetivo baja **0,10 puntos del PIB de cada trimestre**. Con otros pesos se divide 0,025 por la participación correspondiente. [CARF, fórmula legal](https://www.carf.gov.co/documents/d/guest/situacion-finanzas-publicas-en-colombia-un-fce-1?download=true#page=10) · [Valores de la calibración parcial](calibracion_parcial_regla_48.json)

Con el estacionario de deuda del artículo (57,5 % del PIB anual) y suponiendo que un punto más de deuda neta se traduce en un punto más de deuda total anualizada de COFFEE, la variable de deuda relativa de la ecuación 48 aumenta en `0,01 / 0,575`. Para que el déficit sobre el PIB trimestral varíe en `−0,001`, manteniendo fijo el déficit rezagado, se obtiene **`ρ_B = 0,001 / (0,01 / 0,575) = 0,0575`**. Esta equivalencia calibra el efecto directo de la deuda para Colombia. La ley usa la deuda de diciembre para todo el año y la ecuación 48 actualiza la deuda rezagada cada trimestre. [COFFEE, ecuación 48](https://repositorio.banrep.gov.co/server/api/core/bitstreams/55a2ff84-61be-4a3e-ad3d-7421b7dff87c/content#page=18) · [COFFEE, deuda estacionaria](https://repositorio.banrep.gov.co/server/api/core/bitstreams/55a2ff84-61be-4a3e-ad3d-7421b7dff87c/content#page=21)

El reparto deja abierta la persistencia `ρ_D`. Para comprobarlo en la ecuación, considérese una diferencia de deuda sostenida de un punto, con las demás brechas iguales y con el mismo déficit inicial en ambos casos. La diferencia de déficit sigue `u(t) = ρ_D × u(t−1) − 0,001`. Exigir que `u(t)` sea exactamente `−0,001` durante los cuatro trimestres impone `ρ_D = 0` en ese experimento. La persistencia del déficit efectivo, al igual que las reacciones al PIB y al petróleo, requiere información adicional. El archivo del cierre conserva como pendientes los cuatro coeficientes de la configuración original de los autores.

### Reparto uniforme adoptado para 2027

El margen autorizado se reduce de 2,00 a 0,80 puntos del PIB anual. Para el ejercicio se asigna una cuarta parte de la diferencia a cada trimestre de 2027. Cada trimestre aporta **0,30 puntos del PIB anual** por este concepto. [MFMP 2026, página 46](https://www.pte.gov.co/documents/d/portal/mfmp-2026?download=true#page=46)

El piso también cambia por la deuda heredada. Con deuda neta de 58,6 % del PIB al cierre de 2025, el piso ordinario de 2026 es 0,56 %. Con el 60,2 % proyectado por el CARF para el cierre de 2026, el piso ordinario de 2027 es 0,72 %. Al descontar los respectivos márgenes de escape, el piso del BPNE pasa de **−1,44 %** a **−0,08 %** del PIB. El aumento de **1,36 puntos** se descompone en 1,20 por el menor margen y 0,16 por la deuda. El esfuerzo desde la ejecución depende de dónde termine el BPNE efectivo de 2026 respecto de ese piso. [MFMP 2026, deuda de cierre de 2025](https://www.pte.gov.co/documents/d/portal/mfmp-2026?download=true#page=49) · [CARF, deuda de cierre proyectada para 2026](https://www.carf.gov.co/documents/d/guest/pronunciamiento-ley-de-rescate-economico#page=22) · [CARF, fórmula legal](https://www.carf.gov.co/documents/d/guest/situacion-finanzas-publicas-en-colombia-un-fce-1?download=true#page=10)

| Aporte al cambio de piso, en puntos del PIB anual de 2027 | 2027-T1 | 2027-T2 | 2027-T3 | 2027-T4 | Año |
|---|---:|---:|---:|---:|---:|
| Menor margen de escape | 0,30 | 0,30 | 0,30 | 0,30 | 1,20 |
| Mayor deuda heredada | 0,04 | 0,04 | 0,04 | 0,04 | 0,16 |
| Total | 0,34 | 0,34 | 0,34 | 0,34 | 1,36 |

La referencia para los cuatro aportes es mantener en 2027 el piso de 2026 como porcentaje del PIB. Se usa el PIB nominal anual de 2027 como denominador común. Para expresar un aporte en puntos del PIB de su propio trimestre se divide por la participación de ese trimestre en el PIB nominal anual. El reparto deja libre la estacionalidad del balance efectivo. El coeficiente `ρ_D` mide cuánto del déficit efectivo previo se transmite a la meta del siguiente trimestre una vez consideradas las brechas de PIB, deuda y petróleo. Su estimación requiere datos trimestrales comparables o la calibración de los autores. [Reparto trimestral y acumulado en CSV](ajuste_uniforme_2027.csv) · [Ecuación 48](https://repositorio.banrep.gov.co/server/api/core/bitstreams/55a2ff84-61be-4a3e-ad3d-7421b7dff87c/content#page=18)

### Velocidad trimestral compatible con la senda anual

El CONFIS autorizó un margen de desviación frente al balance primario neto estructural de 2,0 puntos del PIB en 2026 y 0,8 en 2027. Eso implica una reducción de 60 % del margen anual. La pendiente legal de 0,10 mide cuánto aumenta el piso de balance cuando la deuda neta heredada sube un punto del PIB. [Marco Fiscal de Mediano Plazo 2026, página 46](https://www.pte.gov.co/documents/d/portal/mfmp-2026?download=true#page=46)

Sea `g` un desvío positivo frente a la referencia fiscal. Si se elimina la misma fracción de la brecha restante cada trimestre, se cumple `g(t+1) = ρ × g(t)`. Entre dos cierres separados por cuatro trimestres, la persistencia anual de esa brecha es `ρ⁴`. Los márgenes del CONFIS corresponden al conjunto del año. Los siguientes cálculos ilustran esa diferencia de frecuencia con igual ponderación de los cuatro trimestres y sin nuevas perturbaciones.

| Supuesto de distribución | Desvío inferido o supuesto en 2026-T4 | Persistencia trimestral | Fracción que se cierra por trimestre | Desvío ilustrativo en 2027, de T1 a T4 (puntos del PIB trimestral) |
|---|---:|---:|---:|---|
| El ajuste proporcional opera durante 2026 y 2027 | 1,373 | 0,7953 | 20,5 % | 1,092 · 0,868 · 0,691 · 0,549 |
| En los cuatro trimestres de 2026 el margen es 2,0 y el ajuste empieza en 2027-T1 | 2,000 | 0,6656 | 33,4 % | 1,331 · 0,886 · 0,590 · 0,393 |

En la primera fila, cada trimestre de 2027 equivale a `ρ⁴` veces su homólogo de 2026 y esa relación se conserva en los promedios. De ahí que `ρ = (0,8 / 2,0)^(1/4)`. En la segunda, se resuelve `2 × (ρ + ρ² + ρ³ + ρ⁴)/4 = 0,8`. Ambas filas reproducen los dos márgenes anuales antes del redondeo. Para usar los PIB trimestrales efectivos se ponderaría cada desvío por la participación del PIB nominal del trimestre en el PIB anual.

Estas velocidades describen dos maneras de distribuir el margen **autorizado**. Atribuirlas a `ρ_D` en la ecuación 48 requeriría el supuesto adicional de que el déficit efectivo del modelo corrige su brecha a ese ritmo, una vez tenidos en cuenta deuda, PIB y petróleo. El balance primario del GNC estimado para 2026-T4 aún requiere los ajustes correspondientes para medir un desvío de BPNE comparable. El retorno al cumplimiento ordinario previsto para 2028 introduce un cambio de régimen. Prolongar mecánicamente la primera fila dejaría un margen anual de 0,32 puntos en 2028. [CARF, análisis del MFMP 2026, página 10](https://www.carf.gov.co/documents/279032/1189251/Documento%2Bt%C3%A9cnico%2BCARF%2BMFMP%2B2026.pdf/e497a1b3-ed46-6e77-5381-62ad8c1a5c0d?download=true&t=1782477299092&version=2.0#page=10)

### Persistencia del déficit primario trimestral

El 30 de noviembre de 2026 se propuso **`ρ_D = 0,20` por trimestre** para la aplicación colombiana. Con las mismas brechas de PIB, deuda y petróleo, un déficit efectivo superior en un punto del PIB de su trimestre eleva en 0,20 puntos del PIB trimestral la meta de déficit del siguiente. La decisión de adoptar la cifra sigue abierta. [Ecuación 48](https://repositorio.banrep.gov.co/server/api/core/bitstreams/55a2ff84-61be-4a3e-ad3d-7421b7dff87c/content#page=18) · [Registro de decisiones](registro_decisiones.md#historial-y-uso-de-los-datos)

Como referencia empírica se utilizaron los **87 trimestres observados de 2005-T1 a 2026-T3**. El déficit primario del GNC se calcula cambiando el signo del balance primario y dividiendo por el PIB nominal del mismo trimestre. Se estima por mínimos cuadrados su relación con el déficit del trimestre anterior, con un intercepto distinto para T1, T2, T3 y T4. Se incluyen únicamente pares de trimestres consecutivos dentro de cada muestra. Los intervalos del 95 % son aproximados, con errores estándar robustos a heterocedasticidad y autocorrelación hasta cuatro trimestres. [Datos de Hacienda y del DANE](fuentes_20261130/panel_fiscal_pib.csv) · [Cálculo reproducible](../../scripts/estimar_persistencia_primaria.py)

| Muestra de trimestres | Pares consecutivos | Persistencia observada | Intervalo del 95 % |
|---|---:|---:|---:|
| 2005-T1 a 2026-T3 | 86 | 0,15 | −0,03 a 0,33 |
| Desde 2012-T1 | 58 | 0,24 | 0,04 a 0,45 |
| Muestra completa, excluyendo 2020 y 2021 | 77 | 0,08 | −0,11 a 0,27 |
| Muestra completa, con cambios de nivel en 2012-T1, 2020-T1 y 2022-T1 | 86 | −0,02 | −0,17 a 0,12 |
| Desde 2022-T1 | 18 | 0,42 | −0,06 a 0,91 |

La propuesta de 0,20 toma como referencia las estimaciones de la muestra completa y de la que comienza en 2012. Ambas usan el saldo primario efectivamente ejecutado. La ejecución recoge también los movimientos del PIB, la deuda, el petróleo y otras variaciones de ingresos y pagos. Para estimar la reacción propia de la meta de política hace falta aislar esos efectos. La sensibilidad a cambios de nivel justifica probar **0,00** como caso de baja persistencia. Para alta persistencia se propone **0,67**, valor ilustrativo obtenido arriba al suponer que la corrección proporcional del margen de escape empieza en 2027-T1. Los cuatro aportes iguales al cambio del piso anual ya se acordaron por separado. [Reparto de 2027](ajuste_uniforme_2027.csv)

## Qué falta para resolver la trayectoria

- **Configuración fiscal.** La meta usa el balance primario. Se ajustan primero inversión, con piso cero, y luego IVA, sin tope y sin rezago desde 2027-T1. Quedan por determinar la inversión programada, la tarifa efectiva inicial del IVA y la respuesta de la meta. La tabla 3 del artículo omite los valores de `ρ_D`, `ρ_PIB`, `ρ_B` y `ρ_oil`. La meta trimestral fija de −3,15 % utilizada en la réplica previa corresponde al ejercicio archivado. [Tabla 3, página impresa 43](https://repositorio.banrep.gov.co/server/api/core/bitstreams/55a2ff84-61be-4a3e-ad3d-7421b7dff87c/content#page=44) · [Ejercicio previo](../equilibrio_base2026/README.md)
- **Deuda y petróleo.** La ecuación 49 suma pasivos internos y externos valorados en moneda nacional. El CARF proyecta deuda neta del GNC. El perfil de octubre registra deuda bruta interna por 938,780 billones de pesos y externa por 261,459 billones. Para diciembre hay que conciliar los activos financieros, la composición y el denominador del PIB con la medición de COFFEE. Para el petróleo hace falta la medición de su precio trimestral en pesos en relación con la referencia de la misma calibración. [Perfil de octubre, Ministerio de Hacienda](https://www.taxonomiaverde.gov.co/documents/d/guest/perfil-deuda-bruta-gnc-octubre-2026?download=true)
- **Otros estados.** Los capitales privado y público, la posición externa privada, los rezagos de inversión, los salarios, los precios domésticos e importados y los rezagos petroleros requieren medición o estimación en unidades del modelo. El archivo de inicialización de la réplica asignaba valores estacionarios a varios de ellos. La brecha publicada por el Banco en su presentación de octubre se define sobre cuatro trimestres acumulados. Usarla para el término contemporáneo de la ecuación 48 exige una conversión coherente con la tendencia. [Presentación del Banco](https://banrep.gov.co/sites/default/files/publicaciones/archivos/presentacion-informe-politica-monetaria-octubre-2026.pdf)

En el archivo oficial del Borrador 1324 figura el PDF del artículo. Tampoco se localizó el programa de esa versión en la carpeta COFFEE de Drive ni en la búsqueda de repositorios. Un informe de Hacienda menciona una carpeta interna denominada COFFEE-core y documenta una recalibración posterior. Para una réplica de la configuración autoral sigue haciendo falta identificar sus parámetros, instrumento y convenciones de medición. En la aplicación colombiana, el orden de instrumentos quedó acordado y su calibración sigue pendiente. [Registro oficial de archivos](https://repositorio.banrep.gov.co/items/9f2eb6d1-da8d-4bbe-98d7-03a546e7138f/full) · [Informe de Hacienda, página 5](https://www.minhacienda.gov.co/documents/20119/3647973/3.605-2025%2BAGOSTO.pdf/db8a34fe-0016-5bc0-e1bb-37520e4a6b95?download=true&t=1793807391206&version=1.0)

## Reproducción

Estos comandos regeneran el cierre, calculan el reparto uniforme, estiman la persistencia observada y comprueban la ecuación desde la raíz del repositorio con Python 3.10 o posterior y NumPy.

```sh
python scripts/preparar_cierre_coffee_original.py
python scripts/repartir_ajuste_2027.py
python scripts/estimar_persistencia_primaria.py
python scripts/test_regla_fiscal_48.py
```
