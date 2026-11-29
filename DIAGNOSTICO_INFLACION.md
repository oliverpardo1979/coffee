# Por qué oscila la inflación en el escenario 3

El diagnóstico usa la revisión única de default conjunto en 2029-T1. En 2027, antes de cualquier impago, la inflación del IPC alterna entre −11,2 %, +27,9 %, −5,8 % y +31,9 %, en tasas anualizadas. La medida de oscilación es la media de los tres cambios absolutos entre tasas trimestrales anualizadas de 2027.

## Mecanismo en las ecuaciones

| 2027 | T1 | T2 | T3 | T4 |
|---|---:|---:|---:|---:|
| Empleo, % frente a tendencia | −8,3 | +6,6 | −8,9 | +5,8 |
| Componente laboral estático | 0,799 | 0,783 | 0,784 | 0,774 |
| Ajuste contemporáneo de empleo | −0,209 | +0,394 | −0,223 | +0,388 |
| Término de ajuste futuro descontado | −0,434 | +0,205 | −0,418 | +0,169 |
| Costo marginal doméstico / precio doméstico | 0,157 | 1,382 | 0,143 | 1,330 |
| Inflación doméstica anualizada, % | −12,2 | +34,8 | −7,2 | +36,8 |
| Inflación importada anualizada, % | −5,5 | −4,4 | +1,9 | +8,9 |

Los tres componentes laborales suman el costo marginal relativo por la condición de demanda de trabajo. Son contribuciones marginales con signo, no gastos de caja. Los costos de ajuste en nivel son cuadráticos. En T1 el empleo es bajo y se espera contratar en T2. Una unidad adicional de trabajo hoy reduce tanto la caída contemporánea como la expansión necesaria mañana. En T2 ocurre lo contrario. La curva de Phillips doméstica transmite la oscilación a precios; su término prospectivo compensa parte de la presión del costo marginal en los cuatro trimestres.

## Contrafactuales

Todos los experimentos heredan el mismo estado al cierre de 2026. Las modificaciones se introducen desde la noticia. Se vuelve a resolver el árbol y se recalcula su probabilidad de default. Las variantes de parámetros estructurales recalculan también la condición terminal por QZ.

| Experimento | Variación media absoluta del IPC anualizado, puntos porcentuales |
|---|---:|
| Cumplimiento desde 2027 | 0,92 |
| Postergación con pago íntegro | 2,64 |
| Default conjunto de referencia | 36,84 |
| Consumo público constante en 2027, con la misma media trimestral real | 36,87 |
| Costos de ajuste de empleo e insumos importados 20 % menores | 33,90 |
| Respuesta de Taylor a inflación 10 % menor | 36,52 |
| Indexación doméstica 10 % menor | 38,98 |
| Costo de ajustar precios domésticos 10 % menor | 39,55 |
| Quita conjunta de 45 % en lugar de 50 % | 37,71 |

Fijar el consumo público permite que varíe el déficit durante esos cuatro trimestres. Esta prueba reproduce la conclusión a horizontes de 160 y 320 trimestres. Las sensibilidades restantes son diagnósticos locales a 160 trimestres. El intento con exclusión de siete trimestres y la continuación hasta una reducción del 40 % en ambos costos de ajuste no convergieron. No se infiere de ello inexistencia del equilibrio.

La evidencia identifica un mecanismo de transmisión y amplificación y descarta la necesidad del zigzag del gasto público para producir el del IPC en 2027. La raíz no lineal con riesgo presenta una alternancia conjunta de cantidades y precios. La atribución última de esa alternancia a un único supuesto y la unicidad global de la raíz siguen abiertas.

Las ecuaciones y pruebas reproducibles están en `scripts/diagnose_inflation.py`, `scripts/test_inflation_spending.py`, `scripts/test_inflation_contract.py` y `scripts/test_inflation_input_adjustment.py`. Cada script escribe sus resultados en `outputs/bifurcation2027/inflation_*.json`.
