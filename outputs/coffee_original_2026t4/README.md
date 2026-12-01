# COFFEE desde el cierre estimado de 2026-T4

El [registro de decisiones e insumos](registro_decisiones.md) conserva el historial de crecimiento y tasas, el estado de los 16 asuntos y sus fuentes. El [corte del 30 de noviembre](fuentes_20261130/observaciones.csv) reúne los datos para medir el cierre. El [panel histórico de balances y PIB](fuentes_20261130/panel_fiscal_pib.csv) cubre 87 trimestres, desde 2005-T1 hasta 2026-T3.

La aplicación usa la ecuación fiscal publicada y añade un orden de instrumentos para Colombia. El archivo de cierre registra las observaciones y estimaciones hasta 2026-T4 y las decisiones para 2027-T1 en adelante. El algoritmo parte de los 28 estados heredados y resuelve una trayectoria con continuación estacionaria. [Estado de los 18 valores incorporados](estados_heredados.md) [Datos de partida](estado_2026t4.json)

## Regla fiscal base

Desde la raíz del repositorio, `python scripts/resolver_equilibrio_largo_plazo.py` resuelve la regla base y guarda los resultados en `regla_base/`. El suplemento a la ecuación 48 es cero en todas las fechas. La referencia de balance de 2027 sigue en −2,70 % del PIB. Parte del balance anual de −3,90 % proyectado por el CARF para 2026 y del supuesto de trasladar 1,20 puntos de reducción del margen de escape a la referencia contable. El balance primario del cierre, estimado con ajuste estacional, es −4,6570 % del PIB de 2026-T4.

| Medida | Equilibrio A | Equilibrio B |
|---|---:|---:|
| Balance mínimo de 2027-T1, % del PIB trimestral | −3,75 | −3,30 |
| Mejora mínima frente a 2026-T4, puntos del PIB trimestral | 0,90 | 1,36 |
| Balance realizado en 2027-T1, % del PIB trimestral | −1,41 | −1,22 |
| Mejora realizada frente a 2026-T4, puntos del PIB trimestral | 3,25 | 3,43 |
| Balance realizado en el año 2027, % del PIB anual | −0,75 | −0,67 |

Las dos trayectorias usan los mismos 28 estados iniciales y las mismas reglas de política. En 2027-T1 el Gobierno financia toda la inversión prevista, 2,316 % del PIB trimestral, y reduce el IVA efectivo de 5,71 % a 5,5651 %. Los ingresos y el gasto primario equivalen a 16,45 % y 17,85 % del PIB en A, y a 16,46 % y 17,68 % en B. La diferencia da el balance realizado. El límite a la rebaja del IVA permite un balance superior al mínimo. El saldo inicial es un dato fiscal estimado y en T1 se calculan los flujos a los precios y cantidades de equilibrio.

El algoritmo inicia Newton desde dos aproximaciones numéricas distintas y amplía el horizonte hasta 2.048 trimestres. Las expectativas de cada equilibrio coinciden con la trayectoria que se realiza. El máximo residuo de las ecuaciones trimestrales es inferior a 6 × 10⁻¹⁴ y el del enlace con el punto fijo es inferior a 3 × 10⁻¹³ en ambas ramas. Se comprueban presupuestos, IVA, factibilidad, optimalidad local y transversalidad. En el largo plazo, la deuda bruta se estabiliza en 44,25 % o 42,31 % de cuatro veces el PIB trimestral. Son las dos soluciones verificadas en esta búsqueda.

El [CSV](regla_base/trayectorias.csv) contiene el cierre, los trimestres 2027–2036 y el punto fijo de cada rama. El [archivo de solución](regla_base/soluciones.npz) contiene los 2.048 trimestres de las 41 variables en niveles y su valor estacionario. La [verificación](regla_base/verificacion.json) permite reproducir la descomposición del ajuste inicial, las sumas anuales de los flujos nominales y la comparación de horizontes.

## Balance primario con ajuste gradual

Ambos calendarios parten de los mismos 28 estados de 2026-T4, con pago íntegro, sin choques nuevos y con inversión programada de 2,316 % del PIB trimestral en 2027. El suplemento a la meta es la mejora en el balance que exige la ecuación 48 para un mismo balance heredado y las mismas brechas. Con persistencia de 0,20, para subir la meta en un punto hay que bajar el déficit de referencia en 1/0,80 puntos. En el calendario anterior el suplemento es 5 puntos desde T1. En el gradual es 1,25, 2,50, 3,75 y 5,00 puntos. En los dos calendarios pasa a 3,75, 2,50, 1,25 y cero durante 2028.

| Período | Anterior | Gradual A | Gradual B |
|---|---:|---:|---:|
| 2026-T4 | −4,66 | −4,66 | −4,66 |
| 2027-T1 | +1,12 | −1,48 | −1,17 |
| 2027-T2 | +3,67 | +0,17 | +0,33 |
| 2027-T3 | +4,16 | +1,95 | +2,03 |
| 2027-T4 | +4,19 | +3,96 | +4,09 |
| Año 2027 | +3,33 | +1,21 | +1,35 |

El cuadro presenta el balance realizado como porcentaje del PIB nominal del período. El cociente anual usa los flujos nominales de los cuatro trimestres de cada equilibrio. A y B corresponden al mismo calendario. En T1 los agentes anticipan trayectorias diferentes, compatibles con las asignaciones posteriores. La inflación trimestral es 2,79 % en A y 7,01 % en B. En ambas trayectorias el Gobierno ejecuta todo el programa de inversión en T1 y reduce el IVA al máximo permitido por la regla, de 5,71 % a 5,57 %. Con esos instrumentos el balance supera el mínimo exigido.

Desde la raíz se reproduce la comparación con `python scripts/comparar_balance_gradual.py`. El programa resuelve otra vez la trayectoria anterior y la coteja con sus 41 series publicadas. En el calendario gradual, dos aproximaciones iniciales del algoritmo seleccionan dos soluciones con idénticos parámetros y estados. Ambas pasan de 1.536 a 2.048 trimestres con diferencias inferiores a 2 × 10⁻¹¹ en todo el tramo común. El residuo al enlazar cada una con su propia continuación estacionaria es inferior a 3 × 10⁻¹³. La deuda bruta final es 50,25 % de cuatro veces el PIB trimestral en A y 46,65 % en B.

La prueba de optimalidad local usa los beneficios descontados del productor que cambia la secuencia de sus precios. Si se perturba el logaritmo del precio propio en cada fecha en una cantidad hₜ, la segunda derivada es la suma ponderada de bₜ hₜ² − cₜ (hₜ − hₜ₋₁)². Aquí bₜ es la curvatura de las ventas netas del costo marginal y cₜ es la curvatura del costo de ajuste de precios. Los pesos son las ventas del sector multiplicadas por el descuento del hogar. En las dos soluciones graduales, bₜ es positivo en 2027-T4 para los bienes domésticos. El mayor autovalor del bloque de los primeros 20 trimestres es −4,042 en A y −4,035 en B. La cota de curvatura para la cola es inferior a −3,99 en ambos casos, aun omitiendo el costo que enlaza los dos tramos. También se comprueban el presupuesto, la balanza de pagos, el IVA por ventas y usos, las demás condiciones locales de los agentes y la transversalidad. [Problema de la firma doméstica en COFFEE, pp. 12–13](https://repositorio.banrep.gov.co/server/api/core/bitstreams/55a2ff84-61be-4a3e-ad3d-7421b7dff87c/content#page=13)

[Balances realizados y metas del cierre a 2036 y de largo plazo](ajuste_gradual/comparacion.csv) · [Gráfica](ajuste_gradual/balance_primario.png) · [Agregación anual y verificación](ajuste_gradual/verificacion.json) · [41 series completas y puntos fijos de A y B](ajuste_gradual/soluciones.npz)

## Equilibrio de largo plazo

El ejercicio conserva los 28 estados estimados de 2026-T4, el pago íntegro y las sendas externas sin choques nuevos. Durante 2027 la meta de balance primario aumenta en cinco puntos del PIB trimestral dadas las mismas brechas y el mismo déficit rezagado. Ese suplemento se retira en cuatro pasos durante 2028. El programa de inversión pasa de 2,316 % del PIB en 2027 a 2,60 % en 2028-T4. La tarifa heredada es 5,71 % de las ventas gravadas antes del IVA.

El cambio respecto al ejercicio anterior concierne al destino del excedente. Primero se financia toda la inversión programada. Si la deuda bruta heredada del GNC es inferior a su referencia de 57,5 % de cuatro veces el PIB del trimestre, el piso para calcular la rebaja de IVA pasa de 5,1302 % a cero. El Gobierno puede cerrar por trimestre hasta una cuarta parte de la distancia al piso aplicable y la pérdida de recaudo se limita al excedente sobre la meta. Si falta ajuste, se mantiene la secuencia de recorte de inversión hasta cero y aumento contemporáneo del IVA. El recaudo se calcula sobre los precios y las cantidades de equilibrio.

En el largo plazo, la inversión ejecutada equivale a 2,5519 % del PIB, el IVA efectivo se estabiliza en 5,0559 % y la deuda bruta en 50,5836 %. El superávit primario de 0,2461 % del PIB financia exactamente la deuda estacionaria en unidades de tendencia. Los intereses son 3,0204 % del PIB y el balance total es −2,7744 %. La referencia de deuda entra en la ecuación 48 junto con la brecha del PIB nominal. El PIB nominal en el punto fijo es 5,59 % mayor que su referencia. En el modelo el PIB y el IPC crecen en la senda de largo plazo a tasas anuales de 2,6 % y 3,0 %.

El [algoritmo](../../replication/coffee_long_run_equilibrium.py) resuelve simultáneamente las 41 ecuaciones de cada trimestre y amplía el horizonte. Vuelve a ejecutar Newton con una aproximación perturbada cuando se acerca al estacionario. Entre 1.536 y 2.048 trimestres, la mayor diferencia en cualquier variable del tramo común es inferior a 2 × 10⁻¹¹ en las coordenadas escaladas. El sistema estacionario tiene rango numérico 39. Seleccionamos el IVA y el nivel relativo del IPC alcanzados por la trayectoria y resolvemos desde otro punto inicial las 41 ecuaciones estacionarias con esas dos condiciones. El sistema aumentado tiene rango 41. El mayor residuo al enlazar el último trimestre con el punto fijo y repetirlo indefinidamente es inferior a 3 × 10⁻¹³. La deuda resultante se mantiene a menos de un punto del PIB de su límite desde 2052-T2.

Se verifican las restricciones presupuestarias, la balanza de pagos, los instrumentos y el IVA por fuentes y usos. Los compuestos de utilidad del hogar con y sin acceso financiero son positivos. Se comprueba la concavidad local de los beneficios respecto de precios y salarios y de la formación de capital privado, y la convexidad local de los costos de ajuste de trabajo e insumos. En el punto fijo, las posiciones financieras por unidad de tendencia son finitas y el factor trimestral de descuento del patrimonio es 0,998785. Estos resultados caracterizan un equilibrio numérico de previsión perfecta en la rama examinada. La caída de 11,61 % del PIB deflactado por el IPC en 2027-T1 frente a 2026-T4 requiere validación empírica.

Desde la raíz del repositorio, estos comandos regeneran la solución y las gráficas con Python, NumPy, SciPy y Matplotlib.

```sh
python scripts/resolver_equilibrio_largo_plazo.py --ajuste-inmediato
python scripts/graficar_equilibrio_largo_plazo.py
```

La [tabla trimestral](trayectoria_equilibrio_2027.csv) incluye el cierre, 2027–2036 y el largo plazo. Los campos vacíos del cierre corresponden a variables que no se estimaron con esa definición. La [solución completa](solucion_equilibrio_2027.npz) contiene los nombres, los niveles de las 41 variables en unidades del modelo para los 2.048 trimestres y su valor estacionario. Los horizontes largos sirven para comprobar la convergencia. El [informe numérico](equilibrio_largo_plazo_2027.json) registra los parámetros, las tolerancias, los residuos y las huellas SHA-256 de ambos archivos. [Gráficas](equilibrio_2027.png)

## Qué se conoce del cierre

| Magnitud | 2026 completo | Solo 2026-T4 | Procedencia |
|---|---:|---:|---|
| Balance primario del GNC | −3,90 % | −8,26 % | Proyección anual del CARF. T4 estimado con la ejecución hasta septiembre |
| Balance primario del GNC ajustado por estacionalidad | −3,90 % | −4,66 % | Ventana elegida 2017–2025, con exclusión de 2020 y 2021 |
| Tarifa efectiva de IVA | 5,71 % de la base antes de IVA | 5,72 % con el trimestre desestacionalizado | La medición anual agrega los cuatro trimestres de 2026. [Método, datos y alternativas](balance_primario_iva.md) |
| Balance total del GNC | −7,80 % | −11,67 % | Misma construcción |
| Intereses del GNC | 3,90 % | 3,41 % | Diferencia entre los dos balances |
| Deuda neta del GNC | 60,20 % del PIB anual al cierre | Mismo saldo de diciembre | Proyección del CARF |
| Deuda bruta interna y externa | 47,82 % y 14,17 % del PIB anual | 952,91 y 282,38 billones de pesos al cierre | Proyección por moneda de la externa. Interna por diferencia. [Deuda y activos](deuda_y_activos.md) |
| Activos deducibles del GNC | 1,79 % del PIB anual | 35,59 billones al cierre | 27,64 internos y 7,96 externos, a partir del anexo trimestral de Hacienda |
| Posición externa que aproxima el bono privado | −1,52 % del PIB anual | −USD 8.674 millones al cierre | Títulos, préstamos a terceros y depósitos. Se acordó incluir las sociedades públicas en la primera corrida. [Cobertura y fuentes](posicion_externa.md) |
| Costo marginal común en dólares | 6,25 % anual simple estimado | 1,54 % trimestral adoptado para el pago de 2027-T1 | Factor bruto heredado de 1,0154. [Cotizaciones y decisión](posicion_externa.md#costo-del-financiamiento) |
| PIB real | Crecimiento de 2,00 % | Crecimiento trimestral de 0,92 % | DANE hasta T3 y proyección anual del Banco |
| Capital privado productivo | 199,31 % del PIB real anual | 2.075,81 billones de pesos de 2015 | Capital de apertura de 2019 y 32 trimestres de inversión, ecuación 26. [Medición y fuentes](capital_productivo.md) |
| Capital público productivo | 14,34 % del PIB real anual | 149,32 billones de pesos de 2015 | Se acordó aplicar la eficiencia de 50 % también al stock inicial. El reconocimiento inicial íntegro se conserva para sensibilidad. [Supuestos y sensibilidad](capital_productivo.md#sensibilidad) |
| IPC | 7,10 % entre diciembres | 1,29 % entre septiembre y diciembre | IPC del DANE y proyección del Banco |
| Tasa de política | | 12,25 % efectiva anual | Supuesto de mantener la tasa de octubre hasta diciembre |

El cierre central del CARF ya contempla un recorte adicional de gasto antes de terminar 2026. Esto forma parte de la proyección de partida. La política fiscal supuesta para 2027 se documenta en el ejercicio de equilibrio. [CARF, primera página](https://www.carf.gov.co/documents/d/guest/pronunciamiento-ley-de-rescate-economico#page=1)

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

La sección 3 publica un déficit primario estacionario redondeado de 0,7 % del PIB. Con esa referencia, el déficit heredado de 4,657 % del PIB trimestral y la persistencia elegida de 0,20, el componente tendencial y rezagado de 2027-T1 es `0,7 + (4,657 − 0,7) × 0,20 ≈ 1,49` puntos del PIB trimestral. Usar el saldo sin desestacionalizar daba 2,21 puntos. Para obtener la meta completa faltan las brechas de PIB, deuda y petróleo. En el cálculo de la deuda de largo plazo, el artículo reporta crecimiento de 3,3 % y tasa real de 2 %. El estacionario de la réplica anterior usa 2,6 % y 3,1 % respectivamente. [Estimación del rezago](balance_primario_iva.md) · [Calibración publicada, página impresa 20](https://repositorio.banrep.gov.co/server/api/core/bitstreams/55a2ff84-61be-4a3e-ad3d-7421b7dff87c/content#page=21) · [Configuración de la réplica anterior](../steady_state_g26_r31/solution.json) · [Implementación de la ecuación](../../replication/regla_fiscal_48.py)

## Primero inversión pública y luego IVA

Para la aplicación colombiana se acordó el 30 de noviembre que la ecuación 48 fija la meta de déficit primario. El ajuste sigue un orden. Esta secuencia y la posibilidad de desviarse de la meta cuando los instrumentos están restringidos son una extensión del ejercicio. La figura 5 del artículo usa inversión pública en una variante con meta de déficit total. [Artículo, ecuación 48](https://repositorio.banrep.gov.co/server/api/core/bitstreams/55a2ff84-61be-4a3e-ad3d-7421b7dff87c/content#page=18) · [Figura 5](https://repositorio.banrep.gov.co/server/api/core/bitstreams/55a2ff84-61be-4a3e-ad3d-7421b7dff87c/content#page=24)

1. **Se aplaza inversión hasta un piso de cero.** Con la tarifa de IVA heredada del trimestre anterior se recorta solo la inversión pública bruta necesaria para alcanzar la meta. Si la meta ya se cumple, se ejecuta toda la inversión programada. Si aplazarla permite cumplir la meta, incluso cuando eso deja la inversión en cero, se conserva la tarifa heredada.
2. **Desde 2027-T1, el IVA efectivo puede subir sin tope en el mismo trimestre.** Si después de agotar la inversión queda un faltante y hay base gravable positiva, el aumento de la tarifa es el faltante dividido por la base del IVA. Ambos se miden como fracción del mismo PIB nominal trimestral. La tarifa resultante se aplica a las compras gravadas de ese trimestre.
3. **El recaudo entra al balance del mismo trimestre.** Si la base gravable es cero, se registra el faltante que persiste después del recorte de inversión. La restricción presupuestaria y la regla del trimestre siguiente utilizan el déficit efectivo. Durante el ajuste, cada trimestre hereda la tarifa aplicada en el anterior.
4. **Con la inversión programada cubierta, puede bajar el IVA.** Si el balance con la tarifa heredada supera la meta, la reducción cierra hasta el 25 % de la distancia al piso de rebaja aplicable. La calibración anterior tenía una referencia fija de 5,3144 %. La corrida convergente usa 5,1302 % cuando la deuda heredada iguala o supera su referencia, y cero cuando es inferior. La pérdida de recaudo sobre las ventas del trimestre se limita al excedente disponible.

En el artículo, la base del IVA es la suma del valor antes del impuesto de los bienes domésticos y de los importados, según la ecuación 43. El 5,7 % del PIB de la tabla 2 mide el recaudo calibrado. En un equilibrio, precios y cantidades responden a la tarifa. Por eso la tarifa, la base gravable, el PIB y el valor de la inversión deben ser coherentes entre sí. [Ecuación 43](https://repositorio.banrep.gov.co/server/api/core/bitstreams/55a2ff84-61be-4a3e-ad3d-7421b7dff87c/content#page=18) · [Tabla 2](https://repositorio.banrep.gov.co/server/api/core/bitstreams/55a2ff84-61be-4a3e-ad3d-7421b7dff87c/content#page=21)

El algoritmo resuelve de forma simultánea el IVA, la inversión pública, los precios y el consumo de ambos hogares. A cada iteración recalcula la base del IVA y el valor de la inversión al precio de comprador del trimestre. En el trimestre siguiente entran la tarifa y el déficit primario efectivamente realizados, incluso si el balance superó la meta. La rutina fiscal de un trimestre sirve como control independiente de la asignación de instrumentos. [Sistema dinámico](../../replication/coffee_primary_balance.py) · [Regla de un trimestre](../../replication/regla_fiscal_48.py)

La inversión programada en cada trimestre de 2027 es 2,3160 % del PIB trimestral. La tarifa efectiva de IVA heredada es 5,71 % sobre las ventas antes de IVA del modelo, estimada con cuatro trimestres. El último trimestre desestacionalizado arroja 5,72 %. [Estimación y supuestos](balance_primario_iva.md) · [Programa fiscal](programa_fiscal_2027.md)

## Solución y verificación del recaudo

El sistema de previsión perfecta mantiene la regla monetaria y la prima de la ecuación 53 con deuda pública interna. La respuesta fiscal tiene 41 ecuaciones por trimestre. La tarifa efectiva entra en ambos precios de comprador antes de determinar las demandas. El gasto de consumo lleva el IVA implícito en su índice de precios y el impuesto selectivo se trata por separado. La ecuación 43 grava el valor antes de IVA de la producción doméstica y los bienes importados. El programa contrasta esa base con la suma de los usos de los bienes y reconcilia el recaudo con los ingresos contabilizados por el Gobierno. Comprueba por separado la parte del IVA pagada sobre el consumo de los dos hogares. [Artículo, páginas impresas 16–19](https://repositorio.banrep.gov.co/server/api/core/bitstreams/55a2ff84-61be-4a3e-ad3d-7421b7dff87c/content#page=17)

La tabla muestra las pruebas históricas de integración con velocidad de retorno del IVA igual a cero. Las tres parten de la calibración estacionaria guardada, con un IVA efectivo de 5,3144 %. En el primer trimestre se varían la inversión programada o la referencia de déficit primario. Desde el segundo se usa el mismo programa de prueba. La respuesta al petróleo de 0,02 es un insumo de ensayo. El déficit de referencia de estas pruebas se toma del estacionario utilizado. [Entradas, saldos y controles reproducibles](verificacion_balance_primario.json)

| Prueba, primer trimestre | Inversión programada, % del PIB | Inversión ejecutada, % del PIB | IVA efectivo, % | Recaudo de IVA, % del PIB | Balance primario, % del PIB | Meta primaria, % del PIB |
|---|---:|---:|---:|---:|---:|---:|
| Programa completo | 2,30 | 2,30 | 5,3144 | 5,6998 | 0,6574 | 0,1014 |
| Recorte parcial | 4,60 | 1,9288 | 5,3144 | 5,7022 | 0,9434 | 0,9434 |
| Inversión en cero e IVA | 4,60 | 0,00 | 5,5954 | 6,0118 | 2,7296 | 2,7296 |

En la última prueba, el consumo privado real cae 2,9014 % frente a la referencia estacionaria. Las compras gravadas de los hogares aportan IVA por 3,7688 % del PIB. Al incluir los demás usos, el recaudo llega a 6,0118 % del PIB. Aplicar la tarifa nueva a la base/PIB del estacionario daría 6,0014 %. El mayor residuo escalado de las 41 ecuaciones es inferior a 6 × 10⁻¹⁴ en las tres soluciones de 512 trimestres.

La condición terminal prolonga un trimestre los últimos valores en unidades estacionarias. Esto permite que una subida persistente del IVA conserve su nuevo nivel. Se comprueban 256 y 512 trimestres con los mismos insumos en el tramo común. En los primeros 12, la diferencia máxima entre las coordenadas escaladas es inferior a 0,000006. La verificación alcanza las condiciones de primer orden, los dominios de utilidad, la rama local cóncava de formación de capital, las identidades fiscales y externas y la factibilidad de los instrumentos. En una prueba adicional a 32 trimestres con la referencia de déficit reducida en 5,5 puntos del PIB en el primer trimestre, Newton y la continuación desde el estacionario quedaron sin converger. La existencia de una solución para esa prueba permanece abierta.

Para reproducir las tres pruebas desde la raíz del repositorio se usa `python scripts/verificar_balance_primario.py`. Para una transición con datos completos se usa `python scripts/resolver_balance_primario.py insumos.json --salida trayectoria.json`. Se requieren NumPy y SciPy. El archivo de entrada contiene `estado_inicial` con los estados heredados enumerados en `PrimaryBalanceModel.estados_heredados`, `coeficientes` con `rho_PIB`, `rho_B` y `rho_oil`, `programa`, `horizonte_corto`, `trimestres_a_informar` y `tolerancia_horizonte`. El horizonte largo es el doble del corto. Cada serie del programa admite un valor constante o un vector que cubra el horizonte largo. La prueba reproducible construye un archivo de datos equivalente en memoria y usa la misma entrada de cálculo. [Entrada del algoritmo](../../scripts/resolver_balance_primario.py) · [Verificación reproducible](../../scripts/verificar_balance_primario.py)

Para la aplicación colombiana, `--cierre outputs/coffee_original_2026t4/estado_2026t4.json` incorpora el vector completo de `estado_inicial`. En `insumos.json` se suministran `estado_inicial: {}`, los coeficientes, el programa fiscal y las opciones de horizonte. El algoritmo verifica que todos los estados heredados tengan valor y rechaza valores que contradigan el cierre.

| Campo del programa | Unidad y fecha |
|---|---|
| `inversion_programada`, `deficit_tendencial` | Fracciones del PIB nominal del trimestre. El déficit es positivo cuando hay faltante. |
| `pib_referencia` | PIB nominal de referencia dividido por el IPC de referencia y la productividad tendencial del trimestre. El numerador de la brecha incorpora el nivel de precios resuelto por el modelo. |
| `deuda_pib_referencia_previa` | Razón de referencia de deuda pública bruta a PIB nominal **trimestral** en el período anterior. |
| `factor_petroleo_previo` | Precio externo del petróleo dividido por el índice de precios externo, relativo al precio de referencia del crudo en pesos dividido por el IPC colombiano de referencia. El modelo multiplica este factor, fechado en el trimestre previo, por el cambio real y por el cociente entre IPC efectivo e IPC de referencia de ese trimestre. |
| `inflacion_referencia_bruta` | IPC de referencia del trimestre dividido por el del trimestre anterior. |

El núcleo mantiene la dotación petrolera externa de la calibración base. El precio que entra en la regla y las cantidades que determinan las exportaciones y las rentas petroleras deben conciliarse al medir el cierre de diciembre. Los capitales y flujos reales se expresan por unidad de productividad tendencial. Los precios se expresan respecto al IPC y las tasas heredadas `R` y `Rf` son factores brutos trimestrales. Los tres estados adicionales son la tarifa efectiva heredada, el déficit primario sobre el PIB del trimestre y el cociente entre IPC efectivo e IPC de referencia. [Estados y datos pendientes](registro_decisiones.md#condiciones-iniciales)

## Parámetros que aporta la regla fiscal colombiana

El artículo 60 de la Ley 2155 de 2021, que modificó el artículo 5 de la Ley 1473 de 2011, fija un **piso anual para el balance primario neto estructural** (BPNE) del GNC. Mide la deuda neta al cierre del año anterior. Cuando la deuda es igual o inferior a 70 % del PIB, el piso es `0,2 + 0,1 × (deuda neta en % del PIB − 55)` puntos del PIB. Por encima de 70 %, el piso es 1,8 % del PIB. El ancla es 55 % y el límite legal de deuda es 71 %. [Ley 1473, artículo 5](https://jurinfo.jep.gov.co/Normograma/Compilacion/docs/ley_1473_2011.htm) · [CARF, fórmula por tramos](https://www.carf.gov.co/documents/d/guest/situacion-finanzas-publicas-en-colombia-un-fce-1?download=true)

| Término de la ecuación 48 | Información que se puede trasladar |
|---|---|
| Deuda, `ρ_B` | Un punto adicional de deuda neta eleva el piso ordinario del BPNE en 0,10 puntos del PIB en el tramo relevante. Al escribir la regla en torno al ancla **legal** de 0,55, `−0,10 × (b − 0,55) = −0,055 × (b/0,55 − 1)`. El artículo normaliza la deuda por su propio estacionario de 0,575. La [calibración del efecto directo](#coeficiente-de-deuda-en-la-ecuación-48) conserva ese estacionario. |
| PIB, `ρ_PIB` | Se adoptaron una elasticidad del recaudo tributario no petrolero de **1** y un traslado de **un peso a la meta de balance primario por cada peso de recaudo cíclico**. Con las ponderaciones anuales disponibles para Colombia, la referencia calculada con el déficit estacionario publicado es **0,1288**. Para el estacionario colombiano se obtiene y se aplica **0,1190**. [Cálculo y unidades](#elasticidad-del-recaudo-no-petrolero-al-pib) |
| Petróleo, `ρ_oil` | La regla legal mide el ciclo a partir de los ingresos petroleros del GNC y su referencia histórica. La ecuación 48 responde al precio del crudo en pesos del trimestre anterior. Hacienda estima que un dólar adicional en el precio promedio del Brent en 2026 mejora directamente el balance primario en COP 83 mil millones en 2026 y COP 175 mil millones en 2027. En 2027, COP 613 mil millones de ingresos adicionales cubren también COP 438 mil millones de mayores gastos del Fondo de Estabilización de Precios de los Combustibles. Para identificar `ρ_oil` hay que medir cuánto cambia la meta de déficit ante la variación relativa del precio en pesos. El ingreso petrolero efectivo ya entra con cuatro trimestres de rezago en la ecuación 42. [Ley 1473, artículo 5](https://jurinfo.jep.gov.co/Normograma/Compilacion/docs/ley_1473_2011.htm) · [MFMP 2026, tabla 4.6](https://www.pte.gov.co/documents/d/portal/mfmp-2026?download=true#page=148) · [COFFEE, ecuaciones 42 y 48](https://repositorio.banrep.gov.co/server/api/core/bitstreams/55a2ff84-61be-4a3e-ad3d-7421b7dff87c/content#page=17)  La primera corrida colombiana fija la reacción adicional de la meta al precio en **cero**. [Programa](programa_fiscal_2027.md) |
| Persistencia del déficit, `ρ_D` | La fórmula ordinaria del piso anual usa la deuda heredada. La senda del desvío autorizado permite calcular ritmos trimestrales condicionales. Para Colombia se adoptó **0,20 por trimestre** con base en la ejecución fiscal. [Cálculo a partir del margen anual](#velocidad-trimestral-compatible-con-la-senda-anual) · [Evidencia trimestral](#persistencia-del-déficit-primario-trimestral) |

Con la deuda neta de cierre de 2026 proyectada por el CARF (60,2 % del PIB), el piso ordinario calculado para 2027 es **+0,72 % del PIB**. El CONFIS autorizó una desviación de **0,8 puntos** en 2027 bajo la cláusula de escape, con retorno al mecanismo ordinario previsto en 2028. Aplicar esa desviación a nuestra referencia de deuda arroja **−0,08 % del PIB** de BPNE anual. Es un cálculo condicional a esa proyección de deuda. El balance primario observado también incorpora los ciclos económico y petrolero, las transacciones de única vez y los rendimientos financieros. El balance total incluye, además, el gasto en intereses. [Proyección de deuda del CARF](https://www.carf.gov.co/documents/d/guest/pronunciamiento-ley-de-rescate-economico#page=22) · [MFMP 2026, sección 2.2.1.3](https://www.pte.gov.co/documents/d/portal/mfmp-2026?download=true)

Al llevar esta información al modelo, el cumplimiento se evalúa sumando los flujos de los cuatro trimestres, dividiendo por el PIB nominal anual y efectuando los ajustes de la definición legal. El Gobierno puede distribuir el esfuerzo dentro del año. Si se interpreta la pendiente legal como una **respuesta de largo plazo** a una brecha permanente, la respuesta de impacto sería `(1 − ρ_D)` veces la de largo plazo. Esa interpretación añade una hipótesis sobre la dinámica del ajuste. La atribución de valores exactos a la corrida de los autores requiere evidencia de su configuración.

### Elasticidad del recaudo no petrolero al PIB

El 30 de noviembre de 2026 se adoptó una elasticidad unitaria para la calibración colombiana. Con precios y tarifas constantes, si el PIB que sirve de base a un tributo aumenta 1 %, su recaudo aumenta 1 %. El CARF asocia las cuotas de renta con la actividad del año anterior y los demás tributos con la del año corriente. La función `recaudo_no_petrolero_con_brecha` aplica el supuesto al PIB de referencia de cada bloque. El presupuesto del modelo calcula los ingresos efectivos sobre sus respectivas bases tributarias. [CARF, ecuaciones 1 y 2](https://www.carf.gov.co/documents/d/guest/documento-tecnico-elasticidades-2026?download=true#page=6) · [Implementación](../../replication/regla_fiscal_48.py)

También se acordó que cada peso de recaudo adicional atribuible al ciclo mejora en un peso la **meta de balance primario**. Una caída del recaudo reduce la meta en la misma cuantía. La comparación mantiene fijos los precios, las tarifas tributarias y los demás flujos en pesos. Una variación discrecional de la tarifa del IVA se contabiliza en el presupuesto. [Registro del punto 4](registro_decisiones.md#los-16-asuntos)

En junio de 2026, el CARF proyectó para 2027 recaudo DIAN no petrolero por **14,0 % del PIB anual**. Entre 1986 y 2025 los tributos distintos de cuotas de renta representaron en promedio el **87 %** del recaudo no petrolero. Usar esa composición para un trimestre representativo da **12,18 % del PIB** ligado a actividad corriente y **1,82 %** ligado a la del año anterior. Esta es una aproximación anual. La composición de 2027-T1 depende del calendario de pagos. [CARF, proyección de junio, cuadro 5](https://www.carf.gov.co/documents/279032/1189251/Documento%2Bt%C3%A9cnico%2BCARF%2BMFMP%2B2026.pdf/e497a1b3-ed46-6e77-5381-62ad8c1a5c0d?download=true&t=1782477299092&version=2.0#page=19) · [CARF, cuadro 13 y nota 16](https://www.carf.gov.co/documents/d/guest/documento-tecnico-elasticidades-2026?download=true#page=16)

**Ejemplo en pesos y en puntos del PIB.** Con PIB de referencia de 100 pesos y déficit primario de referencia de 0,70 pesos, un PIB de 101 genera 0,1218 pesos de recaudo adicional. La meta de balance pasa de −0,70 a −0,5782 pesos, equivalentes a −0,5725 % del nuevo PIB. Mejora **0,1275 puntos del PIB**. El déficit de referencia de 0,7 % proviene del estado estacionario de COFFEE. [COFFEE, sección 3](https://repositorio.banrep.gov.co/server/api/core/bitstreams/55a2ff84-61be-4a3e-ad3d-7421b7dff87c/content#page=21)

En la ecuación 48, la brecha del PIB es `x = PIB / PIB tendencial − 1`. Si `d₀` es el déficit primario de referencia y `s` el recaudo sensible a la actividad corriente, ambos como fracción del PIB de referencia, la regla en pesos da un déficit sobre el PIB corriente de `(d₀ − s × x) / (1 + x)`. Alrededor de una brecha cero, el coeficiente que multiplica la brecha con signo negativo en la ecuación 48 es **`ρ_PIB = s + d₀ = 0,1218 + 0,007 = 0,1288`**. El segundo término surge al dividir el déficit por el PIB corriente. El programa incorpora el efecto una sola vez, mediante el término de PIB de la ecuación. [Ecuación 48](https://repositorio.banrep.gov.co/server/api/core/bitstreams/55a2ff84-61be-4a3e-ad3d-7421b7dff87c/content#page=18) · [Calibración reproducible](calibracion_parcial_regla_48.json)

#### Cómo afecta el SGP al balance primario del GNC

COFFEE incluye en el gasto primario consumo público, inversión pública y transferencias a hogares sin acceso al mercado financiero (ecuación 39). La ecuación 46 define el déficit primario efectivo. La ecuación 48 fija la meta en función del déficit anterior y de las brechas de PIB, deuda y precio del petróleo. El artículo carece de una ecuación para los giros del Sistema General de Participaciones (SGP) a los territorios. Trasladar cada peso de recaudo cíclico a la meta fue una elección de la aplicación colombiana. [COFFEE, ecuación 39](https://repositorio.banrep.gov.co/server/api/core/bitstreams/55a2ff84-61be-4a3e-ad3d-7421b7dff87c/content#page=17) · [COFFEE, ecuaciones 46 y 48](https://repositorio.banrep.gov.co/server/api/core/bitstreams/55a2ff84-61be-4a3e-ad3d-7421b7dff87c/content#page=18)

Para el GNC, con el resto del gasto fijo, 100 pesos adicionales de recaudo mejoran el balance efectivo en 100 pesos si el giro del trimestre ya está fijado. Si el mismo recaudo genera 25 pesos más de transferencias en ese trimestre, la mejora es de 75 pesos. El 25 % es ilustrativo. En Colombia, el DNP documentó que el recaudo de 2024, menor de lo presupuestado, redujo la última doceava del SGP distribuida en 2025. [DNP, liquidación del SGP](https://www.dnp.gov.co/Prensa_/Noticias/Paginas/Crecen-los-recursos-para-el-desarrollo-territorial.aspx)

Hasta el año en que se expida la ley de competencias, el incremento anual del SGP se calcula con el promedio de las tasas de crecimiento de los ingresos corrientes de la Nación de los cuatro años anteriores, incluido el aforo del presupuesto en ejecución. La reforma prevé alcanzar el 39,5 % de esos ingresos en doce años, a partir del año siguiente a la expedición de la ley y, como pronto, en 2027. En noviembre de 2026 el proyecto continuaba en el Senado. [Acto Legislativo 03 de 2024, artículo 2](https://www.alcaldiabogota.gov.co/sisjur/normas/Norma1.jsp?dt=S&i=173260) · [Proyecto 119/26 Senado](https://leyes.senado.gov.co/api/get_detalle_pdly.php?id=10042)

La referencia de 0,13 puntos del PIB por una brecha positiva de 1 % supone fijo el giro del trimestre y mide el efecto inmediato alrededor del estacionario. Para cuantificar el efecto posterior en el GNC habría que incorporar el monto adicional del SGP como gasto en el período que corresponda. Si se conserva la meta fiscal previamente elegida, inversión e IVA tendrían que absorber el faltante que deje ese gasto, según el orden acordado.

### Coeficiente de deuda en la ecuación 48

El coeficiente mide el efecto de variar la deuda manteniendo fijos los demás términos. Para calcularlo comparamos dos cierres de 2026 con deuda neta de **60,2 % y 61,2 %** del PIB, el mismo margen de escape y los mismos ajustes cíclicos. Si el piso es vinculante, ese punto adicional de deuda eleva el balance estructural exigido en **0,10 puntos del PIB anual**. A cuatro aportes iguales corresponden **0,025 puntos del PIB anual por trimestre**. Si cada trimestre representa el 25 % del PIB nominal anual, el déficit primario objetivo baja **0,10 puntos del PIB de cada trimestre**. Con otros pesos se divide 0,025 por la participación correspondiente. [CARF, fórmula legal](https://www.carf.gov.co/documents/d/guest/situacion-finanzas-publicas-en-colombia-un-fce-1?download=true#page=10) · [Valores de la calibración parcial](calibracion_parcial_regla_48.json)

Con el estacionario de deuda del artículo (57,5 % del PIB anual) y suponiendo que un punto más de deuda neta se traduce en un punto más de deuda total anualizada de COFFEE, la variable de deuda relativa de la ecuación 48 aumenta en `0,01 / 0,575`. Para que el déficit sobre el PIB trimestral varíe en `−0,001`, manteniendo fijo el déficit rezagado, se obtiene **`ρ_B = 0,001 / (0,01 / 0,575) = 0,0575`**. Esta equivalencia calibra el efecto directo de la deuda para Colombia. La ley usa la deuda de diciembre para todo el año y la ecuación 48 actualiza la deuda rezagada cada trimestre. [COFFEE, ecuación 48](https://repositorio.banrep.gov.co/server/api/core/bitstreams/55a2ff84-61be-4a3e-ad3d-7421b7dff87c/content#page=18) · [COFFEE, deuda estacionaria](https://repositorio.banrep.gov.co/server/api/core/bitstreams/55a2ff84-61be-4a3e-ad3d-7421b7dff87c/content#page=21)

La calibración de la deuda mide el efecto directo. Con una diferencia de deuda sostenida de un punto, las demás brechas iguales y el mismo déficit inicial en ambos casos, la diferencia de déficit sigue `u(t) = ρ_D × u(t−1) − 0,001`. Exigir que `u(t)` sea exactamente `−0,001` durante los cuatro trimestres impone `ρ_D = 0` en ese experimento. Con la persistencia colombiana de 0,20, el primer efecto se transmite parcialmente al segundo trimestre. El archivo del cierre identifica por separado los coeficientes adoptados para Colombia y los cuatro valores pendientes de la configuración original de los autores.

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

El 30 de noviembre de 2026 se adoptó **`ρ_D = 0,20` por trimestre** como valor central de la aplicación colombiana. Con las mismas brechas de PIB, deuda y petróleo, un déficit efectivo superior en un punto del PIB de su trimestre eleva en 0,20 puntos del PIB trimestral la meta de déficit del siguiente. La función `deficit_objetivo_colombia` aplica este valor a la ecuación 48. [Ecuación 48](https://repositorio.banrep.gov.co/server/api/core/bitstreams/55a2ff84-61be-4a3e-ad3d-7421b7dff87c/content#page=18) · [Registro de decisiones](registro_decisiones.md#historial-y-uso-de-los-datos)

Como referencia empírica se utilizaron los **87 trimestres observados de 2005-T1 a 2026-T3**. El déficit primario del GNC se calcula cambiando el signo del balance primario y dividiendo por el PIB nominal del mismo trimestre. Se estima por mínimos cuadrados su relación con el déficit del trimestre anterior, con un intercepto distinto para T1, T2, T3 y T4. Se incluyen únicamente pares de trimestres consecutivos dentro de cada muestra. Los intervalos del 95 % son aproximados, con errores estándar robustos a heterocedasticidad y autocorrelación hasta cuatro trimestres. [Datos de Hacienda y del DANE](fuentes_20261130/panel_fiscal_pib.csv) · [Cálculo reproducible](../../scripts/estimar_persistencia_primaria.py)

| Muestra de trimestres | Pares consecutivos | Persistencia observada | Intervalo del 95 % |
|---|---:|---:|---:|
| 2005-T1 a 2026-T3 | 86 | 0,15 | −0,03 a 0,33 |
| Desde 2012-T1 | 58 | 0,24 | 0,04 a 0,45 |
| Muestra completa, excluyendo 2020 y 2021 | 77 | 0,08 | −0,11 a 0,27 |
| Muestra completa, con cambios de nivel en 2012-T1, 2020-T1 y 2022-T1 | 86 | −0,02 | −0,17 a 0,12 |
| Desde 2022-T1 | 18 | 0,42 | −0,06 a 0,91 |

La elección de 0,20 toma como referencia las estimaciones de la muestra completa y de la que comienza en 2012. Ambas usan el saldo primario efectivamente ejecutado. La ejecución recoge también los movimientos del PIB, la deuda, el petróleo y otras variaciones de ingresos y pagos. Para estimar la reacción propia de la meta de política hace falta aislar esos efectos. Como pruebas de sensibilidad se propusieron **0,00** y **0,67**. Este último valor proviene del caso ilustrativo en que la corrección proporcional del margen de escape empieza en 2027-T1. Los cuatro aportes iguales al cambio del piso anual ya se acordaron por separado. [Reparto de 2027](ajuste_uniforme_2027.csv)

<a id="qué-falta-para-resolver-la-trayectoria"></a>

## Condiciones iniciales

El algoritmo recibe 28 valores heredados. Los 28 tienen valor en `estado_inicial`. El campo `estado_inicial_parcial` conserva las diez entradas de la revisión anterior. La medición de las 18 incorporadas incluye datos observados, proyecciones y precios implícitos del modelo. [Valores, supuestos y sensibilidades](estados_heredados.md) El consumo y la inversión efectiva de 2027-T1 se determinan en el equilibrio junto con el PIB, los precios y las demás variables del trimestre. [Estado al 30 de noviembre](estado_2026t4.json) · [Entrada del modelo](../../replication/coffee_primary_balance.py)

| Asunto del registro | Campos del algoritmo | Situación al cierre de 2026-T4 |
|---|---|---|
| 2, 9, 13 y tasa de política | `tau_vat`, `deficit_primario`, `Rf`, `R` | Listos. IVA 0,0571, déficit primario desestacionalizado 0,04657032, factor externo 1,0154 y factor doméstico 1,02931094 (12,25 % efectivo anual). |
| 11 y 12. Capital | `k`, `kg` | Listos. La referencia de precios 2017–2019 da 11,39628 y 0,48712. La sensibilidad con 2019 da 11,51320 y 0,48550. [Estimaciones en unidades de COFFEE](capital_productivo.md#precios-y-escala-del-producto) |
| 14. Inversión, insumos y trabajo | `I`, `md`, `v` | Inversión privada de T4 incorporada (37,66 billones de pesos de 2015, equivalentes a 0,20675 en el modelo). Las materias primas (0,07716) se proyectan con el volumen de T3. El salario de los hogares (1,13349) se obtiene de la oferta de trabajo dada la ocupación y las horas por persona. [Inversión trimestral](capital_trimestral.csv) |
| 15. Salarios y precios | `w`, `pd`, `pf`, `piw`, `pid`, `pif` | Los precios doméstico e importado de T4, antes de IVA y relativos al IPC, son 1,06181 y 0,41762. El salario real de las firmas es 1,69705. Se estiman variaciones trimestrales de −0,93 % para importados, +1,48 % para domésticos y +0,96 % para salarios. |
| Escala del PIB y del IPC | `y`, `y1`, `y2`, `y3`, `ipc_relativo` | El PIB de T4 ya está en el estado (1,02376). Los PIB rezagados de T3, T2 y T1 son 1,03058, 1,04556 y 1,03766. El IPC de T4 equivale a 1,03625 veces la referencia que crece al 3 % desde 2025-T4. |
| 8, 10 y 13. Cambio, bonos y riesgo | `Z`, `b`, `bgf`, `bf`, `u` | El cambio bilateral con Estados Unidos vale 0,94115. Los bonos son 1,92913, 0,60742 y −0,06528, respectivamente. La ecuación 53 da un componente heredado de riesgo de −0,0010385. |
| 16. Petróleo | `oil1`, `oil2`, `oil3` | Los valores brutos de la producción a precios de crudo de Ecopetrol son 0,03569, 0,04331 y 0,03406 en unidades de T4. El valor bruto estimado de T4 es 19,32 billones de pesos y se incorpora con el programa de 2027. La ecuación 42 paga en cada trimestre de 2027 la renta generada cuatro trimestres antes. La regla fiscal usa el precio en pesos del trimestre previo. |

El cierre aporta tres razones sobre el PIB nominal trimestral **sin ajuste estacional**, antes del impuesto selectivo (522,60 billones). La deuda interna es 1,82339, la deuda externa del GNC es 0,54034 y la posición externa de los sectores acordados es −0,05807. El componente de deuda externa neta conjunta es 0,59841 sobre ese denominador. En el estado se aplicó el factor 1,03343284 para pasar al PIB ajustado de 505,70 billones. La deuda pública bruta sobre este último es 2,44275. La razón de 2,36373 se conserva con su denominador original. Con tasas brutas, la prima de cierre es `Rf/R_estrella − 1`. La ecuación 53 permite recuperar el resto de la prima dada la referencia de largo plazo. Las innovaciones futuras se fijaron en cero. [Deuda pública](deuda_y_activos.md) · [Posición externa](posicion_externa.md) · [Calibración colombiana guardada](../steady_state_g26_r31/solution.json)

El programa fiscal adopta un balance primario de referencia de −2,70 % del PIB en 2027. Los coeficientes de persistencia, PIB, deuda y petróleo son 0,20, 0,1190, 0,0575 y cero. Con la rebaja gradual del IVA, las referencias de deuda, inversión y tributación satisfacen las 41 ecuaciones en el estacionario. Para los 28 estados estimados de 2026-T4 el algoritmo todavía no obtiene una solución conjunta a 64, 128 ni 256 trimestres. Una sensibilidad a la escala del salario de las firmas satisface las condiciones a horizonte finito y reproduce el recaudo del IVA sobre las ventas del modelo. Sigue pendiente la verificación de largo plazo. [Programa fiscal](programa_fiscal_2027.md) · [Pruebas numéricas](diagnostico_retorno_iva_2027.json) · [Registro del proyecto](registro_decisiones.md)

Con los 28 valores centrales, el método que enlaza trimestres resuelve conjuntamente 2027-T1 y T2 bajo una hipótesis explícita sobre T3. El presupuesto del Gobierno, las decisiones privadas y los mercados cuadran en los trimestres resueltos. Al cambiar el supuesto terminal cambia incluso el signo del balance primario de T1. [Auditoría de equilibrio](programa_fiscal_2027.md#auditoría-de-equilibrio) · [Resultados](auditoria_equilibrio_2026t4.json)

En el archivo oficial del Borrador 1324 figura el PDF del artículo. Tampoco se localizó el programa de esa versión en la carpeta COFFEE de Drive ni en la búsqueda de repositorios. Un informe de Hacienda menciona una carpeta interna denominada COFFEE-core y documenta una recalibración posterior. Para una réplica de la configuración autoral sigue haciendo falta identificar sus parámetros, instrumento y convenciones de medición. En la aplicación colombiana están documentados el orden de instrumentos, sus coeficientes y el programa trimestral. [Registro oficial de archivos](https://repositorio.banrep.gov.co/items/9f2eb6d1-da8d-4bbe-98d7-03a546e7138f/full) · [Informe de Hacienda, página 5](https://www.minhacienda.gov.co/documents/20119/3647973/3.605-2025%2BAGOSTO.pdf/db8a34fe-0016-5bc0-e1bb-37520e4a6b95?download=true&t=1793807391206&version=1.0)

## Reproducción

Estos comandos regeneran el cierre, calculan el reparto uniforme, estiman la persistencia observada y comprueban la ecuación desde la raíz del repositorio con Python 3.10 o posterior y NumPy.

```sh
python scripts/preparar_cierre_coffee_original.py
python scripts/repartir_ajuste_2027.py
python scripts/estimar_persistencia_primaria.py
python scripts/test_regla_fiscal_48.py
```
