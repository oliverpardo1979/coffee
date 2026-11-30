# Crecimiento de largo plazo: actualización de referencia

27 de noviembre de 2026. Oliver señaló que el crecimiento de largo plazo actual se aproxima a2,6%. Se verificó el fundamento de esa observación. No se modificaron las calibraciones guardadas.

En COFFEE, p20/PDF21, el3,3% se utiliza en la calibración estacionaria de deuda. El apéndice p32/PDF33 define g mediante el crecimiento de A y deriva beta. En nuestra reconstrucción, la senda equilibrada del PIB crece con A. La identificación exacta entre el3,3% de la sección fiscal y el g de la Euler autoral sigue pendiente del código.

El Banco de la República publicó en julio2025 una actualización del crecimiento de estado estacionario de sus modelos de pronóstico desde3,3% a2,65% anual. El recuadro menciona Patacon y4GM, no demuestra una actualización de COFFEE. Fuente oficial: https://www.banrep.gov.co/es/publicaciones-investigaciones/informe-politica-monetaria/recuadro1-julio-2025 . Confianza High en el dato de la fuente.

El CARF también publica un crecimiento tendencial que converge a aproximadamente2,6% en su documento de mayo2026 PIB tendencial2026-2037. Fuente: https://www.carf.gov.co/documents/d/guest/documento-tecnico-pib-tendencial-2026?download=true . No confundir con crecimiento observado o pronosticado para un año concreto. Las estimaciones de estado estacionario y PIB tendencial no son idénticos conceptos, aunque sirven como referencias para una recalibración explícita.

Con g2,6% y r2% anuales, sigma1,1 y zSW1, beta trimestral=1,002110197 y rho=1,001467355. El problema de valor finito permanece. Para convergencia se requiere r>2,6%. Para beta<1 se requiere r>2,863689%. Con r3%, beta=0,999668985 y rho=0,999027709. Para g2,65%, el umbral beta<1 es r>2,918832%, y r3% también supera ambos umbrales. Confianza High en esta aritmética condicional.

Esto cambia la recomendación para una aplicación actualizada: primero fijar el objetivo de crecimiento de largo plazo entre2,6% y2,65% según la fuente escogida y recalibrar el estado estacionario completo. Una tasa3% sería un candidato matemáticamente admisible, no una estimación empírica ni la calibración de los autores.4% ya no es necesario para superar el umbral de descuento de ese escenario, aunque el benchmark previo se preserva. No se ha resuelto ni comprobado la determinación dinámica de g2,6/r3.

La réplica histórica debe conservar3,3% como dato publicado. La actualización para Colombia actual es un escenario propio. No se traslada mecánicamente un crecimiento de PIB potencial a un parámetro de PTF sin verificar la senda equilibrada del modelo.

scripts/check_growth_update.py calcula9combinaciones de tasa/crecimiento y comprueba la identidad rho=G/R. Salida en outputs/growth_update/diagnostics.json y log en outputs/growth_update_run.log. No se ejecutó de nuevo el solver completo ni una simulación de default.
