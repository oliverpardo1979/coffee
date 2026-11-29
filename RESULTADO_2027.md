# Default conjunto después de la noticia de 2027

La corrida recupera el estado estacionario de 2019, el choque fiscal de 2020 y la historia común hasta el cierre de 2026. El control de cumplimiento inicia el ajuste en 2027. En la rama de pérdida de credibilidad, la noticia llega en 2027-T1 y el gobierno revisa su decisión de pago una vez, en 2029-T1. Se mantienen la regla de Taylor y el tipo de cambio flotante.

La reestructuración supuesta aplica una quita del 50 % a las dos clases de deuda y cierra ambos mercados públicos durante ocho trimestres. En este juego la probabilidad condicional de reestructurar en la revisión es prácticamente uno. La calibración de costos y recuperación es ilustrativa. El resultado carece de interpretación como pronóstico para Colombia.

El cálculo partió del punto de control conjunto con parámetro de continuación 0,025. Al revaluarlo, el residuo máximo fue 4,76 × 10⁻¹⁴. Se completó la transición hasta el parámetro objetivo 2 y se resolvieron los horizontes de 160, 320 y 640 trimestres. En el horizonte final, el residuo máximo fue 1,36 × 10⁻¹³ y el error de la comprobación independiente del precio de la deuda externa fue 2,33 × 10⁻¹⁵. Entre los dos últimos horizontes, la mayor diferencia en las coordenadas de la trayectoria principal durante los primeros 80 trimestres fue 1,67 × 10⁻⁹.

Pasaron las verificaciones implementadas de balances, inversión, exclusión y convergencia. La producción admite libre disposición como extensión propia de COFFEE. Quedan abiertas la unicidad global, la comparación con varias fechas de decisión y la reproducción de la Figura 5 original.

## Reproducción

Desde la raíz del repositorio, usar Python 3.12 con NumPy 2.3.5 y SciPy 1.18.1. Ejecutar `python scripts/resume_joint_2027.py`. El programa retoma el estado más reciente en `outputs/bifurcation2027/joint_resume/`, o el punto original si ese directorio todavía carece de un estado guardado. El resumen numérico y las pruebas están en `outputs/bifurcation2027/joint_resumed_summary.json`.
