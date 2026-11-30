# Registro de decisiones e insumos de COFFEE

**Corte del 30 de noviembre de 2026, Colombia.** El ejercicio solicitado parte del cierre estimado de 2026-T4 y busca resolver el COFFEE original desde 2027-T1, con pago íntegro de la deuda. El registro distingue las cifras del artículo, las decisiones de la aplicación colombiana y las observaciones que pueden ayudar a estimar los estados. El resultado de esta revisión es un inventario documentado. La trayectoria de equilibrio sigue pendiente.

[Estado inicial reconstruido](estado_2026t4.json) · [164 observaciones recuperadas](fuentes_20261130/observaciones.csv) · [87 trimestres de balances fiscales y PIB](fuentes_20261130/panel_fiscal_pib.csv) · [Catálogo con fuentes, unidades y método](fuentes_20261130/catalogo.json) · [Calibración fiscal parcial](calibracion_parcial_regla_48.json)

## Crecimiento, inflación y tasas

| Fecha y alcance | Decisión o dato | Fundamento y vigencia |
|---|---|---|
| Artículo de 2025, réplica original | Crecimiento de **3,3 %** y tasa real de **2 %** en el cálculo de deuda estacionaria. | Conservar las cifras publicadas. Falta confirmar la frecuencia y cómo las trasladaron los autores al descuento de los hogares. La regla de política monetaria sí tiene coeficientes publicados para la tasa previa (0,7), la inflación (2,5) y el producto (0,8). [Calibración, sección 3][paper_cal] · [Tabla 3][paper_tabla] |
| 27 nov. 2026, aplicación colombiana anterior | Se adoptó **2,6 % anual** de crecimiento de largo plazo. | El CARF proyectó 2,6 % de crecimiento tendencial promedio en 2028–2037. El Banco había actualizado a 2,65 % el crecimiento de largo plazo de sus modelos de pronóstico. Se conservó el 3,3 % para la comparación con el artículo. [Nota de crecimiento](../../notes/actualizacion_crecimiento_2026.md) · [CARF][tend] · [Banco][g_banco] |
| 27 nov. 2026, misma aplicación | Se adoptó **3,1 % real anual**, con inflación de referencia de **3 %**. | El 3,1 % era el supuesto de tasa real neutral del Banco para 2026. Usarlo como constante de largo plazo fue una decisión del ejercicio. El 4 % había servido de referencia de sensibilidad. Para el par 2,6 % / 3,1 %, la conversión efectiva a trimestre da un factor de descuento de 0,99942649 y la tasa nominal estacionaria anual es 6,193 %. [Nota sobre tasas](../../notes/tasa_real_largo_plazo.md) · [Estado estacionario utilizado](../../notes/estado_estacionario_g26_r31.md) · [Solución guardada](../steady_state_g26_r31/solution.json) · [Banco, diapositiva 14][r_banco] |
| 29–30 nov. 2026, cierre de 2026-T4 | Para reconstruir diciembre se usaron crecimiento del PIB en 2026 de **2,0 %** e inflación entre diciembres de **7,1 %**, ambos pronósticos. La tasa de política **nominal** vigente al corte es **12,25 % efectiva anual**. | Llevar 12,25 % hasta el 31 de diciembre es un supuesto de cierre. El Banco tenía programada una decisión de tasa el 18 de diciembre. Desde 2027-T1 la tasa doméstica es endógena a la regla monetaria. [Informe de octubre][ipom] · [Minutas][tasa] · [Calendario de la Junta][agenda] · [Cierre reconstruido](estado_2026t4.json) |

Las tres notas originales del 27 de noviembre se recuperaron del espacio de trabajo y se conservaron con su redacción y su fecha. La nota de crecimiento y la de tasas documentan la discusión previa. La del estado estacionario registra la combinación que finalmente se ejecutó en aquella aplicación.

## Los 16 asuntos

**Cómo leer el estado.** Una elección de especificación determina qué ecuación se usa. Una estimación necesita evidencia para medir un coeficiente. Una medición parcial aporta datos anteriores al cierre o con otra cobertura. Un número sólo pasa a ser un parámetro o estado de la corrida cuando se documenta esa correspondencia.

### Especificación y parámetros

| N.º | Asunto y estado | Qué pudimos verificar | Qué queda por resolver |
|---:|---|---|---|
| 1 | **Déficit objetivo. Elección** | La ecuación 48 permite usar el déficit primario o el total. El primer ejercicio de la figura 5 usa el total. La ley colombiana trabaja con balance primario neto estructural. [Artículo][paper48] · [Figura 5][fig5] · [Ley 1473, art. 5][ley] | Identificar la configuración autoral de interés o elegir explícitamente el agregado para Colombia. Las dos series se pueden reportar. |
| 2 | **Instrumento fiscal. Elección** | Los autores permiten ajustar consumo público, inversión pública, transferencias o impuestos. En el primer ejercicio de la figura 5 ajustan inversión. La corrida previa del repositorio fijó el déficit total trimestral con inversión pública como instrumento y obtuvo inversión bruta negativa en 2027-T1. [Artículo][paper48] · [Diagnóstico de la corrida anterior](../equilibrio_base2026/README.md#resultado-y-prueba-de-factibilidad) | Precisar qué rubro responde en la aplicación de la regla general. Se retiró la interpretación de esas gráficas como equilibrio de este ejercicio. |
| 3 | **Persistencia del déficit, ρ_D. Por estimar** | El CONFIS permitió desvíos anuales de 2,0 puntos del PIB en 2026 y 0,8 en 2027. Se acordó repartir el cambio anual en cuatro aportes iguales. Se incorporaron los balances primario y total del GNC y el PIB trimestral desde 2005-T1 hasta 2026-T3. [MFMP, p. 46][escape] · [Reparto acordado](ajuste_uniforme_2027.csv) · [Serie histórica](fuentes_20261130/panel_fiscal_pib.csv) | Recuperar el coeficiente de los autores o estimar la reacción al déficit rezagado, tratando la estacionalidad y los cambios de régimen fiscal. Repartir un cambio anual fija un calendario de ajuste y deja abierta esa persistencia. |
| 4 | **Respuesta al PIB, ρ_PIB. Por estimar** | El CARF estimó 1,157 para el recaudo no petrolero distinto de cuotas y 1,031 para cuotas de renta. Las cuotas responden al PIB del año anterior. El promedio con pesos históricos es 1,140. [CARF, cuadro 13][elastic] | Convertir las elasticidades de recaudo a puntos del PIB con el peso de cada tributo y su calendario. Falta establecer cuánto de ese efecto modifica la meta trimestral de déficit. |
| 5 | **Respuesta a deuda, ρ_B. Calibración condicional** | En el tramo relevante, un punto adicional de deuda neta eleva en 0,10 puntos del PIB el piso anual del balance. Con cuatro aportes iguales y el estacionario de deuda de COFFEE (57,5 %), el equivalente directo calculado es **0,0575**. [CARF, fórmula][formula] · [Cálculo y supuestos](calibracion_parcial_regla_48.json) | Su uso en la aplicación requiere un piso vinculante y conciliar la variación de deuda neta anual con la deuda total del modelo. El valor autoral sigue pendiente. |
| 6 | **Respuesta al petróleo, ρ_oil. Por estimar** | Hacienda estima que USD 1 más en el Brent promedio de 2026 mejora directamente el balance primario en COP 83 mil millones en 2026 y COP 175 mil millones en 2027. La ecuación 48 usa el precio en pesos del trimestre anterior. [MFMP, tabla 4.6][oil_mfmp] · [Artículo][paper48] | Estimar la reacción de la meta al precio. El ingreso petrolero efectivo ya entra en el presupuesto por la ecuación 42. |
| 7 | **Resto de la calibración. Antecedente recuperado** | La aplicación previa guardó tasas tributarias efectivas y fijó en cero las transferencias de suma fija. La tabla 2 del artículo reporta recaudos como porcentaje del PIB. El escenario central del CARF estima para 2026 un PIB tendencial de 1.039.003 miles de millones de COP de 2015, con crecimiento de 2,5 %. Es una referencia anual para Colombia. [Calibración anterior](../steady_state_g26_r31/solution.json) · [Artículo][paper_cal] · [CARF, cuadro 6][tend_central] | Confirmar las tasas sobre cada base, las transferencias y las referencias de PIB y petróleo de la versión original. Para usar la estimación anual del CARF en una brecha trimestral hace falta definir el perfil dentro del año y la normalización. |
| 8 | **Deuda en la prima de riesgo. Elección** | La ecuación 53 incorpora deuda pública interna y externa y la posición externa privada. El texto ofrece también una variante que excluye la deuda interna. La reconstrucción dinámica previa incluyó la interna. [Artículo, sección 2.7][prima] | Identificar la variante usada por los autores para la aplicación buscada, o registrar la elección colombiana. El 0,01 publicado es la sensibilidad de la prima a deuda, distinta de ρ_B. |

La ficha oficial del Borrador 1324 ofrece el artículo. En las fuentes públicas consultadas no se localizó un archivo de calibración de esa versión que identifique los cuatro coeficientes fiscales. Un informe de Hacienda menciona trabajo sobre COFFEE-core y una recalibración posterior. Es una pista de procedencia, sin equivalencia establecida con el Borrador. [Archivos del artículo][archivos] · [Hacienda, informe de ejecución][hacienda_coffee]

### Condiciones iniciales

| N.º | Asunto y estado | Dato incorporado y fecha | Qué falta para 2026-T4 |
|---:|---|---|---|
| 9 | **Déficit heredado. Cierre estimado** | La proyección anual del CARF sin ley da balances primario de −3,9 % y total de −7,8 % del PIB. Restando en pesos la ejecución hasta septiembre, los balances de T4 se estimaron en −8,26 % y −11,67 % del PIB del trimestre. Se incorporó el seguimiento del CARF a octubre, que estima gasto total de 18,5 % y primario de 15,9 % del PIB anual, acumulados y sólo por pagos. [Cierre](estado_2026t4.json) · [CARF, seguimiento pp. 20 y 28][seg] | Conciliar cobertura y estacionalidad con el déficit elegido en el punto 1. El seguimiento de pagos de octubre no sustituye el balance trimestral completo. |
| 10 | **Deuda interna, externa y cambio. Medición parcial** | A octubre, el perfil del GNC registra COP 938,780 billones internos y 261,459 billones externos ya convertidos a pesos. El CARF proyecta deuda **neta** de 60,2 % del PIB al cierre. Se recuperaron las TRM de fin de mes, incluida la del 30 de noviembre de **3.498,46 COP/USD**. [Perfil de deuda][deuda] · [CARF, p. 22][carf] · [TRM de la Superfinanciera][trm] | Estimar saldos brutos y activos financieros de diciembre y su valoración en pesos. Para saldos ya convertidos se conserva la valoración reportada. |
| 11 | **Capital privado. Referencia histórica recuperada** | El FMI reporta para Colombia en 2019 un stock privado de **176,44 % del PIB a precios constantes**. Es el último año devuelto por la consulta ICSD para 2019–2026. [FMI, ICSD][icsd] | Escoger una serie de inversión privada a precios compatibles y actualizar el stock desde 2019 por inventario perpetuo, con depreciación y cobertura documentadas. |
| 12 | **Capital público. Referencia histórica recuperada** | En la misma base y año, el stock del gobierno general fue **38,18 %**. Se recuperó la formación bruta de capital fijo (FBCF) trimestral del gobierno general desde 2020-T1 hasta 2026-T2. En T2 fue **9,888 billones de COP corrientes**. [FMI][icsd] · [DANE, anexo por sectores][cntsi] | Deflactar los flujos, completar el segundo semestre y justificar el paso del capital de gobierno general al capital público productivo de COFFEE, incluida la eficiencia de la inversión. |
| 13 | **Posición externa privada y costo. Medición parcial** | Para «otros sectores» de la balanza de pagos, en 2026-T2 había títulos de deuda de cartera por USD 47.444 millones en activos y 26.160 millones en pasivos. Los préstamos figuraban por 7.093 y 46.793 millones, respectivamente. En T3 el saldo de deuda externa bancaria era USD 11.827 millones. La encuesta bancaria documenta costos por línea y plazo. [FMI, PII][pii_fmi] · [Banco, PII][pii_banco] · [Encuesta bancaria, cuadro 1][bancos] | Decidir qué sectores e instrumentos representan el bono del hogar del modelo, valorar la posición neta a diciembre y medir el costo heredado adecuado. El agregado nacional también incluye Gobierno, reservas e inversión directa. El informe de T3 estaba previsto para el 1 de diciembre. [Calendario del Banco][cal_pii] |
| 14 | **Inversión, empleo e insumos importados rezagados. Medición parcial** | En 2026-T2 la FBCF fuera del gobierno general fue **65,725 billones de COP corrientes** (total menos gobierno). En septiembre había **24,249 millones de ocupados**. Las importaciones de materias primas e intermedios sumaron **USD 10.853,35 millones CIF** en T3, por diferencia entre los acumulados de septiembre y junio. [DANE, inversión][cntsi] · [GEIH][geih] · [DANE y DIAN, CUODE][cuode] | Llevar los flujos a volumen y a T4. El residual de inversión incluye empresas públicas clasificadas como sociedades. Las personas ocupadas y los insumos importados en valor requieren correspondencia con trabajo efectivo e insumos reales del modelo. |
| 15 | **Salarios y precios. Medición parcial** | En octubre, IPC **+0,20 % mensual** y **+6,30 % anual**. Los precios al productor subieron **0,31 % mensual** para bienes producidos para consumo interno y **0,57 %** para importados. En septiembre el indicador «Total Sueldos» de la industria manufacturera subió **3,60 % interanual**. [DANE, IPC][ipc] · [IPP][ipp] · [EMMET, anexo nacional][emmet] | Completar el trimestre y construir niveles relativos e inflaciones sectoriales y salariales de la cobertura adecuada. El indicador industrial tiene una cobertura más estrecha que el salario agregado de COFFEE. |
| 16 | **Petróleo en pesos y producción. Medición parcial** | Se recuperaron nueve meses de producción nacional fiscalizada. En septiembre fueron **729.592,85 barriles por día calendario**. Al multiplicar cada precio spot diario del Brent por la TRM vigente del mismo día, el promedio fue **396.552 COP/barril en octubre** (22 cotizaciones). También se guardó noviembre **parcial hasta el día 24** (17 cotizaciones). [ANH, archivo 2026][anh] · [EIA, serie RBRTE][eia] · [Superfinanciera][trm] | Completar cantidades y precios de T4 y elegir entre Brent y precio efectivamente recibido por el crudo colombiano. La valoración mensual a Brent en el CSV aproxima el valor bruto de producción. El paso a utilidades, impuestos y dividendos requiere las participaciones y los rezagos del artículo. |

Para una trayectoria concreta también queda abierta la evolución de las variables exógenas desde 2027-T1, incluida la posibilidad de una base sin nuevas innovaciones. Es una decisión del ejercicio posterior a los 16 puntos.

## Historial y uso de los datos

| Fecha | Cambio registrado | Consecuencia |
|---|---|---|
| 27 nov. 2026 | Se discutieron crecimiento y tasa real y se ejecutó el estacionario colombiano 2,6 % / 3,1 %. | Sus supuestos y su resultado se conservan como un antecedente fechado. [Nota final](../../notes/estado_estacionario_g26_r31.md) |
| 29–30 nov. 2026 | Se empalmó la historia al cierre estimado. Se verificó el problema de factibilidad con inversión pública negativa y se retomó la ecuación fiscal publicada. | Las gráficas de la regla de déficit fijo quedaron archivadas. [Comprobación](../equilibrio_base2026/README.md#resultado-y-prueba-de-factibilidad) |
| 30 nov. 2026 | Se acordaron cuatro aportes iguales al cambio anual de piso. Luego se calculó por separado el efecto directo de la deuda. | El reparto y el coeficiente condicional tienen archivos distintos. [Reparto](ajuste_uniforme_2027.csv) · [Coeficiente](calibracion_parcial_regla_48.json) |
| 30 nov. 2026 | Se recuperaron las notas históricas y se incorporó evidencia oficial para los 16 asuntos, con un corte de datos fechado. | Los saldos de capital de 2019, los agregados sectoriales y los meses parciales quedan disponibles como insumos. El vector inicial y la configuración autoral conservan sus pendientes. |

Las decisiones futuras se registran en este historial con su fecha, número de asunto, elección, motivo, fuente y decisión anterior que sustituyen. Los cortes fechados permiten comparar revisiones. En el [CSV de observaciones](fuentes_20261130/observaciones.csv) cada fila identifica período, unidad y fuente. En las medias diarias también figura el número de fechas. Los valores de capital son estimaciones del FMI y las series del DANE conservan su carácter provisional. El [catálogo](fuentes_20261130/catalogo.json) identifica las descargas y las cifras transcritas.

El [panel fiscal y de PIB](fuentes_20261130/panel_fiscal_pib.csv) incluye ingresos, recaudo tributario, gastos, intereses, préstamo neto y ambos balances del GNC. El balance total es ingresos menos gastos y menos préstamo neto. El primario suma los intereses al balance total. Los porcentajes se calculan sobre el PIB nominal original del mismo trimestre. Las cuentas fiscales se conservan sin ajuste estacional. La columna de PIB real usa la serie ajustada por estacionalidad y calendario. En 2026-T3 los balances primario y total fueron −2,11 % y −5,45 % del PIB del trimestre. [Ministerio de Hacienda][ejec] · [DANE, PIB nominal][pib_nom] · [DANE, PIB real][pib_real]

El [script de extracción](../../scripts/extraer_series_cierre_2026.py) verifica la identidad presupuestaria para cada trimestre, coteja las cifras por campo con el total de la ANH y usa las vigencias de la TRM en fines de semana y festivos. La valoración petrolera multiplica la producción diaria promedio del mes por sus días calendario y por el precio medio en pesos. El script compara los resultados de la extracción y las transcripciones del catálogo con los dos CSV publicados. Puede ejecutarse desde la raíz del repositorio con Python 3.10 o posterior y openpyxl.

```sh
python scripts/extraer_series_cierre_2026.py
```

[paper_cal]: https://repositorio.banrep.gov.co/server/api/core/bitstreams/55a2ff84-61be-4a3e-ad3d-7421b7dff87c/content#page=21
[paper_tabla]: https://repositorio.banrep.gov.co/server/api/core/bitstreams/55a2ff84-61be-4a3e-ad3d-7421b7dff87c/content#page=44
[paper48]: https://repositorio.banrep.gov.co/server/api/core/bitstreams/55a2ff84-61be-4a3e-ad3d-7421b7dff87c/content#page=18
[fig5]: https://repositorio.banrep.gov.co/server/api/core/bitstreams/55a2ff84-61be-4a3e-ad3d-7421b7dff87c/content#page=24
[prima]: https://repositorio.banrep.gov.co/server/api/core/bitstreams/55a2ff84-61be-4a3e-ad3d-7421b7dff87c/content#page=19
[archivos]: https://repositorio.banrep.gov.co/items/9f2eb6d1-da8d-4bbe-98d7-03a546e7138f/full
[hacienda_coffee]: https://www.minhacienda.gov.co/documents/20119/3647973/3.605-2025%2BAGOSTO.pdf/db8a34fe-0016-5bc0-e1bb-37520e4a6b95?download=true&t=1793807391206&version=1.0#page=5
[ley]: https://jurinfo.jep.gov.co/Normograma/Compilacion/docs/ley_1473_2011.htm
[formula]: https://www.carf.gov.co/documents/d/guest/situacion-finanzas-publicas-en-colombia-un-fce-1?download=true#page=10
[escape]: https://www.pte.gov.co/documents/d/portal/mfmp-2026?download=true#page=46
[oil_mfmp]: https://www.pte.gov.co/documents/d/portal/mfmp-2026?download=true#page=148
[elastic]: https://www.carf.gov.co/documents/d/guest/documento-tecnico-elasticidades-2026?download=true#page=16
[carf]: https://www.carf.gov.co/documents/d/guest/pronunciamiento-ley-de-rescate-economico#page=22
[seg]: https://www.carf.gov.co/documents/d/guest/seguimiento-fiscal-noviembre
[tend]: https://www.carf.gov.co/documents/d/guest/documento-tecnico-pib-tendencial-2026?download=true#page=20
[tend_central]: https://www.carf.gov.co/documents/d/guest/documento-tecnico-pib-tendencial-2026?download=true#page=35
[g_banco]: https://www.banrep.gov.co/es/publicaciones-investigaciones/informe-politica-monetaria/recuadro1-julio-2025
[r_banco]: https://www.banrep.gov.co/sites/default/files/publicaciones/archivos/presentacion-informe-politica-monetaria-octubre-2026.pdf#page=14
[ipom]: https://www.banrep.gov.co/es/publicaciones-investigaciones/informe-politica-monetaria/octubre-2026
[tasa]: https://www.banrep.gov.co/es/noticias/junta-directiva/minutas-banrep-octubre-2026
[agenda]: https://banrep.gov.co/es/noticias/calendario-actividades-junta-directiva/reunion-noviembre-2026
[deuda]: https://www.taxonomiaverde.gov.co/documents/d/guest/perfil-deuda-bruta-gnc-octubre-2026?download=true
[ejec]: https://www.minhacienda.gov.co/documents/20119/421881/Balance+Fiscal+GNC+2004-2026+%28mensual+y+trimestral%29+P%C3%A1gina+web+%28sin+links%29+-+Septiembre+2026.xlsx
[pib_nom]: https://www.dane.gov.co/files/operaciones/PIB/anex-GastoCorriente-IIItrim2026.xlsx
[pib_real]: https://www.dane.gov.co/files/operaciones/PIB/anex-GastoConstantes-IIItrim2026.xlsx
[trm]: https://www.datos.gov.co/Econom-a-y-Finanzas/Tasa-de-Cambio-Representativa-del-Mercado-Historic/mcec-87by
[icsd]: https://data.imf.org/Datasets/ICSD
[cntsi]: https://www.dane.gov.co/files/operaciones/CNTSI/anex-CNTSI-Serie-IItrim2026.xlsx
[pii_fmi]: https://api.imf.org/external/sdmx/2.1/data/IMF.STA,IIP/COL....Q?startPeriod=2026-Q2&endPeriod=2026-Q2
[pii_banco]: https://banrep.gov.co/es/publicaciones-investigaciones/informe-balanza-pagos/segundo-trimestre-2026
[cal_pii]: https://www.banrep.gov.co/es/eventos/divulgacion-informacion-economica/balanza-pagos-tercer-trimestre
[bancos]: https://repositorio.banrep.gov.co/bitstreams/b186adb8-3f4f-4437-83dc-639fcc8250ab/download#page=4
[geih]: https://www.dane.gov.co/files/operaciones/GEIH/bol-GEIH-sep2026.pdf
[cuode]: https://www.dane.gov.co/files/operaciones/IMP/anex-IMP-ImpoClasiCUODE-sep2026.xlsx
[ipc]: https://www.dane.gov.co/files/operaciones/IPC/oct2026/bol-IPC-oct2026.pdf
[ipp]: https://www.dane.gov.co/files/operaciones/IPP/bol-IPP-oct2026.pdf
[emmet]: https://www.dane.gov.co/files/operaciones/EMMET/anex-EMMET-TotalNacional-sep2026.xlsx
[anh]: https://www.anh.gov.co/documents/33830/Producci%C3%B3n_Fiscalizada_Crudo_2026_9x9dS8I.xlsx
[eia]: https://www.eia.gov/opendata/browser/petroleum/pri/spt
