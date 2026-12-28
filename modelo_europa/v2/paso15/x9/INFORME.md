# X9.1 | Evaluación en papel frente a V2

**Descartado.** X9 pierde 13 aciertos entre los tres marcadores y 15 en el 1X2. También aumenta la pérdida logarítmica del 1X2. Cada una de esas tres condiciones basta para descartar la receta. La referencia activa, la Mini App, los registros de pronósticos y las tareas automáticas siguen intactos.

## Resultados en los mismos 1.320 partidos

Diez ligas de 2026/27 desde la jornada 2 hasta el corte del 22 de diciembre. Se recuperó el 100 % de la muestra de referencia y se reprodujeron los tres conteos de control de V2. Las diferencias son X9 menos V2. Los intervalos de aciertos están en puntos porcentuales.

| Aciertos | V2 | X9 | Solo X9 | Solo V2 | Diferencia | IC 95 % |
|---|---:|---:|---:|---:|---:|---:|
| Top 3 | 370 (28,03 %) | 357 (27,05 %) | 34 | 47 | -0,98 | -2,48 a +0,59 |
| 1X2 | 727 (55,08 %) | 712 (53,94 %) | 11 | 26 | -1,14 | -1,98 a -0,26 |
| Primer marcador | 125 (9,47 %) | 129 (9,77 %) | 31 | 27 | +0,30 | -0,92 a +1,46 |
| Top 3 en los 307 empates | 115 (37,46 %) | 101 (32,90 %) | 0 | 14 | -4,56 | -7,03 a -2,33 |

El intervalo del top 3 incluye cero. En el 1X2 todo el intervalo queda por debajo de cero. X9 sí acierta cuatro marcadores principales más, con una diferencia compatible con el azar.

### Por qué importa el empate

De los 307 empates reales (23,26 %), V2 cubrió 115 y X9 cubrió 101 entre sus tres marcadores. En los otros 1.013 partidos las cifras fueron 255 y 256. La menor cobertura de empates explica toda la caída neta del top 3. El 1-1 pasó de encabezar 913 listas a encabezar 699. Esa variedad tuvo un coste en aciertos.

En el 1X2 ninguno eligió el empate como primera opción. Su probabilidad media pasó del 20,74 % en V2 al 19,47 % en X9. El signo se decide sumando probabilidades de muchos marcadores en la rama UEFA. Un 1-1 individual puede encabezar el listado aunque una victoria tenga más probabilidad acumulada.

### Calidad de las probabilidades

En estas métricas un valor menor es mejor. Los intervalos se presentan en la escala de cada métrica.

| Métrica | V2 | X9 | Diferencia | IC 95 % |
|---|---:|---:|---:|---:|
| Log loss 1X2 | 0,96836 | 0,97253 | +0,00417 | -0,00509 a +0,01409 |
| Log loss de marcador | 3,08610 | 3,08111 | -0,00499 | -0,01391 a +0,00445 |
| RPS 1X2 | 0,19838 | 0,19920 | +0,00083 | -0,00168 a +0,00337 |
| Brier del empate | 0,17708 | 0,17741 | +0,00033 | -0,00037 a +0,00103 |

## Cobertura por liga

| Liga | Partidos | Top 3 V2 | Top 3 X9 | 1X2 V2 | 1X2 X9 |
|---|---:|---:|---:|---:|---:|
| Bundesliga | 117 | 30 (25,64 %) | 29 (24,79 %) | 66 (56,41 %) | 65 (55,56 %) |
| Bélgica | 126 | 25 (19,84 %) | 22 (17,46 %) | 73 (57,94 %) | 71 (56,35 %) |
| Eredivisie | 142 | 27 (19,01 %) | 31 (21,83 %) | 76 (53,52 %) | 75 (52,82 %) |
| LaLiga | 162 | 55 (33,95 %) | 53 (32,72 %) | 89 (54,94 %) | 87 (53,70 %) |
| Ligue 1 | 117 | 40 (34,19 %) | 34 (29,06 %) | 62 (52,99 %) | 56 (47,86 %) |
| Premier League | 150 | 45 (30,00 %) | 44 (29,33 %) | 71 (47,33 %) | 71 (47,33 %) |
| Primeira Liga | 125 | 44 (35,20 %) | 43 (34,40 %) | 72 (57,60 %) | 73 (58,40 %) |
| Serie A | 150 | 43 (28,67 %) | 42 (28,00 %) | 85 (56,67 %) | 84 (56,00 %) |
| Superliga | 96 | 28 (29,17 %) | 26 (27,08 %) | 53 (55,21 %) | 53 (55,21 %) |
| Süper Lig | 135 | 33 (24,44 %) | 33 (24,44 %) | 80 (59,26 %) | 77 (57,04 %) |

## Diseño y trazabilidad

- El [protocolo](PROTOCOLO.md) se registró en `ef94f8c` el 28/12/2026 a las 00:40:11 UTC. El [ajuste](parametros.json) quedó congelado en `5866bc3`. El evaluador y las pruebas se guardaron en `1ebc709` antes de puntuar. La evaluación terminó a las 00:44:25 UTC.
- Se usó 2023/24 como historial y 3.208 partidos de 2024/25 en 208 fechas para el ajuste. La huella de la muestra coincide con X7. La reconstrucción histórica nacional aproxima las intensidades y carece del contexto UEFA completo. Se mantuvo 2025/26 fuera del experimento de ajuste.
- X9 estima el total de goles y, para cada total posible, reparte los goles entre los equipos según la relación de fuerzas. La estimación eligió los límites Poisson y binomial, con dispersión adicional cero. El reparto sí cambia con el total hipotético. En la malla de 24 por 24 la masa máxima omitida fue 6,03 × 10⁻¹² como cota superior.
- Se mantuvieron las dos entradas previas de V2, las medias del panel para los marcadores y las de UEFA para el 1X2 con temperatura 0,8. El lector histórico validó identidades, resultados, cortes anteriores al partido, intensidades, probabilidades y listas. La previsión X9 solo recibe medias previas y parámetros congelados.
- Comparación pareada con 10.000 remuestreos de las 87 fechas completas, semilla 2627 e intervalos percentiles. Los [agregados por liga](comparacion.json) incluyen intervalos y huellas. No hay selección posterior de ligas. La muestra ya se usó en otros ensayos. Los intervalos no corrigen esa reutilización ni las comparaciones múltiples.
- Las seis pruebas automáticas cubren los límites de la distribución, la normalización, la simetría, los cortes temporales, la integridad de la receta y el remuestreo pareado con la regla de descarte. Desde la raíz de esta rama se pueden ejecutar con `python -B -m unittest modelo_europa.v2.paso15.x9.test_x9`. El ajuste y la evaluación rechazan sobrescribir sus entregas.

La comparación es retrospectiva. X9 queda fuera del registro de futuros partidos y no ocupa una plaza de retador.
