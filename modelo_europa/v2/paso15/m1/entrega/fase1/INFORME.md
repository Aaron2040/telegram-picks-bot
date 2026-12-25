# M1 | Filtro histórico y comparación con V2

**Decisión de fase 1. M1 supera el filtro histórico.** Mantener V2 activa y esperar autorización para la prueba prospectiva. No se registró ninguna previsión nueva en producción.

En 2025/26 la pérdida del marcador de M1 fue 0,02013 menor que la del núcleo de H1. El intervalo emparejado del 95 % va de −0,02770 a −0,01259, enteramente por debajo de cero. Hubo 37 aciertos adicionales en el top 3 (+1,30 puntos porcentuales). El extremo inferior del intervalo del top 3 toca cero. El criterio registrado exigía conservar los aciertos y evidencia de reducción de la pérdida. El núcleo H2 acertó cinco primeros marcadores más que M1.

En los 1.222 pares de 2026/27, M1 sumó 24 aciertos en el top 3 y ocho en el primer marcador respecto de V2. V2 acertó siete signos más. El intervalo de la diferencia en top 3 va de +0,24 a +3,77 puntos. Los del primer marcador, acierto 1X2, pérdida 1X2 y RPS incluyen cero. No hay evidencia suficiente de una mejora general en 1X2.

**Alcance.** Las cuotas previas de Football-Data carecen de hora de captura individual. No se conoce si estaban disponibles a la hora de emisión de V2. Esta comparación es retrospectiva y descriptiva. No acredita una ventaja operativa ni autoriza ninguna promoción. La temporada 2025/26 ya se utilizó para 1X2 en H1/H2 y para algunos parámetros del núcleo. El top 3 mide si el resultado exacto entró en una de tres opciones.

## Muestras y trazabilidad


| Bloque | Aptos M1 | Con referencia | Fuera del cruce |
| --- | ---: | ---: | ---: |
| Desarrollo 2023/24 y 2024/25 | 6.064 | No aplica | No aplica |
| 2025/26 | 2.943 | 2.857 | 86 sin núcleo elegible |
| 2026/27 hasta el 22/12 | 1.306 | 1.222 | 84 sin par V2 desde J2 |

Los 2.895 pronósticos de cada núcleo se reprodujeron antes del cruce, comprobando 1X2 y orden de los tres marcadores con la auditoría H1/H2. De ellos, 38 quedaron fuera de los aptos de fase 0. Las 86 filas sin previsión elegible no completaban el cruce con la auditoría inicial de temporada. Se respetó su historial original y se incorporaron los resultados de cada día solo al pasar al siguiente.

Se incluyen las 1.320 previsiones archivadas de V2 desde la segunda jornada. Quedaron 98 sin M1 comparable, 96 de Dinamarca, una de Eredivisie y una de LaLiga. No se rellenaron huecos. Se cruzó por liga, fecha y ambos equipos normalizados y se comprobó el resultado. El corte de los datos de cada previsión V2 precede al día del partido. Las pérdidas emplean logaritmos naturales. En las tablas, LL es la pérdida logarítmica y RPS mide el error acumulado en el orden local, empate, visitante.

## Diseño y congelación

El [registro previo](REGISTRO.md) se publicó en el commit d7ec12538b99cbb38c4397f8a9446dfde13a4035. La curva completa de los 21 candidatos y la distribución de frecuencias se conservan en [congelado.json](congelado.json). Ganó **rho = −0,07** con LL de desarrollo 2,897519. Se congeló el 2026-12-25T09:20:19.090715+00:00. La única puntuación comenzó el 2026-12-25T09:24:14.601073+00:00. Horas UTC.

- **M1** ajusta dos tasas a los promedios 1X2 y más/menos de 2,5 sin margen. El 1X2 se obtiene de la matriz de 0 a 12 goles por equipo. La versión por lotes replica el cálculo de mercado.py y descarta pasos intermedios inadmisibles.
- **Núcleo H1 (B)** usa goles históricos y remates de la propia campaña. **Núcleo H2** incluye también remates históricos. Ambos conservan las matrices de 0 a 23 goles y calibración del 1X2 con temperatura 0,8. Se comparan los núcleos previos a las mezclas con cuotas.
- **Frecuencias** usa una sola distribución de marcadores del desarrollo. Se aplica un mínimo de 10⁻¹⁵ únicamente al calcular el logaritmo de probabilidades nulas o diminutas.
- **V2 activa** conserva el 1X2 calibrado y la matriz de su lista original de marcadores. La matriz para escenas quedó fuera.
- Los intervalos son percentiles de 10.000 remuestreos de fechas completas con reemplazo, semilla 2627. Cada fecha arrastra los mismos partidos para todos los modelos. Las diferencias se calculan dentro de cada remuestreo. Los intervalos por liga son exploratorios, sin corrección por comparaciones múltiples.

## Residuos superiores a 0,03


| Temporada | Liga | Fecha | Local | Visitante | Muestra | Residuo máximo |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 2023/24 | Süper Lig | 2024-05-18 | Kayserispor | Konyaspor | desarrollo | 0,08589497 |
| 2023/24 | Süper Lig | 2024-05-26 | Konyaspor | Galatasaray | desarrollo | 0,17231865 |
| 2024/25 | Süper Lig | 2025-05-18 | Antalyaspor | Gaziantep | desarrollo | 0,03175343 |

Los tres se conservaron al seleccionar rho en desarrollo. Ninguno pertenece a las dos evaluaciones. Abajo se repiten las tablas sin residuos altos con el mismo rho y sin retocar cuotas. Por eso coinciden las muestras principales y las de sensibilidad.

## Lectura de los intervalos

Cada celda de intervalos contiene la estimación y los límites del 95 % entre corchetes. Los aciertos se expresan en porcentaje y las diferencias de aciertos en puntos porcentuales. Las diferencias siempre restan la referencia a M1. La brecha de empates es probabilidad prevista menos frecuencia observada. El [resumen](resumen.json) contiene todos los intervalos por liga y el detalle de calibración por tramo y liga.

## Muestras completas

### Filtro histórico de 2025/26

2857 encuentros de 195 fechas.

| Modelo | LL marcador ↓ | Top 1 ↑ | Top 3 ↑ | 1X2 ↑ | LL 1X2 ↓ | RPS ↓ |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| M1 | 2,86987 | 374 (13,09 %) | 979 (34,27 %) | 1521 (53,24 %) | 0,97555 | 0,19578 |
| Núcleo H1 | 2,89000 | 369 (12,92 %) | 942 (32,97 %) | 1479 (51,77 %) | 0,99317 | 0,20004 |
| Núcleo H2 | 2,88957 | 379 (13,27 %) | 936 (32,76 %) | 1476 (51,66 %) | 0,99257 | 0,19970 |
| Frecuencias | 3,04509 | 334 (11,69 %) | 849 (29,72 %) | 1232 (43,12 %) | 1,07566 | 0,22955 |

#### Estimaciones e IC 95 %

| Métrica | M1 | Núcleo H1 | Núcleo H2 | Frecuencias |
| --- | ---: | ---: | ---: | ---: |
| LL marcador | 2,86987 [2,83900 a 2,90127] | 2,89000 [2,85835 a 2,92257] | 2,88957 [2,85838 a 2,92135] | 3,04509 [2,99554 a 3,10158] |
| Top 1 | 13,09 [11,82 a 14,38] | 12,92 [11,55 a 14,36] | 13,27 [11,95 a 14,67] | 11,69 [10,53 a 12,92] |
| Top 3 | 34,27 [32,59 a 35,94] | 32,97 [31,23 a 34,74] | 32,76 [31,01 a 34,53] | 29,72 [28,21 a 31,30] |
| 1X2 | 53,24 [51,26 a 55,18] | 51,77 [49,90 a 53,61] | 51,66 [49,71 a 53,58] | 43,12 [41,30 a 44,89] |
| LL 1X2 | 0,97555 [0,95850 a 0,99268] | 0,99317 [0,97384 a 1,01267] | 0,99257 [0,97434 a 1,01123] | 1,07566 [1,06783 a 1,08404] |
| RPS | 0,19578 [0,19107 a 0,20048] | 0,20004 [0,19488 a 0,20528] | 0,19970 [0,19482 a 0,20466] | 0,22955 [0,22659 a 0,23236] |

#### Diferencias emparejadas e IC 95 %

| Métrica | M1 − Núcleo H1 | M1 − Núcleo H2 | M1 − Frecuencias |
| --- | ---: | ---: | ---: |
| LL marcador | −0,02013 [−0,02770 a −0,01259] | −0,01970 [−0,02672 a −0,01271] | −0,17522 [−0,21453 a −0,14225] |
| Top 1 | 0,18 [−0,86 a 1,21] | −0,18 [−1,11 a 0,75] | 1,40 [0,53 a 2,24] |
| Top 3 | 1,30 [0,00 a 2,55] | 1,51 [0,31 a 2,67] | 4,55 [2,97 a 6,16] |
| 1X2 | 1,47 [0,64 a 2,35] | 1,58 [0,70 a 2,43] | 10,12 [8,36 a 11,85] |
| LL 1X2 | −0,01762 [−0,02359 a −0,01180] | −0,01701 [−0,02218 a −0,01206] | −0,10011 [−0,11397 a −0,08633] |
| RPS | −0,00426 [−0,00610 a −0,00248] | −0,00392 [−0,00544 a −0,00242] | −0,03377 [−0,03843 a −0,02914] |

#### Calibración de empates

| Modelo | Prevista (%) | Observada (%) | Brecha (pp) |
| --- | ---: | ---: | ---: |
| M1 | 24,75 [24,57 a 24,93] | 25,90 [24,28 a 27,63] | −1,15 [−2,85 a 0,46] |
| Núcleo H1 | 21,71 [21,53 a 21,89] | 25,90 [24,28 a 27,63] | −4,19 [−5,90 a −2,58] |
| Núcleo H2 | 21,84 [21,68 a 21,99] | 25,90 [24,28 a 27,63] | −4,06 [−5,77 a −2,45] |
| Frecuencias | 25,68 [25,68 a 25,68] | 25,90 [24,28 a 27,63] | −0,23 [−1,95 a 1,40] |

| Modelo | Tramo de probabilidad | N | Empates | Prevista | Observada |
| --- | ---: | ---: | ---: | ---: | ---: |
| M1 | 0 a <10 % | 13 | 1 | 9,42 % | 7,69 % |
| M1 | 10 a <20 % | 384 | 62 | 16,80 % | 16,15 % |
| M1 | 20 a <30 % | 2311 | 627 | 25,76 % | 27,13 % |
| M1 | 30 a <40 % | 149 | 50 | 30,95 % | 33,56 % |
| Núcleo H1 | 0 a <10 % | 56 | 5 | 8,15 % | 8,93 % |
| Núcleo H1 | 10 a <20 % | 718 | 145 | 16,81 % | 20,19 % |
| Núcleo H1 | 20 a <30 % | 2057 | 585 | 23,68 % | 28,44 % |
| Núcleo H1 | 30 a <40 % | 26 | 5 | 30,65 % | 19,23 % |
| Núcleo H2 | 0 a <10 % | 34 | 4 | 8,10 % | 11,76 % |
| Núcleo H2 | 10 a <20 % | 642 | 125 | 16,93 % | 19,47 % |
| Núcleo H2 | 20 a <30 % | 2180 | 610 | 23,49 % | 27,98 % |
| Núcleo H2 | 30 a <40 % | 1 | 1 | 30,88 % | 100,00 % |
| Frecuencias | 20 a <30 % | 2857 | 740 | 25,68 % | 25,90 % |

#### Resultados por liga

| Liga | N | Modelo | LL marcador ↓ | Top 1 ↑ | Top 3 ↑ | 1X2 ↑ | LL 1X2 ↓ | RPS ↓ | X prevista | X real |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Bundesliga | 297 | M1 | 3,02434 | 33 (11,11 %) | 85 (28,62 %) | 165 (55,56 %) | 0,94724 | 0,18816 | 23,45 % | 24,58 % |
| Bundesliga | 297 | Núcleo H1 | 3,05010 | 26 (8,75 %) | 83 (27,95 %) | 165 (55,56 %) | 0,96431 | 0,19104 | 19,98 % | 24,58 % |
| Bundesliga | 297 | Núcleo H2 | 3,05312 | 29 (9,76 %) | 78 (26,26 %) | 166 (55,89 %) | 0,96688 | 0,19183 | 20,08 % | 24,58 % |
| Bundesliga | 297 | Frecuencias | 3,30888 | 34 (11,45 %) | 81 (27,27 %) | 131 (44,11 %) | 1,06985 | 0,23084 | 25,68 % | 24,58 % |
| Bélgica | 291 | M1 | 2,89764 | 40 (13,75 %) | 96 (32,99 %) | 140 (48,11 %) | 1,00772 | 0,21251 | 25,21 % | 23,37 % |
| Bélgica | 291 | Núcleo H1 | 2,91470 | 34 (11,68 %) | 99 (34,02 %) | 138 (47,42 %) | 1,02401 | 0,21859 | 22,47 % | 23,37 % |
| Bélgica | 291 | Núcleo H2 | 2,90519 | 43 (14,78 %) | 102 (35,05 %) | 141 (48,45 %) | 1,01587 | 0,21570 | 22,70 % | 23,37 % |
| Bélgica | 291 | Frecuencias | 3,16454 | 34 (11,68 %) | 89 (30,58 %) | 120 (41,24 %) | 1,07744 | 0,23676 | 25,68 % | 23,37 % |
| Eredivisie | 282 | M1 | 2,99532 | 41 (14,54 %) | 96 (34,04 %) | 149 (52,84 %) | 0,98766 | 0,19684 | 22,73 % | 26,60 % |
| Eredivisie | 282 | Núcleo H1 | 3,00060 | 36 (12,77 %) | 97 (34,40 %) | 145 (51,42 %) | 1,00377 | 0,19926 | 19,05 % | 26,60 % |
| Eredivisie | 282 | Núcleo H2 | 2,99952 | 39 (13,83 %) | 96 (34,04 %) | 147 (52,13 %) | 1,00033 | 0,19809 | 19,27 % | 26,60 % |
| Eredivisie | 282 | Frecuencias | 3,20719 | 32 (11,35 %) | 79 (28,01 %) | 123 (43,62 %) | 1,07525 | 0,22760 | 25,68 % | 26,60 % |
| LaLiga | 369 | M1 | 2,75926 | 59 (15,99 %) | 150 (40,65 %) | 201 (54,47 %) | 0,96650 | 0,19600 | 25,92 % | 24,66 % |
| LaLiga | 369 | Núcleo H1 | 2,77840 | 68 (18,43 %) | 143 (38,75 %) | 193 (52,30 %) | 0,97591 | 0,19877 | 23,04 % | 24,66 % |
| LaLiga | 369 | Núcleo H2 | 2,77828 | 70 (18,97 %) | 143 (38,75 %) | 192 (52,03 %) | 0,97696 | 0,19895 | 22,97 % | 24,66 % |
| LaLiga | 369 | Frecuencias | 2,89158 | 56 (15,18 %) | 139 (37,67 %) | 180 (48,78 %) | 1,05403 | 0,22480 | 25,68 % | 24,66 % |
| Ligue 1 | 297 | M1 | 3,01861 | 31 (10,44 %) | 96 (32,32 %) | 161 (54,21 %) | 0,97374 | 0,19874 | 24,34 % | 24,92 % |
| Ligue 1 | 297 | Núcleo H1 | 3,05140 | 35 (11,78 %) | 85 (28,62 %) | 153 (51,52 %) | 1,00097 | 0,20587 | 21,19 % | 24,92 % |
| Ligue 1 | 297 | Núcleo H2 | 3,04895 | 33 (11,11 %) | 85 (28,62 %) | 155 (52,19 %) | 0,99884 | 0,20528 | 21,60 % | 24,92 % |
| Ligue 1 | 297 | Frecuencias | 3,13125 | 29 (9,76 %) | 83 (27,95 %) | 137 (46,13 %) | 1,06357 | 0,22765 | 25,68 % | 24,92 % |
| Premier League | 369 | M1 | 2,86585 | 47 (12,74 %) | 119 (32,25 %) | 182 (49,32 %) | 1,01652 | 0,20660 | 24,51 % | 27,10 % |
| Premier League | 369 | Núcleo H1 | 2,88241 | 45 (12,20 %) | 117 (31,71 %) | 177 (47,97 %) | 1,03218 | 0,20999 | 21,42 % | 27,10 % |
| Premier League | 369 | Núcleo H2 | 2,87743 | 47 (12,74 %) | 120 (32,52 %) | 177 (47,97 %) | 1,03060 | 0,20906 | 21,43 % | 27,10 % |
| Premier League | 369 | Frecuencias | 2,95169 | 45 (12,20 %) | 103 (27,91 %) | 157 (42,55 %) | 1,07983 | 0,22798 | 25,68 % | 27,10 % |
| Primeira Liga | 287 | M1 | 2,79581 | 38 (13,24 %) | 96 (33,45 %) | 162 (56,45 %) | 0,92129 | 0,17657 | 24,80 % | 27,18 % |
| Primeira Liga | 287 | Núcleo H1 | 2,80065 | 36 (12,54 %) | 99 (34,49 %) | 162 (56,45 %) | 0,93583 | 0,17878 | 21,70 % | 27,18 % |
| Primeira Liga | 287 | Núcleo H2 | 2,80964 | 33 (11,50 %) | 96 (33,45 %) | 158 (55,05 %) | 0,94041 | 0,17981 | 21,82 % | 27,18 % |
| Primeira Liga | 287 | Frecuencias | 3,00106 | 28 (9,76 %) | 71 (24,74 %) | 116 (40,42 %) | 1,08726 | 0,23051 | 25,68 % | 27,18 % |
| Serie A | 370 | M1 | 2,74483 | 43 (11,62 %) | 136 (36,76 %) | 200 (54,05 %) | 0,97825 | 0,19654 | 26,23 % | 25,68 % |
| Serie A | 370 | Núcleo H1 | 2,76987 | 48 (12,97 %) | 128 (34,59 %) | 195 (52,70 %) | 0,99545 | 0,20174 | 23,61 % | 25,68 % |
| Serie A | 370 | Núcleo H2 | 2,77045 | 43 (11,62 %) | 121 (32,70 %) | 190 (51,35 %) | 0,99390 | 0,20117 | 23,75 % | 25,68 % |
| Serie A | 370 | Frecuencias | 2,91304 | 34 (9,19 %) | 107 (28,92 %) | 144 (38,92 %) | 1,08961 | 0,23527 | 25,68 % | 25,68 % |
| Süper Lig | 295 | M1 | 2,78951 | 42 (14,24 %) | 105 (35,59 %) | 161 (54,58 %) | 0,97208 | 0,18684 | 24,92 % | 29,15 % |
| Süper Lig | 295 | Núcleo H1 | 2,82290 | 41 (13,90 %) | 91 (30,85 %) | 151 (51,19 %) | 0,99953 | 0,19339 | 22,08 % | 29,15 % |
| Süper Lig | 295 | Núcleo H2 | 2,82552 | 42 (14,24 %) | 95 (32,20 %) | 150 (50,85 %) | 1,00274 | 0,19448 | 22,16 % | 29,15 % |
| Süper Lig | 295 | Frecuencias | 2,93729 | 42 (14,24 %) | 97 (32,88 %) | 124 (42,03 %) | 1,08537 | 0,22470 | 25,68 % | 29,15 % |

#### Diferencias por liga frente a Núcleo H1 con IC 95 %

| Liga | LL marcador | Top 3 (pp) | 1X2 (pp) |
| --- | ---: | ---: | ---: |
| Bundesliga | −0,02575 [−0,04959 a −0,00232] | 0,67 [−2,65 a 3,99] | 0,00 [−2,88 a 3,08] |
| Bélgica | −0,01706 [−0,03994 a 0,00576] | −1,03 [−5,10 a 3,04] | 0,69 [−2,45 a 3,96] |
| Eredivisie | −0,00528 [−0,02411 a 0,01426] | −0,35 [−4,05 a 3,39] | 1,42 [−1,53 a 4,36] |
| LaLiga | −0,01914 [−0,03721 a −0,00154] | 1,90 [−1,12 a 5,15] | 2,17 [0,00 a 4,24] |
| Ligue 1 | −0,03279 [−0,05869 a −0,00781] | 3,70 [0,00 a 7,51] | 2,69 [−0,33 a 5,83] |
| Premier League | −0,01656 [−0,03681 a 0,00381] | 0,54 [−2,95 a 3,89] | 1,36 [−0,76 a 3,32] |
| Primeira Liga | −0,00484 [−0,02703 a 0,01688] | −1,05 [−4,87 a 2,85] | 0,00 [−2,14 a 2,13] |
| Serie A | −0,02504 [−0,04579 a −0,00433] | 2,16 [−1,14 a 5,54] | 1,35 [−0,54 a 3,29] |
| Süper Lig | −0,03339 [−0,05683 a −0,01087] | 4,75 [1,35 a 8,28] | 3,39 [0,97 a 6,13] |

### Comparación descriptiva de 2026/27

1222 encuentros de 80 fechas.

| Modelo | LL marcador ↓ | Top 1 ↑ | Top 3 ↑ | 1X2 ↑ | LL 1X2 ↓ | RPS ↓ |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| M1 | 3,05340 | 125 (10,23 %) | 366 (29,95 %) | 667 (54,58 %) | 0,95686 | 0,19694 |
| V2 activa | 3,08354 | 117 (9,57 %) | 342 (27,99 %) | 674 (55,16 %) | 0,96417 | 0,19836 |

#### Estimaciones e IC 95 %

| Métrica | M1 | V2 activa |
| --- | ---: | ---: |
| LL marcador | 3,05340 [3,00306 a 3,10557] | 3,08354 [3,03136 a 3,13767] |
| Top 1 | 10,23 [8,90 a 11,63] | 9,57 [8,20 a 10,96] |
| Top 3 | 29,95 [27,62 a 32,39] | 27,99 [25,62 a 30,30] |
| 1X2 | 54,58 [51,35 a 58,13] | 55,16 [51,71 a 58,64] |
| LL 1X2 | 0,95686 [0,92652 a 0,98578] | 0,96417 [0,93020 a 0,99615] |
| RPS | 0,19694 [0,18940 a 0,20417] | 0,19836 [0,19078 a 0,20563] |

#### Diferencias emparejadas e IC 95 %

| Métrica | M1 − V2 activa |
| --- | ---: |
| LL marcador | −0,03015 [−0,04185 a −0,01832] |
| Top 1 | 0,65 [−0,47 a 1,77] |
| Top 3 | 1,96 [0,24 a 3,77] |
| 1X2 | −0,57 [−2,02 a 0,85] |
| LL 1X2 | −0,00731 [−0,01624 a 0,00188] |
| RPS | −0,00143 [−0,00398 a 0,00127] |

#### Calibración de empates

| Modelo | Prevista (%) | Observada (%) | Brecha (pp) |
| --- | ---: | ---: | ---: |
| M1 | 23,53 [23,20 a 23,84] | 22,83 [20,45 a 25,11] | 0,69 [−1,53 a 3,06] |
| V2 activa | 20,71 [20,43 a 20,99] | 22,83 [20,45 a 25,11] | −2,12 [−4,34 a 0,23] |

| Modelo | Tramo de probabilidad | N | Empates | Prevista | Observada |
| --- | ---: | ---: | ---: | ---: | ---: |
| M1 | 0 a <10 % | 8 | 1 | 8,27 % | 12,50 % |
| M1 | 10 a <20 % | 221 | 30 | 16,32 % | 13,57 % |
| M1 | 20 a <30 % | 969 | 242 | 25,11 % | 24,97 % |
| M1 | 30 a <40 % | 24 | 6 | 30,89 % | 25,00 % |
| V2 activa | 0 a <10 % | 23 | 4 | 7,68 % | 17,39 % |
| V2 activa | 10 a <20 % | 393 | 63 | 16,84 % | 16,03 % |
| V2 activa | 20 a <30 % | 806 | 212 | 22,97 % | 26,30 % |

#### Resultados por liga

| Liga | N | Modelo | LL marcador ↓ | Top 1 ↑ | Top 3 ↑ | 1X2 ↑ | LL 1X2 ↓ | RPS ↓ | X prevista | X real |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Bundesliga | 117 | M1 | 3,26696 | 9 (7,69 %) | 32 (27,35 %) | 65 (55,56 %) | 0,97250 | 0,20411 | 21,52 % | 21,37 % |
| Bundesliga | 117 | V2 activa | 3,31195 | 11 (9,40 %) | 30 (25,64 %) | 66 (56,41 %) | 0,98602 | 0,20652 | 18,66 % | 21,37 % |
| Bélgica | 126 | M1 | 3,15025 | 5 (3,97 %) | 25 (19,84 %) | 74 (58,73 %) | 0,94260 | 0,19239 | 24,09 % | 22,22 % |
| Bélgica | 126 | V2 activa | 3,16172 | 7 (5,56 %) | 25 (19,84 %) | 73 (57,94 %) | 0,94035 | 0,19183 | 21,17 % | 22,22 % |
| Eredivisie | 141 | M1 | 3,29832 | 13 (9,22 %) | 26 (18,44 %) | 73 (51,77 %) | 1,00735 | 0,20336 | 20,95 % | 26,24 % |
| Eredivisie | 141 | V2 activa | 3,32922 | 11 (7,80 %) | 27 (19,15 %) | 76 (53,90 %) | 1,01717 | 0,20227 | 17,98 % | 26,24 % |
| LaLiga | 161 | M1 | 2,96827 | 25 (15,53 %) | 64 (39,75 %) | 89 (55,28 %) | 0,92487 | 0,18371 | 23,76 % | 25,47 % |
| LaLiga | 161 | V2 activa | 3,02399 | 23 (14,29 %) | 55 (34,16 %) | 89 (55,28 %) | 0,95266 | 0,18983 | 20,90 % | 25,47 % |
| Ligue 1 | 117 | M1 | 2,94977 | 13 (11,11 %) | 39 (33,33 %) | 61 (52,14 %) | 0,98123 | 0,21513 | 24,18 % | 18,80 % |
| Ligue 1 | 117 | V2 activa | 2,95952 | 12 (10,26 %) | 40 (34,19 %) | 62 (52,99 %) | 0,98038 | 0,21705 | 21,30 % | 18,80 % |
| Premier League | 150 | M1 | 2,98134 | 20 (13,33 %) | 50 (33,33 %) | 70 (46,67 %) | 1,03532 | 0,20512 | 24,24 % | 30,67 % |
| Premier League | 150 | V2 activa | 2,97790 | 18 (12,00 %) | 45 (30,00 %) | 71 (47,33 %) | 1,03209 | 0,20135 | 21,79 % | 30,67 % |
| Primeira Liga | 125 | M1 | 2,83551 | 16 (12,80 %) | 41 (32,80 %) | 68 (54,40 %) | 0,89388 | 0,18083 | 24,35 % | 21,60 % |
| Primeira Liga | 125 | V2 activa | 2,88017 | 13 (10,40 %) | 44 (35,20 %) | 72 (57,60 %) | 0,90299 | 0,18322 | 21,36 % | 21,60 % |
| Serie A | 150 | M1 | 3,03241 | 16 (10,67 %) | 45 (30,00 %) | 88 (58,67 %) | 0,94038 | 0,19624 | 24,26 % | 20,00 % |
| Serie A | 150 | V2 activa | 3,05794 | 15 (10,00 %) | 43 (28,67 %) | 85 (56,67 %) | 0,93786 | 0,19608 | 21,63 % | 20,00 % |
| Süper Lig | 135 | M1 | 3,01857 | 8 (5,93 %) | 44 (32,59 %) | 79 (58,52 %) | 0,91040 | 0,19484 | 24,21 % | 17,04 % |
| Süper Lig | 135 | V2 activa | 3,06867 | 7 (5,19 %) | 33 (24,44 %) | 80 (59,26 %) | 0,92223 | 0,20052 | 21,35 % | 17,04 % |

#### Diferencias por liga frente a V2 activa con IC 95 %

| Liga | LL marcador | Top 3 (pp) | 1X2 (pp) |
| --- | ---: | ---: | ---: |
| Bundesliga | −0,04499 [−0,07504 a −0,01589] | 1,71 [−4,24 a 7,27] | −0,85 [−5,69 a 3,10] |
| Bélgica | −0,01146 [−0,04898 a 0,02634] | 0,00 [−5,45 a 5,36] | 0,79 [−3,97 a 5,43] |
| Eredivisie | −0,03090 [−0,06946 a 0,00458] | −0,71 [−4,93 a 3,43] | −2,13 [−6,77 a 2,17] |
| LaLiga | −0,05572 [−0,09021 a −0,01961] | 5,59 [1,29 a 10,06] | 0,00 [−2,52 a 2,45] |
| Ligue 1 | −0,00976 [−0,03879 a 0,01998] | −0,85 [−7,21 a 4,80] | −0,85 [−5,26 a 3,64] |
| Premier League | 0,00343 [−0,02587 a 0,03359] | 3,33 [−1,48 a 8,15] | −0,67 [−3,77 a 2,17] |
| Primeira Liga | −0,04466 [−0,08847 a −0,00960] | −2,40 [−6,98 a 2,38] | −3,20 [−7,21 a 0,00] |
| Serie A | −0,02553 [−0,06718 a 0,01289] | 1,33 [−5,23 a 7,64] | 2,00 [−1,27 a 5,76] |
| Süper Lig | −0,05010 [−0,08577 a −0,01319] | 8,15 [2,80 a 13,93] | −0,74 [−6,19 a 4,38] |

## Sensibilidad sin residuos superiores a 0,03

### Filtro histórico de 2025/26

2857 encuentros de 195 fechas.

| Modelo | LL marcador ↓ | Top 1 ↑ | Top 3 ↑ | 1X2 ↑ | LL 1X2 ↓ | RPS ↓ |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| M1 | 2,86987 | 374 (13,09 %) | 979 (34,27 %) | 1521 (53,24 %) | 0,97555 | 0,19578 |
| Núcleo H1 | 2,89000 | 369 (12,92 %) | 942 (32,97 %) | 1479 (51,77 %) | 0,99317 | 0,20004 |
| Núcleo H2 | 2,88957 | 379 (13,27 %) | 936 (32,76 %) | 1476 (51,66 %) | 0,99257 | 0,19970 |
| Frecuencias | 3,04509 | 334 (11,69 %) | 849 (29,72 %) | 1232 (43,12 %) | 1,07566 | 0,22955 |

#### Estimaciones e IC 95 %

| Métrica | M1 | Núcleo H1 | Núcleo H2 | Frecuencias |
| --- | ---: | ---: | ---: | ---: |
| LL marcador | 2,86987 [2,83900 a 2,90127] | 2,89000 [2,85835 a 2,92257] | 2,88957 [2,85838 a 2,92135] | 3,04509 [2,99554 a 3,10158] |
| Top 1 | 13,09 [11,82 a 14,38] | 12,92 [11,55 a 14,36] | 13,27 [11,95 a 14,67] | 11,69 [10,53 a 12,92] |
| Top 3 | 34,27 [32,59 a 35,94] | 32,97 [31,23 a 34,74] | 32,76 [31,01 a 34,53] | 29,72 [28,21 a 31,30] |
| 1X2 | 53,24 [51,26 a 55,18] | 51,77 [49,90 a 53,61] | 51,66 [49,71 a 53,58] | 43,12 [41,30 a 44,89] |
| LL 1X2 | 0,97555 [0,95850 a 0,99268] | 0,99317 [0,97384 a 1,01267] | 0,99257 [0,97434 a 1,01123] | 1,07566 [1,06783 a 1,08404] |
| RPS | 0,19578 [0,19107 a 0,20048] | 0,20004 [0,19488 a 0,20528] | 0,19970 [0,19482 a 0,20466] | 0,22955 [0,22659 a 0,23236] |

#### Diferencias emparejadas e IC 95 %

| Métrica | M1 − Núcleo H1 | M1 − Núcleo H2 | M1 − Frecuencias |
| --- | ---: | ---: | ---: |
| LL marcador | −0,02013 [−0,02770 a −0,01259] | −0,01970 [−0,02672 a −0,01271] | −0,17522 [−0,21453 a −0,14225] |
| Top 1 | 0,18 [−0,86 a 1,21] | −0,18 [−1,11 a 0,75] | 1,40 [0,53 a 2,24] |
| Top 3 | 1,30 [0,00 a 2,55] | 1,51 [0,31 a 2,67] | 4,55 [2,97 a 6,16] |
| 1X2 | 1,47 [0,64 a 2,35] | 1,58 [0,70 a 2,43] | 10,12 [8,36 a 11,85] |
| LL 1X2 | −0,01762 [−0,02359 a −0,01180] | −0,01701 [−0,02218 a −0,01206] | −0,10011 [−0,11397 a −0,08633] |
| RPS | −0,00426 [−0,00610 a −0,00248] | −0,00392 [−0,00544 a −0,00242] | −0,03377 [−0,03843 a −0,02914] |

#### Calibración de empates

| Modelo | Prevista (%) | Observada (%) | Brecha (pp) |
| --- | ---: | ---: | ---: |
| M1 | 24,75 [24,57 a 24,93] | 25,90 [24,28 a 27,63] | −1,15 [−2,85 a 0,46] |
| Núcleo H1 | 21,71 [21,53 a 21,89] | 25,90 [24,28 a 27,63] | −4,19 [−5,90 a −2,58] |
| Núcleo H2 | 21,84 [21,68 a 21,99] | 25,90 [24,28 a 27,63] | −4,06 [−5,77 a −2,45] |
| Frecuencias | 25,68 [25,68 a 25,68] | 25,90 [24,28 a 27,63] | −0,23 [−1,95 a 1,40] |

| Modelo | Tramo de probabilidad | N | Empates | Prevista | Observada |
| --- | ---: | ---: | ---: | ---: | ---: |
| M1 | 0 a <10 % | 13 | 1 | 9,42 % | 7,69 % |
| M1 | 10 a <20 % | 384 | 62 | 16,80 % | 16,15 % |
| M1 | 20 a <30 % | 2311 | 627 | 25,76 % | 27,13 % |
| M1 | 30 a <40 % | 149 | 50 | 30,95 % | 33,56 % |
| Núcleo H1 | 0 a <10 % | 56 | 5 | 8,15 % | 8,93 % |
| Núcleo H1 | 10 a <20 % | 718 | 145 | 16,81 % | 20,19 % |
| Núcleo H1 | 20 a <30 % | 2057 | 585 | 23,68 % | 28,44 % |
| Núcleo H1 | 30 a <40 % | 26 | 5 | 30,65 % | 19,23 % |
| Núcleo H2 | 0 a <10 % | 34 | 4 | 8,10 % | 11,76 % |
| Núcleo H2 | 10 a <20 % | 642 | 125 | 16,93 % | 19,47 % |
| Núcleo H2 | 20 a <30 % | 2180 | 610 | 23,49 % | 27,98 % |
| Núcleo H2 | 30 a <40 % | 1 | 1 | 30,88 % | 100,00 % |
| Frecuencias | 20 a <30 % | 2857 | 740 | 25,68 % | 25,90 % |

#### Resultados por liga

| Liga | N | Modelo | LL marcador ↓ | Top 1 ↑ | Top 3 ↑ | 1X2 ↑ | LL 1X2 ↓ | RPS ↓ | X prevista | X real |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Bundesliga | 297 | M1 | 3,02434 | 33 (11,11 %) | 85 (28,62 %) | 165 (55,56 %) | 0,94724 | 0,18816 | 23,45 % | 24,58 % |
| Bundesliga | 297 | Núcleo H1 | 3,05010 | 26 (8,75 %) | 83 (27,95 %) | 165 (55,56 %) | 0,96431 | 0,19104 | 19,98 % | 24,58 % |
| Bundesliga | 297 | Núcleo H2 | 3,05312 | 29 (9,76 %) | 78 (26,26 %) | 166 (55,89 %) | 0,96688 | 0,19183 | 20,08 % | 24,58 % |
| Bundesliga | 297 | Frecuencias | 3,30888 | 34 (11,45 %) | 81 (27,27 %) | 131 (44,11 %) | 1,06985 | 0,23084 | 25,68 % | 24,58 % |
| Bélgica | 291 | M1 | 2,89764 | 40 (13,75 %) | 96 (32,99 %) | 140 (48,11 %) | 1,00772 | 0,21251 | 25,21 % | 23,37 % |
| Bélgica | 291 | Núcleo H1 | 2,91470 | 34 (11,68 %) | 99 (34,02 %) | 138 (47,42 %) | 1,02401 | 0,21859 | 22,47 % | 23,37 % |
| Bélgica | 291 | Núcleo H2 | 2,90519 | 43 (14,78 %) | 102 (35,05 %) | 141 (48,45 %) | 1,01587 | 0,21570 | 22,70 % | 23,37 % |
| Bélgica | 291 | Frecuencias | 3,16454 | 34 (11,68 %) | 89 (30,58 %) | 120 (41,24 %) | 1,07744 | 0,23676 | 25,68 % | 23,37 % |
| Eredivisie | 282 | M1 | 2,99532 | 41 (14,54 %) | 96 (34,04 %) | 149 (52,84 %) | 0,98766 | 0,19684 | 22,73 % | 26,60 % |
| Eredivisie | 282 | Núcleo H1 | 3,00060 | 36 (12,77 %) | 97 (34,40 %) | 145 (51,42 %) | 1,00377 | 0,19926 | 19,05 % | 26,60 % |
| Eredivisie | 282 | Núcleo H2 | 2,99952 | 39 (13,83 %) | 96 (34,04 %) | 147 (52,13 %) | 1,00033 | 0,19809 | 19,27 % | 26,60 % |
| Eredivisie | 282 | Frecuencias | 3,20719 | 32 (11,35 %) | 79 (28,01 %) | 123 (43,62 %) | 1,07525 | 0,22760 | 25,68 % | 26,60 % |
| LaLiga | 369 | M1 | 2,75926 | 59 (15,99 %) | 150 (40,65 %) | 201 (54,47 %) | 0,96650 | 0,19600 | 25,92 % | 24,66 % |
| LaLiga | 369 | Núcleo H1 | 2,77840 | 68 (18,43 %) | 143 (38,75 %) | 193 (52,30 %) | 0,97591 | 0,19877 | 23,04 % | 24,66 % |
| LaLiga | 369 | Núcleo H2 | 2,77828 | 70 (18,97 %) | 143 (38,75 %) | 192 (52,03 %) | 0,97696 | 0,19895 | 22,97 % | 24,66 % |
| LaLiga | 369 | Frecuencias | 2,89158 | 56 (15,18 %) | 139 (37,67 %) | 180 (48,78 %) | 1,05403 | 0,22480 | 25,68 % | 24,66 % |
| Ligue 1 | 297 | M1 | 3,01861 | 31 (10,44 %) | 96 (32,32 %) | 161 (54,21 %) | 0,97374 | 0,19874 | 24,34 % | 24,92 % |
| Ligue 1 | 297 | Núcleo H1 | 3,05140 | 35 (11,78 %) | 85 (28,62 %) | 153 (51,52 %) | 1,00097 | 0,20587 | 21,19 % | 24,92 % |
| Ligue 1 | 297 | Núcleo H2 | 3,04895 | 33 (11,11 %) | 85 (28,62 %) | 155 (52,19 %) | 0,99884 | 0,20528 | 21,60 % | 24,92 % |
| Ligue 1 | 297 | Frecuencias | 3,13125 | 29 (9,76 %) | 83 (27,95 %) | 137 (46,13 %) | 1,06357 | 0,22765 | 25,68 % | 24,92 % |
| Premier League | 369 | M1 | 2,86585 | 47 (12,74 %) | 119 (32,25 %) | 182 (49,32 %) | 1,01652 | 0,20660 | 24,51 % | 27,10 % |
| Premier League | 369 | Núcleo H1 | 2,88241 | 45 (12,20 %) | 117 (31,71 %) | 177 (47,97 %) | 1,03218 | 0,20999 | 21,42 % | 27,10 % |
| Premier League | 369 | Núcleo H2 | 2,87743 | 47 (12,74 %) | 120 (32,52 %) | 177 (47,97 %) | 1,03060 | 0,20906 | 21,43 % | 27,10 % |
| Premier League | 369 | Frecuencias | 2,95169 | 45 (12,20 %) | 103 (27,91 %) | 157 (42,55 %) | 1,07983 | 0,22798 | 25,68 % | 27,10 % |
| Primeira Liga | 287 | M1 | 2,79581 | 38 (13,24 %) | 96 (33,45 %) | 162 (56,45 %) | 0,92129 | 0,17657 | 24,80 % | 27,18 % |
| Primeira Liga | 287 | Núcleo H1 | 2,80065 | 36 (12,54 %) | 99 (34,49 %) | 162 (56,45 %) | 0,93583 | 0,17878 | 21,70 % | 27,18 % |
| Primeira Liga | 287 | Núcleo H2 | 2,80964 | 33 (11,50 %) | 96 (33,45 %) | 158 (55,05 %) | 0,94041 | 0,17981 | 21,82 % | 27,18 % |
| Primeira Liga | 287 | Frecuencias | 3,00106 | 28 (9,76 %) | 71 (24,74 %) | 116 (40,42 %) | 1,08726 | 0,23051 | 25,68 % | 27,18 % |
| Serie A | 370 | M1 | 2,74483 | 43 (11,62 %) | 136 (36,76 %) | 200 (54,05 %) | 0,97825 | 0,19654 | 26,23 % | 25,68 % |
| Serie A | 370 | Núcleo H1 | 2,76987 | 48 (12,97 %) | 128 (34,59 %) | 195 (52,70 %) | 0,99545 | 0,20174 | 23,61 % | 25,68 % |
| Serie A | 370 | Núcleo H2 | 2,77045 | 43 (11,62 %) | 121 (32,70 %) | 190 (51,35 %) | 0,99390 | 0,20117 | 23,75 % | 25,68 % |
| Serie A | 370 | Frecuencias | 2,91304 | 34 (9,19 %) | 107 (28,92 %) | 144 (38,92 %) | 1,08961 | 0,23527 | 25,68 % | 25,68 % |
| Süper Lig | 295 | M1 | 2,78951 | 42 (14,24 %) | 105 (35,59 %) | 161 (54,58 %) | 0,97208 | 0,18684 | 24,92 % | 29,15 % |
| Süper Lig | 295 | Núcleo H1 | 2,82290 | 41 (13,90 %) | 91 (30,85 %) | 151 (51,19 %) | 0,99953 | 0,19339 | 22,08 % | 29,15 % |
| Süper Lig | 295 | Núcleo H2 | 2,82552 | 42 (14,24 %) | 95 (32,20 %) | 150 (50,85 %) | 1,00274 | 0,19448 | 22,16 % | 29,15 % |
| Süper Lig | 295 | Frecuencias | 2,93729 | 42 (14,24 %) | 97 (32,88 %) | 124 (42,03 %) | 1,08537 | 0,22470 | 25,68 % | 29,15 % |

#### Diferencias por liga frente a Núcleo H1 con IC 95 %

| Liga | LL marcador | Top 3 (pp) | 1X2 (pp) |
| --- | ---: | ---: | ---: |
| Bundesliga | −0,02575 [−0,04959 a −0,00232] | 0,67 [−2,65 a 3,99] | 0,00 [−2,88 a 3,08] |
| Bélgica | −0,01706 [−0,03994 a 0,00576] | −1,03 [−5,10 a 3,04] | 0,69 [−2,45 a 3,96] |
| Eredivisie | −0,00528 [−0,02411 a 0,01426] | −0,35 [−4,05 a 3,39] | 1,42 [−1,53 a 4,36] |
| LaLiga | −0,01914 [−0,03721 a −0,00154] | 1,90 [−1,12 a 5,15] | 2,17 [0,00 a 4,24] |
| Ligue 1 | −0,03279 [−0,05869 a −0,00781] | 3,70 [0,00 a 7,51] | 2,69 [−0,33 a 5,83] |
| Premier League | −0,01656 [−0,03681 a 0,00381] | 0,54 [−2,95 a 3,89] | 1,36 [−0,76 a 3,32] |
| Primeira Liga | −0,00484 [−0,02703 a 0,01688] | −1,05 [−4,87 a 2,85] | 0,00 [−2,14 a 2,13] |
| Serie A | −0,02504 [−0,04579 a −0,00433] | 2,16 [−1,14 a 5,54] | 1,35 [−0,54 a 3,29] |
| Süper Lig | −0,03339 [−0,05683 a −0,01087] | 4,75 [1,35 a 8,28] | 3,39 [0,97 a 6,13] |

### Comparación descriptiva de 2026/27

1222 encuentros de 80 fechas.

| Modelo | LL marcador ↓ | Top 1 ↑ | Top 3 ↑ | 1X2 ↑ | LL 1X2 ↓ | RPS ↓ |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| M1 | 3,05340 | 125 (10,23 %) | 366 (29,95 %) | 667 (54,58 %) | 0,95686 | 0,19694 |
| V2 activa | 3,08354 | 117 (9,57 %) | 342 (27,99 %) | 674 (55,16 %) | 0,96417 | 0,19836 |

#### Estimaciones e IC 95 %

| Métrica | M1 | V2 activa |
| --- | ---: | ---: |
| LL marcador | 3,05340 [3,00306 a 3,10557] | 3,08354 [3,03136 a 3,13767] |
| Top 1 | 10,23 [8,90 a 11,63] | 9,57 [8,20 a 10,96] |
| Top 3 | 29,95 [27,62 a 32,39] | 27,99 [25,62 a 30,30] |
| 1X2 | 54,58 [51,35 a 58,13] | 55,16 [51,71 a 58,64] |
| LL 1X2 | 0,95686 [0,92652 a 0,98578] | 0,96417 [0,93020 a 0,99615] |
| RPS | 0,19694 [0,18940 a 0,20417] | 0,19836 [0,19078 a 0,20563] |

#### Diferencias emparejadas e IC 95 %

| Métrica | M1 − V2 activa |
| --- | ---: |
| LL marcador | −0,03015 [−0,04185 a −0,01832] |
| Top 1 | 0,65 [−0,47 a 1,77] |
| Top 3 | 1,96 [0,24 a 3,77] |
| 1X2 | −0,57 [−2,02 a 0,85] |
| LL 1X2 | −0,00731 [−0,01624 a 0,00188] |
| RPS | −0,00143 [−0,00398 a 0,00127] |

#### Calibración de empates

| Modelo | Prevista (%) | Observada (%) | Brecha (pp) |
| --- | ---: | ---: | ---: |
| M1 | 23,53 [23,20 a 23,84] | 22,83 [20,45 a 25,11] | 0,69 [−1,53 a 3,06] |
| V2 activa | 20,71 [20,43 a 20,99] | 22,83 [20,45 a 25,11] | −2,12 [−4,34 a 0,23] |

| Modelo | Tramo de probabilidad | N | Empates | Prevista | Observada |
| --- | ---: | ---: | ---: | ---: | ---: |
| M1 | 0 a <10 % | 8 | 1 | 8,27 % | 12,50 % |
| M1 | 10 a <20 % | 221 | 30 | 16,32 % | 13,57 % |
| M1 | 20 a <30 % | 969 | 242 | 25,11 % | 24,97 % |
| M1 | 30 a <40 % | 24 | 6 | 30,89 % | 25,00 % |
| V2 activa | 0 a <10 % | 23 | 4 | 7,68 % | 17,39 % |
| V2 activa | 10 a <20 % | 393 | 63 | 16,84 % | 16,03 % |
| V2 activa | 20 a <30 % | 806 | 212 | 22,97 % | 26,30 % |

#### Resultados por liga

| Liga | N | Modelo | LL marcador ↓ | Top 1 ↑ | Top 3 ↑ | 1X2 ↑ | LL 1X2 ↓ | RPS ↓ | X prevista | X real |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Bundesliga | 117 | M1 | 3,26696 | 9 (7,69 %) | 32 (27,35 %) | 65 (55,56 %) | 0,97250 | 0,20411 | 21,52 % | 21,37 % |
| Bundesliga | 117 | V2 activa | 3,31195 | 11 (9,40 %) | 30 (25,64 %) | 66 (56,41 %) | 0,98602 | 0,20652 | 18,66 % | 21,37 % |
| Bélgica | 126 | M1 | 3,15025 | 5 (3,97 %) | 25 (19,84 %) | 74 (58,73 %) | 0,94260 | 0,19239 | 24,09 % | 22,22 % |
| Bélgica | 126 | V2 activa | 3,16172 | 7 (5,56 %) | 25 (19,84 %) | 73 (57,94 %) | 0,94035 | 0,19183 | 21,17 % | 22,22 % |
| Eredivisie | 141 | M1 | 3,29832 | 13 (9,22 %) | 26 (18,44 %) | 73 (51,77 %) | 1,00735 | 0,20336 | 20,95 % | 26,24 % |
| Eredivisie | 141 | V2 activa | 3,32922 | 11 (7,80 %) | 27 (19,15 %) | 76 (53,90 %) | 1,01717 | 0,20227 | 17,98 % | 26,24 % |
| LaLiga | 161 | M1 | 2,96827 | 25 (15,53 %) | 64 (39,75 %) | 89 (55,28 %) | 0,92487 | 0,18371 | 23,76 % | 25,47 % |
| LaLiga | 161 | V2 activa | 3,02399 | 23 (14,29 %) | 55 (34,16 %) | 89 (55,28 %) | 0,95266 | 0,18983 | 20,90 % | 25,47 % |
| Ligue 1 | 117 | M1 | 2,94977 | 13 (11,11 %) | 39 (33,33 %) | 61 (52,14 %) | 0,98123 | 0,21513 | 24,18 % | 18,80 % |
| Ligue 1 | 117 | V2 activa | 2,95952 | 12 (10,26 %) | 40 (34,19 %) | 62 (52,99 %) | 0,98038 | 0,21705 | 21,30 % | 18,80 % |
| Premier League | 150 | M1 | 2,98134 | 20 (13,33 %) | 50 (33,33 %) | 70 (46,67 %) | 1,03532 | 0,20512 | 24,24 % | 30,67 % |
| Premier League | 150 | V2 activa | 2,97790 | 18 (12,00 %) | 45 (30,00 %) | 71 (47,33 %) | 1,03209 | 0,20135 | 21,79 % | 30,67 % |
| Primeira Liga | 125 | M1 | 2,83551 | 16 (12,80 %) | 41 (32,80 %) | 68 (54,40 %) | 0,89388 | 0,18083 | 24,35 % | 21,60 % |
| Primeira Liga | 125 | V2 activa | 2,88017 | 13 (10,40 %) | 44 (35,20 %) | 72 (57,60 %) | 0,90299 | 0,18322 | 21,36 % | 21,60 % |
| Serie A | 150 | M1 | 3,03241 | 16 (10,67 %) | 45 (30,00 %) | 88 (58,67 %) | 0,94038 | 0,19624 | 24,26 % | 20,00 % |
| Serie A | 150 | V2 activa | 3,05794 | 15 (10,00 %) | 43 (28,67 %) | 85 (56,67 %) | 0,93786 | 0,19608 | 21,63 % | 20,00 % |
| Süper Lig | 135 | M1 | 3,01857 | 8 (5,93 %) | 44 (32,59 %) | 79 (58,52 %) | 0,91040 | 0,19484 | 24,21 % | 17,04 % |
| Süper Lig | 135 | V2 activa | 3,06867 | 7 (5,19 %) | 33 (24,44 %) | 80 (59,26 %) | 0,92223 | 0,20052 | 21,35 % | 17,04 % |

#### Diferencias por liga frente a V2 activa con IC 95 %

| Liga | LL marcador | Top 3 (pp) | 1X2 (pp) |
| --- | ---: | ---: | ---: |
| Bundesliga | −0,04499 [−0,07504 a −0,01589] | 1,71 [−4,24 a 7,27] | −0,85 [−5,69 a 3,10] |
| Bélgica | −0,01146 [−0,04898 a 0,02634] | 0,00 [−5,45 a 5,36] | 0,79 [−3,97 a 5,43] |
| Eredivisie | −0,03090 [−0,06946 a 0,00458] | −0,71 [−4,93 a 3,43] | −2,13 [−6,77 a 2,17] |
| LaLiga | −0,05572 [−0,09021 a −0,01961] | 5,59 [1,29 a 10,06] | 0,00 [−2,52 a 2,45] |
| Ligue 1 | −0,00976 [−0,03879 a 0,01998] | −0,85 [−7,21 a 4,80] | −0,85 [−5,26 a 3,64] |
| Premier League | 0,00343 [−0,02587 a 0,03359] | 3,33 [−1,48 a 8,15] | −0,67 [−3,77 a 2,17] |
| Primeira Liga | −0,04466 [−0,08847 a −0,00960] | −2,40 [−6,98 a 2,38] | −3,20 [−7,21 a 0,00] |
| Serie A | −0,02553 [−0,06718 a 0,01289] | 1,33 [−5,23 a 7,64] | 2,00 [−1,27 a 5,76] |
| Süper Lig | −0,05010 [−0,08577 a −0,01319] | 8,15 [2,80 a 13,93] | −0,74 [−6,19 a 4,38] |

## Controles y limitaciones

Las 19 pruebas pasaron, incluidas las nueve de preparación. Se comprobó la equivalencia con la función original en 84 casos sintéticos, las huellas de datos, la coherencia de fechas, la conservación de pares y los bloqueos de ejecución. Ver [pruebas.txt](pruebas.txt) y [REPRODUCIR.md](REPRODUCIR.md).

No hubo cambios en el criterio registrado. El archivo visual app.js difiere del manifiesto antiguo de mercado_2627. No se usa para calcular ninguna previsión. Se verificaron por separado los archivos de datos, configuración, código de cálculo y alias pertinentes. La V2 archivada coincide con sus tres marcadores publicados. La falta de tiempos de captura y la reutilización retrospectiva del historial siguen siendo limitaciones. No se ha iniciado la fase 2.
