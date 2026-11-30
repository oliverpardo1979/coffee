# COFFEE original desde el cierre estimado de 2026-T4

Al 30 de noviembre de 2026 se pueden reconstruir las referencias colombianas de cierre y escribir la regla fiscal publicada. Los insumos disponibles todavía dejan indeterminada la trayectoria de equilibrio desde 2027-T1. El archivo de cierre contiene exclusivamente historia y estimaciones hasta 2026-T4. [Datos de partida](estado_2026t4.json)

## Qué se conoce del cierre

| Magnitud | 2026 completo | 2026-T4 | Procedencia |
|---|---:|---:|---|
| Balance primario del GNC | −3,90 % | −8,26 % | Proyección anual del CARF. T4 estimado con la ejecución hasta septiembre |
| Balance total del GNC | −7,80 % | −11,67 % | Misma construcción |
| Intereses del GNC | 3,90 % | 3,41 % | Diferencia entre los dos balances |
| Deuda neta del GNC | 60,20 % del PIB anual al cierre | Mismo saldo de diciembre | Proyección del CARF |
| PIB real | Crecimiento de 2,00 % | Crecimiento trimestral de 0,92 % | DANE hasta T3 y proyección anual del Banco |
| IPC | 7,10 % entre diciembres | 1,29 % entre septiembre y diciembre | IPC del DANE y proyección del Banco |
| Tasa de política | | 12,25 % efectiva anual | Supuesto de mantener la tasa de octubre hasta diciembre |

El cierre central del CARF ya contempla un recorte adicional de gasto antes de terminar 2026. Esto forma parte de la proyección de partida. La política fiscal de 2027 queda por determinar en el modelo. [CARF, primera página](https://www.carf.gov.co/documents/d/guest/pronunciamiento-ley-de-rescate-economico#page=1)

Los balances son porcentajes del PIB nominal del período. Para calcular un flujo de T4 se toma la proyección anual en pesos, se resta la ejecución hasta septiembre y se divide por el PIB nominal original estimado de T4. Se conserva el deflactor de T3 en la proyección del PIB ajustado y se cierra la suma anual de los cuatro trimestres. La estacionalidad de los flujos y la cobertura del GNC importan al pasarlos al sector público estilizado del modelo. El JSON conserva los montos para verificar las cuentas. [CARF, pronunciamiento 20](https://www.carf.gov.co/documents/d/guest/pronunciamiento-ley-de-rescate-economico) · [Ministerio de Hacienda, ejecución trimestral](https://www.minhacienda.gov.co/documents/20119/421881/Balance+Fiscal+GNC+2004-2026+%28mensual+y+trimestral%29+P%C3%A1gina+web+%28sin+links%29+-+Septiembre+2026.xlsx) · [Historia trimestral utilizada](../equilibrio_base2026/historia.csv)

El archivo conserva los niveles del PIB real ajustado desde 2025-T1 para construir las tasas de crecimiento con la tendencia que utilice la versión original. La inflación general sirve de referencia para medir el cierre. La indexación salarial y los precios sectoriales requieren sus propias series o estimaciones. [PIB del DANE](https://www.dane.gov.co/files/operaciones/PIB/anex-GastoConstantes-IIItrim2026.xlsx) · [IPC de septiembre](https://www.dane.gov.co/files/operaciones/IPC/sep2026/bol-IPC-sep2026.pdf) · [Informe de Política Monetaria de octubre](https://www.banrep.gov.co/es/publicaciones-investigaciones/informe-politica-monetaria/octubre-2026) · [Decisión de tasa de octubre](https://www.banrep.gov.co/es/noticias/junta-directiva/minutas-banrep-octubre-2026)

## Qué se puede aplicar de la ecuación 48

El artículo expresa la regla en términos del **déficit**, positivo cuando hay faltante. Puede operar sobre el primario o el total. La meta del trimestre depende de la referencia de largo plazo, el déficit del trimestre anterior, el PIB contemporáneo, la deuda sobre PIB del trimestre anterior y el precio del petróleo en pesos del trimestre anterior. Los tres últimos términos miden desviaciones relativas respecto de sus propias referencias. Para resolver 2027-T1, el PIB de 2027-T1 debe determinarse conjuntamente con las demás variables de equilibrio. [Ecuación 48, página impresa 17](https://repositorio.banrep.gov.co/server/api/core/bitstreams/55a2ff84-61be-4a3e-ad3d-7421b7dff87c/content#page=18) · [Implementación de la ecuación](../../replication/regla_fiscal_48.py)

La sección 3 publica déficits estacionarios redondeados de 0,7 % del PIB para el primario y 3,5 % para el total. Si se usan los flujos trimestrales del GNC sin ajuste estacional como aproximación, la contribución del déficit heredado y la referencia para 2027-T1 se escribiría como `0,7 + 7,56 × ρ_D` puntos del PIB con el primario y `3,5 + 8,17 × ρ_D` con el total. Todavía hay que incorporar los tres términos de brecha. Estos cálculos ilustran lo que queda identificado antes de escoger la configuración y de conciliar las coberturas. En el cálculo de la deuda de largo plazo, el artículo reporta crecimiento de 3,3 % y tasa real de 2 %. El estacionario de la réplica anterior usa 2,6 % y 3,1 % respectivamente. [Calibración publicada, página impresa 20](https://repositorio.banrep.gov.co/server/api/core/bitstreams/55a2ff84-61be-4a3e-ad3d-7421b7dff87c/content#page=21) · [Configuración de la réplica anterior](../steady_state_g26_r31/solution.json)

## Qué falta para resolver la trayectoria

- **Configuración fiscal.** La tabla 3 no da valores a `ρ_D`, `ρ_PIB`, `ρ_B` ni `ρ_oil`. El artículo admite varios instrumentos fiscales y emplea dos políticas particulares en la figura 5. La inversión como instrumento y la meta trimestral de −3,15 % empleadas en nuestra réplica identifican un ejercicio anterior. [Tabla 3, página impresa 43](https://repositorio.banrep.gov.co/server/api/core/bitstreams/55a2ff84-61be-4a3e-ad3d-7421b7dff87c/content#page=44) · [Ejercicio previo](../equilibrio_base2026/README.md)
- **Deuda y petróleo.** La ecuación 49 suma pasivos internos y externos valorados en moneda nacional. El CARF proyecta deuda neta del GNC. El perfil de octubre registra deuda bruta interna por 938,780 billones de pesos y externa por 261,459 billones. Para diciembre hay que conciliar los activos financieros, la composición y el denominador del PIB con la medición de COFFEE. Para el petróleo hace falta la medición de su precio trimestral en pesos en relación con la referencia de la misma calibración. [Perfil de octubre, Ministerio de Hacienda](https://www.taxonomiaverde.gov.co/documents/d/guest/perfil-deuda-bruta-gnc-octubre-2026?download=true)
- **Otros estados.** Los capitales privado y público, la posición externa privada, los rezagos de inversión, los salarios, los precios domésticos e importados y los rezagos petroleros requieren medición o estimación en unidades del modelo. El archivo de inicialización de la réplica asignaba valores estacionarios a varios de ellos. La brecha publicada por el Banco en su presentación de octubre se define sobre cuatro trimestres acumulados. Usarla para el término contemporáneo de la ecuación 48 exige una conversión coherente con la tendencia. [Presentación del Banco](https://banrep.gov.co/sites/default/files/publicaciones/archivos/presentacion-informe-politica-monetaria-octubre-2026.pdf)

En el archivo oficial del Borrador 1324 figura el PDF del artículo. Tampoco se localizó el programa de esa versión en la carpeta COFFEE de Drive ni en la búsqueda de repositorios. Un informe de Hacienda menciona una carpeta interna denominada COFFEE-core y documenta una recalibración posterior. Para producir la trayectoria se necesita la configuración efectiva de la versión del artículo o material equivalente que identifique sus parámetros, el instrumento y las convenciones para estimar los estados. [Registro oficial de archivos](https://repositorio.banrep.gov.co/items/9f2eb6d1-da8d-4bbe-98d7-03a546e7138f/full) · [Informe de Hacienda, página 5](https://www.minhacienda.gov.co/documents/20119/3647973/3.605-2025%2BAGOSTO.pdf/db8a34fe-0016-5bc0-e1bb-37520e4a6b95?download=true&t=1793807391206&version=1.0)

## Reproducción

Estos comandos regeneran el cierre y comprueban la ecuación desde la raíz del repositorio con Python 3.10 o posterior y NumPy.

```sh
python scripts/preparar_cierre_coffee_original.py
python scripts/test_regla_fiscal_48.py
```
