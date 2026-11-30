# Tasa real de largo plazo: evidencia y conceptos

27 de noviembre de 2026. Revisión focalizada para juzgar los valores2%,3% y4%. No se modificó ninguna calibración ni se ejecutó un nuevo equilibrio.

## Qué tasa se está discutiendo

En la reconstrucción, r es el rendimiento real doméstico de un periodo que aparece en la Euler, expresado como tasa anual efectiva para calibrarlo. La tasa nominal doméstica está vinculada a Taylor, p16/PDF17, y su Fisher está en p32/PDF33. Largo plazo significa aquí el nivel de estado estacionario de esa tasa, no necesariamente el rendimiento de un título a diez años.

El paper también reporta2% para la calibración de deuda, p20/PDF21. La identificación de ambos usos y su frecuencia permanece como inferencia hasta recuperar el código. La tasa externa de52 incorpora una prima sobre la tasa externa libre de riesgo. La deuda doméstica y la tasa monetaria están simplificadas en el modelo impreso. No importar una tasa implícita de deuda como si fuera automáticamente la tasa de la Euler.

## Evidencia revisada

1. Laubach-Williams y Holston-Laubach-Williams definen r-star como la tasa real corta compatible con una economía a plena capacidad e inflación estable. Es una variable latente estimada, no un rendimiento de mercado observable. Fuente primaria y referencias: https://www.newyorkfed.org/research/policy/rstar . Las estimaciones internacionales no son estimaciones para Colombia.

2. Banco de la República, presentación del Informe de Política Monetaria de octubre2026, publicada6noviembre2026, diapositiva14/PDF14: el supuesto de tasa real neutral para2026 es3,1%, creciente en el horizonte del pronóstico. Fuente: https://www.banrep.gov.co/sites/default/files/publicaciones/archivos/presentacion-informe-politica-monetaria-octubre-2026.pdf . Confianza High en el dato. Es un supuesto para2026, no una estimación demostrada de un estado estacionario perpetuo. La lectura como calibración constante requiere juicio adicional.

3. CARF, Documento técnico MFMP2025, p93/PDF93, nota76: un ejercicio de sensibilidad usa crecimiento real2,6% y tasa implícita real de deuda4,1%, frente a5,1% en la alternativa. Fuente oficial: https://www.carf.gov.co/documents/d/guest/2025-07-23-documento-tecnico-mfmp-2025?download=true . Confianza High en el supuesto publicado. Se comprobó texto e imagen local outputs/neutral_rate_review/carf2025_pdf93.png. Es costo implícito de deuda en un ejercicio, no tasa neutral monetaria ni validación de una tasa marginal perpetua.

4. Blanchard2019, Public Debt and Low Interest Rates, NBER WP25621 y AER109(4),1197-1229: examina deuda cuando el rendimiento seguro queda por debajo del crecimiento. Fuente primaria: https://www.nber.org/papers/w25621 . La condición r>g de nuestra reconstrucción determinista con hogar infinito no es una ley empírica general. Confianza High en esa distinción. No extrapolar sus resultados de EEUU directamente a Colombia.

## Juicio para el proyecto

El2% no es por sí mismo un error económico.4% tampoco es un valor absurdo, pero su defensa difiere según se trate de tasa neutral doméstica o costo de deuda pública. La elección previa4% fue un benchmark de consistencia interna, no una estimación empírica de la tasa neutral colombiana.

Para una aplicación actualizada, un candidato central alrededor de3%-3,1% tiene una referencia empírica más directa para la tasa real de equilibrio vinculada a política que fijar4% por defecto. Confianza Medium como nivel constante de largo plazo, porque la tasa neutral no es observable y el3,1% citado es específico de2026.4% puede conservarse como sensibilidad de tasa alta. No es un intervalo de confianza estimado.

Para el costo de deuda, calibrar por separado plazo, moneda, prima, indexación y tasas de la deuda existente y de nuevas emisiones según el contrato implementado. El4,1% del CARF es una referencia de otro concepto. No sumarlo automáticamente como prima a una tasa neutral que ya recoge condiciones de riesgo, ni duplicar la prima que ya incluye COFFEE.

Elegir r sólo para forzar beta<1 sería una calibración circular. Primero contrastar el concepto con la evidencia y después verificar si la estructura del modelo puede sostener esa combinación. Si el par empírico no es admisible bajo las ecuaciones impresas, revisar la estructura y la versión autoral. La réplica histórica mantiene2% y3,3% como objetivos publicados, sin promoverlos a equilibrio validado.

No se ha recalibrado ni validado un estado estacionario g2,6/r3,1 ni su determinación dinámica. Las comprobaciones aritméticas previas g2,6/r3 están en outputs/growth_update/diagnostics.json. Esta revisión no constituye una nueva prueba numérica del DSGE.
