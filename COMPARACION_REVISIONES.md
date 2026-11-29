# Cuándo ocurre el default conjunto

Al abrir una revisión trimestral antes y otra después de 2029-T1, el primer impago sigue concentrado en ese trimestre. La probabilidad acumulada de reestructurar dentro de la ventana permanece prácticamente en 100 % bajo los costos y la recuperación supuestos.

| Fecha | Primer default con revisión única | Primer default con tres revisiones | Probabilidad condicional con tres revisiones |
|---|---:|---:|---:|
| 2028-T4 | 0 % | 15,61 % | 15,61 % |
| 2029-T1 | ≈100 % | 78,40 % | 92,91 % |
| 2029-T2 | 0 % | 5,99 % | ≈100 % |

La probabilidad condicional se aplica a quienes llegaron a ese trimestre pagando íntegramente. Por ejemplo, el 84,39 % llega a la revisión central. De ese grupo reestructura el 92,91 %, equivalente al 78,40 % de las trayectorias iniciales.

Cuando llega la noticia en 2027-T1, el precio del bono externo pasa de 0,6230 a 0,6215 y el del doméstico de 0,4722 a 0,4688, en las unidades de precio del modelo. El consumo privado agregado al impacto pasa de 0,6131 a 0,6083, una caída del 0,78 % frente al caso de una fecha.

Ambos juegos parten del mismo estado de cierre de 2026, con quita conjunta de 50 %, exclusión de ocho trimestres y un máximo de un episodio. Permitir las fechas adyacentes es un supuesto experimental. Los resultados son condicionales a la calibración del modelo.

Para reproducir, ejecutar primero `python scripts/solve_joint_reviews.py` y luego `python scripts/compare_joint_reviews.py`. Desactivar las oportunidades adyacentes recupera el control. La corrida completa pasa las verificaciones de equilibrio, precios externos, inversión y horizonte del proyecto a 640 trimestres. El residuo máximo es 3,24 × 10⁻¹³. Los estados a 160, 320 y 640 trimestres y las probabilidades sin redondear están en [los resultados de la bifurcación](outputs/bifurcation2027).
