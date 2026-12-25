# LuckyGuy | Comparación de V2 con tres mercados y dos factores de juego

Temporada 2026/27, desde la jornada 2 hasta el 22 de diciembre de 2026. Evaluación cerrada el 2026-12-25 UTC. Investigación privada.

**Decisión. Mantener V2.** Las cinco alternativas pierden aciertos en los tres marcadores principales. El hándicap es la señal más interesante para la distribución de probabilidades. En 1.221 partidos acierta nueve marcadores principales adicionales, pero pierde nueve top 3 y dos signos. Bajar el log loss indica que asignó, en conjunto, más probabilidad a lo que ocurrió. Esa métrica puede mejorar aunque cambie poco o empeore la primera opción.

La V2 activa se reprodujo en los 1.320 partidos de referencia. Acertó 727 signos (55,08 %), 125 marcadores principales (9,47 %) y 370 entre los tres primeros (28,03 %). El log loss 1X2 fue 0,96836. Las cuotas faltantes se excluyen de cada par. Las flechas indican **V2 activa → ensayo en exactamente los mismos encuentros**.

## Comparación de los tres mercados sobre la misma muestra

316 encuentros, 23 fechas del 20 de noviembre al 21 de diciembre. Esta intersección se usa para comparar mercados entre sí. El hándicap corrige cuatro signos y estropea uno. La diferencia neta de tres queda dentro del margen de incertidumbre.

| Señal añadida | Partidos | 1X2 | Top 1 | Top 3 |
| --- | ---: | ---: | ---: | ---: |
| Más/menos 2,5 | 316 | 163 (51,58 %) → 163 (51,58 %) | 36 (11,39 %) → 37 (11,71 %) | 90 (28,48 %) → 88 (27,85 %) |
| Hándicap asiático | 316 | 163 (51,58 %) → 166 (52,53 %) | 36 (11,39 %) → 36 (11,39 %) | 90 (28,48 %) → 88 (27,85 %) |
| Ambos marcan | 316 | 163 (51,58 %) → 163 (51,58 %) | 36 (11,39 %) → 35 (11,08 %) | 90 (28,48 %) → 88 (27,85 %) |

| Señal | Δ 1X2 (pp) | IC 95 % | Δ top 3 (pp) | IC 95 % | Nuevos aciertos top 3 | Aciertos perdidos top 3 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Más/menos 2,5 | 0,00 | [0,00 a 0,00] | -0,63 | [-2,34 a 1,56] | 4 | 6 |
| Hándicap asiático | 0,95 | [-0,34 a 2,36] | -0,63 | [-2,31 a 1,03] | 2 | 4 |
| Ambos marcan | 0,00 | [0,00 a 0,00] | -0,63 | [-2,06 a 0,56] | 1 | 3 |

| Señal | Log loss 1X2 | IC 95 % de la diferencia | RPS 1X2 | Log loss del marcador |
| --- | ---: | ---: | ---: | ---: |
| Más/menos 2,5 | 0,99708 → 0,99682 | [-0,000938 a 0,000393] | 0,20375 → 0,20369 | 3,09600 → 3,09292 |
| Hándicap asiático | 0,99708 → 0,99587 | [-0,003475 a 0,001287] | 0,20375 → 0,20331 | 3,09600 → 3,09209 |
| Ambos marcan | 0,99708 → 0,99694 | [-0,000513 a 0,000246] | 0,20375 → 0,20373 | 3,09600 → 3,09378 |

## Toda la cobertura de cada señal

| Señal añadida | Partidos | 1X2 | Top 1 | Top 3 |
| --- | ---: | ---: | ---: | ---: |
| Más/menos 2,5 | 1223 | 674 (55,11 %) → 674 (55,11 %) | 117 (9,57 %) → 116 (9,48 %) | 342 (27,96 %) → 336 (27,47 %) |
| Hándicap asiático | 1221 | 674 (55,20 %) → 672 (55,04 %) | 117 (9,58 %) → 126 (10,32 %) | 342 (28,01 %) → 333 (27,27 %) |
| Ambos marcan | 335 | 170 (50,75 %) → 170 (50,75 %) | 37 (11,04 %) → 36 (10,75 %) | 94 (28,06 %) → 93 (27,76 %) |
| Concentración de remates | 1095 | 598 (54,61 %) → 597 (54,52 %) | 109 (9,95 %) → 110 (10,05 %) | 311 (28,40 %) → 309 (28,22 %) |
| Cambio tras el descanso | 1029 | 564 (54,81 %) → 561 (54,52 %) | 104 (10,11 %) → 104 (10,11 %) | 291 (28,28 %) → 290 (28,18 %) |

| Señal | Δ 1X2 (pp) | IC 95 % | Δ top 3 (pp) | IC 95 % | Nuevos aciertos top 3 | Aciertos perdidos top 3 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Más/menos 2,5 | 0,00 | [0,00 a 0,00] | -0,49 | [-1,37 a 0,39] | 9 | 15 |
| Hándicap asiático | -0,16 | [-0,80 a 0,49] | -0,74 | [-1,52 a 0,08] | 7 | 16 |
| Ambos marcan | 0,00 | [0,00 a 0,00] | -0,30 | [-1,37 a 0,70] | 2 | 3 |
| Concentración de remates | -0,09 | [-0,66 a 0,42] | -0,18 | [-0,89 a 0,46] | 6 | 8 |
| Cambio tras el descanso | -0,29 | [-0,96 a 0,31] | -0,10 | [-0,67 a 0,48] | 4 | 5 |

| Señal | Log loss 1X2 | IC 95 % de la diferencia | RPS 1X2 | Log loss del marcador |
| --- | ---: | ---: | ---: | ---: |
| Más/menos 2,5 | 0,96465 → 0,96413 | [-0,000905 a -0,000165] | 0,19833 → 0,19824 | 3,08425 → 3,08176 |
| Hándicap asiático | 0,96364 → 0,96145 | [-0,003498 a -0,000833] | 0,19837 → 0,19765 | 3,08381 → 3,07867 |
| Ambos marcan | 1,00278 → 1,00266 | [-0,000423 a 0,000218] | 0,20374 → 0,20373 | 3,10263 → 3,10055 |
| Concentración de remates | 0,97322 → 0,97332 | [-0,000763 a 0,001095] | 0,19820 → 0,19823 | 3,09501 → 3,09587 |
| Cambio tras el descanso | 0,96909 → 0,96914 | [-0,000953 a 0,001171] | 0,19839 → 0,19838 | 3,08968 → 3,09044 |

Las diferencias se calculan como ensayo menos V2. En aciertos, un aumento es mejor. En log loss y RPS, una disminución es mejor. Los intervalos se obtuvieron con 10.000 remuestreos pareados de fechas completas, semilla 2627. Los intervalos de los dos aciertos principales incluyen cero en los cinco ensayos. El intervalo [0 a 0] indica que ningún acierto cambió en esta muestra, sin garantizar igualdad futura. El [archivo de métricas](evaluacion.json) incluye intervalos al 99,5 % para los diez contrastes principales y los intervalos del resto de métricas.

## Procedencia y límites

- [Football-Data, definiciones de columnas](https://www.football-data.co.uk/notes.txt). Se usaron los precios previos al cierre de bet365 de más y menos 2,5 y las cuotas asiáticas con su línea AHh. Se excluyeron todas las columnas de cierre. El archivo identifica el tipo de cuota pero carece de hora individual. Estos cruces son retrospectivos y no demuestran que el precio estuviera disponible al emitir el pronóstico. Faltaron las 96 observaciones danesas y un partido de Rayo Vallecano y Athletic por diferencia de fecha. Otras dos filas carecían del par asiático completo y válido.
- [Open Matchday, repositorio de oladeeayo](https://github.com/oladeeayo/open-matchday). Se consultaron versiones históricas del archivo de cuotas, con revisión publicada en fecha anterior al partido y antigüedad máxima de 14 días. Se exigió identificar liga, fecha, jornada, equipos y evento de forma inequívoca, además de las dos opciones de tiempo completo en dos casas o más. Se tomó la mediana sin margen por casa. Hay 335 cruces en ocho ligas. Bélgica y Portugal quedan fuera de este mercado. Los recuentos por jugador y los parciales históricos también proceden de Open Matchday.
- Son comparaciones sobre una temporada ya estudiada. El uso de archivos históricos tampoco descarta correcciones posteriores del proveedor. La evaluación prospectiva requiere capturas con sello horario, al menos 300 nuevos pares, intervalo de mejora por fechas, protección del top 3 y aprobación del responsable. No se han activado candidatos ni modificado previsiones registradas.

## Cómo hice el entrenamiento y cómo usaría el panel

1. Partiría de las dos salidas de V2. Los goles por equipo forman la matriz Poisson para ordenar los marcadores. Para el 1X2 se utiliza la rama UEFA calibrada. El favorito se elige por la suma de probabilidades de todos sus marcadores. Por eso un equipo puede ser favorito y el 1–1 ser el marcador individual más probable.
2. Para probar cada mercado quité el margen normalizando las inversas de sus dos cuotas. Fijé antes de evaluar un peso de 80 % para la probabilidad del modelo y 20 % para la del mercado. Reponderé las celdas de cada matriz con el menor cambio relativo que cumple esa restricción. El hándicap incluye devoluciones y liquidaciones de medias apuestas en líneas de cuarto. Cada mercado se prueba solo. El precio de 1X2 no interviene.
3. Para los factores propios entrené dos ajustes independientes. En cada fecha utilicé la tasa de gol de V2 como base de una regresión Poisson con un coeficiente y penalización 12. La media, la escala y el coeficiente proceden exclusivamente del historial previo. Para la liga objetivo también se exigió una jornada anterior. Mínimo de 100 partidos utilizables para ajustar y al menos dos partidos previos por equipo. Los ajustes finales para futuras pruebas quedan separados del cálculo histórico.
4. **Concentración de remates.** Estimé la probabilidad de que dos tiros distintos pertenezcan al mismo futbolista. Solo se usan partidos con identificación individual y suma coincidente con los tiros del equipo. Un valor alto indica que el ataque se reparte entre pocos jugadores. El factor no presupone que vayan a jugar.
5. **Cambio tras el descanso.** Comparé el diferencial de goles de la segunda parte con el de la primera en partidos anteriores. Dividí la suma por los encuentros válidos más cinco y comparé ambos rivales. Es una medida aproximada de cómo terminan sus partidos. Los parciales del encuentro que se predice nunca entran en ese cálculo.
6. Para un pronóstico nuevo conservaría V2. Mi siguiente hipótesis sería medir cuánto volumen de remates pierde el once anunciado respecto al habitual, descontando lo que aporta el reemplazo. Exigiría la hora verificable del anuncio y pronósticos separados antes y después del once. Solo tiene sentido ensayarlo con nueva evidencia frente a las pruebas previas de alineaciones. No utilizaría el resultado real para reajustar el mismo partido.

## Desglose por liga

Los valores por liga son aciertos. La diferencia de cobertura entre factores explica los distintos denominadores. Las ligas sin observaciones no aparecen en el bloque correspondiente.

### Más/menos 2,5

1223 partidos, 80 fechas, del 2026-08-14 al 2026-12-22. 

| Liga | Partidos | 1X2 | Top 1 | Top 3 |
| --- | ---: | ---: | ---: | ---: |
| Bundesliga | 117 | 66 → 66 | 11 → 11 | 30 → 29 |
| Bélgica | 126 | 73 → 73 | 7 → 7 | 25 → 25 |
| Eredivisie | 142 | 76 → 76 | 11 → 11 | 27 → 27 |
| LaLiga | 161 | 89 → 89 | 23 → 23 | 55 → 56 |
| Ligue 1 | 117 | 62 → 62 | 12 → 11 | 40 → 38 |
| Premier League | 150 | 71 → 71 | 18 → 19 | 45 → 43 |
| Primeira Liga | 125 | 72 → 72 | 13 → 13 | 44 → 42 |
| Serie A | 150 | 85 → 85 | 15 → 15 | 43 → 45 |
| Süper Lig | 135 | 80 → 80 | 7 → 6 | 33 → 31 |

### Hándicap asiático

1221 partidos, 80 fechas, del 2026-08-14 al 2026-12-22. 

| Liga | Partidos | 1X2 | Top 1 | Top 3 |
| --- | ---: | ---: | ---: | ---: |
| Bundesliga | 116 | 66 → 65 | 11 → 12 | 30 → 28 |
| Bélgica | 126 | 73 → 72 | 7 → 8 | 25 → 25 |
| Eredivisie | 141 | 76 → 77 | 11 → 11 | 27 → 25 |
| LaLiga | 161 | 89 → 87 | 23 → 24 | 55 → 52 |
| Ligue 1 | 117 | 62 → 61 | 12 → 14 | 40 → 37 |
| Premier League | 150 | 71 → 71 | 18 → 20 | 45 → 44 |
| Primeira Liga | 125 | 72 → 71 | 13 → 13 | 44 → 44 |
| Serie A | 150 | 85 → 87 | 15 → 17 | 43 → 43 |
| Süper Lig | 135 | 80 → 81 | 7 → 7 | 33 → 35 |

### Ambos marcan

335 partidos, 24 fechas, del 2026-11-20 al 2026-12-21. 

| Liga | Partidos | 1X2 | Top 1 | Top 3 |
| --- | ---: | ---: | ---: | ---: |
| Bundesliga | 45 | 25 → 25 | 3 → 2 | 10 → 10 |
| Eredivisie | 43 | 22 → 22 | 5 → 5 | 10 → 10 |
| LaLiga | 48 | 28 → 28 | 9 → 9 | 16 → 16 |
| Ligue 1 | 26 | 9 → 9 | 4 → 4 | 11 → 11 |
| Premier League | 60 | 27 → 27 | 6 → 6 | 16 → 16 |
| Serie A | 50 | 24 → 24 | 5 → 5 | 12 → 12 |
| Superliga | 18 | 7 → 7 | 1 → 1 | 4 → 5 |
| Süper Lig | 45 | 28 → 28 | 4 → 4 | 15 → 13 |

### Concentración de remates

1095 partidos, 63 fechas, del 2026-09-06 al 2026-12-22. Se evaluaron 397 cortes por fecha, liga y jornada. El ajuste final reservado utiliza 1214 partidos y estima un coeficiente estandarizado de 0,02193.

| Liga | Partidos | 1X2 | Top 1 | Top 3 |
| --- | ---: | ---: | ---: | ---: |
| Bundesliga | 108 | 61 → 61 | 11 → 9 | 29 → 29 |
| Bélgica | 94 | 53 → 53 | 7 → 7 | 21 → 21 |
| Eredivisie | 114 | 58 → 59 | 10 → 12 | 25 → 24 |
| LaLiga | 137 | 77 → 76 | 20 → 20 | 48 → 47 |
| Ligue 1 | 102 | 57 → 57 | 11 → 11 | 36 → 34 |
| Premier League | 132 | 63 → 62 | 13 → 15 | 36 → 35 |
| Primeira Liga | 94 | 52 → 52 | 11 → 9 | 31 → 32 |
| Serie A | 136 | 74 → 74 | 15 → 15 | 37 → 37 |
| Superliga | 64 | 33 → 33 | 5 → 6 | 20 → 21 |
| Süper Lig | 114 | 70 → 70 | 6 → 6 | 28 → 29 |

### Cambio tras el descanso

1029 partidos, 63 fechas, del 2026-09-06 al 2026-12-22. Se evaluaron 364 cortes por fecha, liga y jornada. El ajuste final reservado utiliza 1137 partidos y estima un coeficiente estandarizado de 0,00090.

| Liga | Partidos | 1X2 | Top 1 | Top 3 |
| --- | ---: | ---: | ---: | ---: |
| Bundesliga | 108 | 61 → 60 | 11 → 10 | 29 → 30 |
| Bélgica | 94 | 53 → 53 | 7 → 7 | 21 → 21 |
| Eredivisie | 114 | 58 → 57 | 10 → 10 | 25 → 23 |
| LaLiga | 137 | 77 → 78 | 20 → 19 | 48 → 48 |
| Ligue 1 | 102 | 57 → 57 | 11 → 11 | 36 → 36 |
| Premier League | 130 | 62 → 62 | 13 → 15 | 36 → 35 |
| Primeira Liga | 94 | 52 → 52 | 11 → 11 | 31 → 32 |
| Serie A | 136 | 74 → 73 | 15 → 15 | 37 → 37 |
| Süper Lig | 114 | 70 → 69 | 6 → 6 | 28 → 28 |

## Verificación

[Protocolo y cierre de diseño](../experimentos.md) | [Resultados numéricos](evaluacion.json) | [Código de evaluación](modelo.py) | [Vista móvil](preview/pronostico-375.png) | [Vista de escritorio](preview/pronostico-1100.png)

Las nueve pruebas del ensayo y las 84 del módulo de producción pasaron. En Edge se probaron 320, 375, 720 y 1.100 píxeles con la interfaz del servidor local y respuestas simuladas. Se verificaron los tres favoritos posibles, los nombres largos, la jornada sin pronóstico, la simulación, el cambio de modelo y la pestaña de resultados. La comprobación no usó una cuenta real de Telegram.

El archivo de evaluación se conserva sin repetir el ensayo. Este informe se puede volver a generar desde sus agregados con `python modelo_europa/v2/paso15/senales_2627/informe.py`.
