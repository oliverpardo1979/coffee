# Qué explica la diferencia de 2027

Los dos escenarios parten del mismo primer trimestre. La rama de pago bajo estrés conserva la posibilidad de un default futuro. En la rama de default en T2 hay un único evento, una quita del 10 % y restricciones temporales de crédito y productividad. El contrafactual conserva todo lo ocurrido hasta T1 y todas las condiciones posteriores de esa segunda rama, pero en T2 cambia la quita al 0 %. Se vuelve a resolver el equilibrio condicional desde T2. Es una intervención inesperada en el nodo, sin recalibrar las probabilidades anteriores ni revisar precios ya contratados.

| Promedio real anual de 2027 | Default frente a pago bajo estrés | Quita del 10 % frente a 0 % dentro de la rama del evento |
|---|---:|---:|
| PIB | +0,73 % | +0,38 % |
| Consumo privado | +0,94 % | −0,63 % |
| Consumo público | +1,50 % | +6,11 % |
| Servicio contractual (principal e intereses) | −8,42 % | −7,75 % |

En unidades equivalentes a puntos del PIB real medio de la rama de pago bajo estrés, la contribución contable de la quita al producto es +0,386, de un diferencial total de +0,734. Las compras públicas aportan +0,935, el consumo privado −0,447, la inversión privada −0,445 y las exportaciones netas +0,343. El resto del diferencial entre los dos escenarios mezcla las restricciones de crédito, la pérdida de productividad y el cambio en el riesgo futuro. La quita afecta también la riqueza de los tenedores de deuda doméstica. Estas cuentas no aíslan ese efecto patrimonial de otros mecanismos privados.

Reproducción desde la raíz del repositorio: `python outputs/refinanciacion2027/canales.py`. Se verifican las identidades de gasto y de caja en cada trimestre. El JSON contiene las series trimestrales en niveles reales ajustados por tendencia.
