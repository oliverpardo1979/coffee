# Colombia. Ajuste parcial con pago íntegro, 2027–2030

Corte de información del 29 de noviembre de 2026. Cobertura del Gobierno Nacional Central (GNC). Montos en billones de pesos corrientes.

## Cierre fiscal de partida

El PIB nominal de referencia es 1.929,64 billones, denominador del perfil oficial de deuda de octubre. La proyección central del CARF sitúa la deuda neta de cierre en 60,2 % del PIB, el déficit primario en 3,9 % y el déficit total en 7,8 %. El anexo del CARF estima 4,0 % y 7,7 % de déficit primario y total si no hay un recorte adicional antes de diciembre. En octubre, el saldo bruto observado era 1.200,24 billones y la posición de caja en pesos, incluido el portafolio de TES del Tesoro, era 15,2 billones. La caja en moneda extranjera y el saldo utilizable de diciembre siguen abiertos.

## Proyección de financiación

El escenario aplica la evaluación del CARF del proyecto de Ley de Rescate Económico. Se llama parcial porque el ajuste mejora el saldo primario y deja la deuda en ascenso. Se paga el 100 % del principal y los intereses. Los déficits totales incluyen todos los intereses fiscales, incluidos los de deuda nueva en la senda del CARF. El costo de las colocaciones se calcula por separado para describir las condiciones de acceso. Sumarlo a esos déficits contaría dos veces el mismo concepto.

La necesidad bruta aproxima el déficit total más los vencimientos heredados más el principal que vuelve a vencer de lo emitido desde 2027. Se supone caja constante, cero privatizaciones y cero ajustes entre el déficit fiscal y el déficit de caja. Cambios de disponibilidades, rezago presupuestal, operaciones de tesorería, indexación, tipo de cambio, diferencias entre precio y nominal y canjes modifican la necesidad efectiva. La deuda neta mecánica del CSV acumula déficits con ajustes saldo-flujo iguales a cero. Los saldos fiscales publicados por el CARF incorporan otros supuestos.

El PIB nominal de 2027 se aproxima en 2.100 billones a partir de la equivalencia redondeada del Banco de la República entre 2 % del PIB y 42 billones. Para 2028–2030 se supone crecimiento nominal anual de 6 %. La hoja Resumen-Total del perfil de octubre reporta amortizaciones en millones de pesos en las filas 47 a 50. Se incorporan las cuatro subastas semanales de TCO de noviembre con vencimiento el 2 de noviembre de 2027 (4,95 billones nominales) y el tramo de 2030 de la subasta TES del 12 de noviembre (1 billón). El perfil hasta el cierre de diciembre es provisional. El canje aplazado al primer trimestre de 2027 solo afectará el cálculo cuando se conozca su resultado.

## Condiciones de emisión

Se simula una combinación constante de 10 % a un año, 25 % a cuatro años y 40 % a nueve años en pesos, más 25 % a diez años en dólares. Se usan plazos constantes desde cada nueva colocación, amortización única al vencimiento y emisión equivalente a la par. Los cortes de TES y el cupón del global de diez años sirven de referencias. No se estiman primas por colocar más volumen. Los montos y costos en dólares se expresan en pesos al cambio de colocación, con cambio constante para los cálculos comparables. Los TCO se representan por principal recibido e interés por separado. El perfil heredado conserva los valores nominales oficiales. El interés sobre los nuevos títulos es un equivalente anual a saldo completo. El momento de la colocación determina el costo de la primera vigencia. Los archivos anuales permiten identificar el monto a refinanciar, pero el perfil agregado de octubre no identifica los picos intranuales.

## Control trimestral de COFFEE

Se conserva el estado macroeconómico del último control de pago íntegro y su composición de deuda, reescalando ambos saldos para que la deuda neta inicial equivalga a 60,2 % del PIB trimestral anualizado. Es una aproximación al denominador anual observado. Los demás estados iniciales proceden de la historia simulada. Se impone el déficit primario del CARF en cada trimestre de 2027–2030 y se reactiva la regla estabilizadora de COFFEE desde 2031, con semivida de ocho trimestres para la brecha exógena. El ajuste fiscal opera por consumo público. La trayectoria del PIB y el consumo se expresa en unidades del modelo. Se comprueban las ecuaciones, los balances y la sensibilidad a extender el horizonte de 160 a 320 trimestres. El modelo usa deuda de amortización geométrica y tasas endógenas. La simulación de tesorería utiliza el perfil contractual por vencimiento y las referencias de mercado. Los resultados de tesorería son condicionales a poder colocar el volumen requerido.

## Reproducción

Desde la raíz del repositorio, ejecutar `python outputs/financiamiento2027/financiamiento.py` y `python outputs/financiamiento2027/control_coffee.py` con las dependencias de COFFEE instaladas. Los archivos CSV detallan el financiamiento anual y las colocaciones. El JSON de control conserva los resultados y residuos del equilibrio. Los enlaces a las fuentes primarias se encuentran en insumos.json.
