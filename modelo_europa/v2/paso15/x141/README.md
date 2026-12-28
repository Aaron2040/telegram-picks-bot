# X14.1 | Presión y organización colectiva

**Resultado del 28 de diciembre de 2026. Se descarta el cambio.** El conjunto principal ganó un acierto frente a X14 en 21 partidos recientes, pero el error medio aumentó. X13-C1 mantuvo un acierto de ventaja. En la muestra histórica, X14.1 perdió dos aciertos frente a X14. No se propone activar la ampliación.

[Protocolo](PROTOCOLO.md) registrado en `606fba8`, [congelación](congelado.json) en `7e211b2` y [cierre](cierre.json) a las 21:13:16 UTC. Los modelos originales, la aplicación, las tareas y los sellos permanecen intactos. Solo se evaluaron las seis cantidades por equipo. X14.1 conserva el 1X2 y el marcador de V2.

## 21 partidos recientes, del 26 al 28 de diciembre

Las celdas muestran aciertos y error absoluto medio (MAE) antes de redondear. Se cuentan 42 cantidades por fila y 126 para el conjunto de las primeras tres filas. Los aciertos son coincidencias exactas por equipo, redondeando las mitades hacia arriba. El conjunto exige los tres campos de ambos equipos.

| Objetivo | V2 | X13-C1 | X14 | X14.1 |
|---|---:|---:|---:|---:|
| Faltas | 5 / 2,574 | 6 / 2,433 | 6 / 2,419 | 6 / 2,427 |
| Fueras de juego | 8 / 1,294 | 8 / 1,287 | 6 / 1,290 | 7 / 1,295 |
| Paradas | 6 / 1,297 | 9 / 1,301 | 9 / 1,310 | 9 / 1,313 |
| **Tres principales** | **19 / 1,7214** | **23 / 1,6734** | **21 / 1,6732** | **22 / 1,6784** |
| Remates | 2 / 4,003 | 2 / 4,003 | 3 / 4,042 | 3 / 4,044 |
| Al arco | 5 / 1,773 | 5 / 1,773 | 7 / 1,783 | 7 / 1,780 |
| Córners | 13 / 1,827 | 13 / 1,827 | 10 / 2,036 | 9 / 2,033 |
| **Aciertos de las seis sobre 252** | **39** | **43** | **41** | **41** |

Misma muestra de X14. Inglaterra aporta 10 partidos, Bélgica 9 y Portugal 2. V2 cuenta con sello real. X13-C1 se reconstruyó con su paquete congelado. X14 y X14.1 son retrospectivos. Los coeficientes de los seis modelos X14 reprodujeron los pronósticos originales con tolerancia de 10⁻¹². No se alteraron esas referencias.

| X14.1 menos referencia | Diferencia MAE principal | IC 95 % por fechas |
|---|---:|---:|
| Frente a V2 | −0,04296 | −0,62131 a +0,00162 |
| Frente a X13-C1 | +0,00500 | −0,12042 a +0,01608 |
| Frente a X14 | +0,00525 | −0,01885 a +0,00813 |

Solo hay tres fechas, una con un único partido. Los intervalos son inestables y todos los del cuadro incluyen cero. No se cumple el mínimo de 300 partidos y 20 fechas. Ningún resultado demuestra una ventaja prospectiva.

## Histórico 2025/26 ya explorado

En 2.430 partidos con las tres estadísticas completas y 196 fechas, X13 LC acertó 2.881 de 14.580 (MAE 1,817682), X14 acertó 2.917 (1,815289) y X14.1 acertó 2.915 (1,815339). La diferencia de MAE de X14.1 frente a X14 fue +0,000050 con IC 95 % de −0,000395 a +0,000495. Bajó el error en Inglaterra, Alemania, Francia y Países Bajos y subió en las otras seis ligas. X13 LC es la referencia histórica de los especialistas de X13. No existe la misma cobertura sellada de V2 para esa temporada.

| Objetivo | Partidos | Aciertos X14 → X14.1 | MAE X14 → X14.1 |
|---|---:|---:|---:|
| Faltas | 3.169 | 712 → 716 | 2,878399 → 2,878716 |
| Fueras de juego | 3.126 | 1.760 → 1.756 | 1,106209 → 1,106555 |
| Paradas | 2.444 | 1.017 → 1.013 | 1,455842 → 1,455092 |
| Remates | 3.173 | 580 → 581 | 3,684027 → 3,683864 |
| Al arco | 3.173 | 1.102 → 1.102 | 1,795109 → 1,795359 |
| Córners | 3.173 | 933 → 932 | 2,112395 → 2,112906 |

[Resumen](resumen.csv), [desglose por liga](resultados.csv) y [tamaño de ajuste](ajuste.csv). El cálculo usa 10.000 remuestreos emparejados por fecha, semilla 2627. Se incluye Bonferroni para los tres objetivos principales. Las filas por estadística admiten partidos con otros campos ausentes.

## Qué aprendió y qué quedó fuera

Se entrenaron seis especialistas LightGBM Poisson con los mismos parámetros de X14, sobre 2021/22 a 2024/25, pesos de 1 para liga, 0,5 para UEFA y 0,25 para copa nacional. Las 91 columnas de X14 se ampliaron a 135. Se usó exclusivamente historial de fechas previas y se respetó el corte de cada emisión. Las fuentes retrospectivas pueden contener correcciones con hora de publicación desconocida. Los 1.320 partidos anteriores de 2026/27 quedan fuera del ajuste y la evaluación. Sus acciones anteriores al corte alimentan los perfiles.

- Los indicadores miden ataques encadenados, entradas y faltas por cien pases rivales, cuota de centros y remates en área, primera y última línea de la formación, número de líneas, dispersión y profundidad de los tiros de juego abierto. Un pase o un remate no proporciona la trayectoria de los demás jugadores.
- [Soccer Dataset](https://huggingface.co/datasets/eatpizzanot/soccer-dataset/tree/f0cbe86bee3f28cc4b803f735a5287968741c471), compilación de API-Football y Football-Data, CC BY 4.0 declarada. Se añadió la tabla de formaciones de la misma edición. [11footy](https://github.com/fm-devlab/11footy-dataset) aporta eventos, ubicaciones de tiros y formaciones bajo CC BY-NC 4.0. El panel de X14 incluye [Open Matchday](https://github.com/oladeeayo/open-matchday) para investigación. Uso local, sin redistribuir los archivos.
- En 2021/22 a 2025/26 se enlazaron formaciones de 15.638 de 16.104 partidos de liga, 899 de 902 UEFA y 383 de 387 de copa. Las secuencias conciliadas con los totales de remates y córners cubren 4.953 de liga y 254 de UEFA. Las copas nacionales carecen de secuencias válidas en este cruce.
- En 2026/27 hubo 500 partidos de liga y 35 de UEFA con formación en las ediciones disponibles. La cobertura contemporánea adicional se concentra en las cinco ligas grandes. Solo 10 de los 21 finales recientes tienen perfiles nuevos del curso para ambos equipos, y 14 tienen formaciones previas de ambos clubes de la temporada anterior. Los huecos se conservan. [Cobertura](cobertura.csv) y [perfiles](perfiles.csv).

## Validación espacial independiente

[Hudl StatsBomb Open Data](https://www.hudl.com/blog/free-data-bayer-leverkusens-bundesliga) aportó 34 encuentros del Leverkusen en Bundesliga 2023/24. Para medir geometría se conservaron 8.631 fotogramas ante pase rival de juego abierto con diez jugadores de campo defensores visibles. Se exigen cinco o más por equipo y partido. La selección favorece situaciones en que el equipo cabe en la cámara. La altura se aproximó por el segundo jugador de campo más retrasado. El largo y ancho son distancias extremas entre jugadores de campo. Se midieron las presiones registradas en campo contrario por cien pases rivales de juego abierto.

| Señal indirecta frente a observación | Equipos-partido | Correlación de Spearman |
|---|---:|---:|
| Intensidad defensiva y presiones altas | 68 | +0,631 |
| Número de defensores y altura | 62 | −0,293 |
| Número de líneas y largo | 62 | +0,340 |
| Dispersión de tiros y ancho defensivo | 52 | +0,289 |

[Contraste auxiliar](contraste.csv). Las asociaciones son descriptivas y todos los partidos tienen un club en común. La presión y el indicador comparten parte del denominador. No permiten reconstruir con precisión la línea defensiva ni atribuir desmarques. Las posiciones se usaron para comprobar la calidad de las aproximaciones, sin extrapolarlas a otras ligas.

[SkillCorner](https://github.com/SkillCorner/opendata) ofrece diez partidos australianos. [OpenPlay](https://github.com/lmmaster/openplay) documenta eventos con coordenadas, pero el enlace de descarga del autor devolvió 404 y los eventos no aportan trayectorias continuas. Las condiciones de [Flashscore](https://www.flashscore.com/terms-of-use/) y [Sofascore](https://www.sofascore.com/terms-and-conditions) restringen la extracción masiva sin permiso. [Stats Perform](https://www.statsperform.com/faqs/stats-perform-faqs-pricing-licensing/) ofrece licencias para Opta. No se usaron accesos restringidos.

## Control

Pasaron 35 pruebas, seis nuevas para visibilidad, formaciones, secuencias por período, tasas con información faltante, fechas, jornadas, cortes, pesos y mínimos de observación. Los módulos de investigación son sb, indicadores, modelo y medir en modelo_europa.v2.paso15.x141. Pesos, observaciones individuales y archivos originales se conservan exclusivamente en el almacenamiento privado local. Se exige el entorno original de X13 y X14. La evaluación cerrada impide sobrescribir la prueba.

## Seguimiento continuo, comprobación posterior al cierre

Se analizaron por separado los dos partidos de primera división incluidos en [IDSSE de DFL y Sportec Solutions](https://huggingface.co/datasets/pysport/idsse-data), [Bassek et al., 2025](https://doi.org/10.1038/s41597-025-04505-y), CC BY 4.0. Se procesaron los XML en memoria. Los dos partidos corresponden a la jornada 34 de 2022/23. En cada segundo no solapado se tomaron seis posiciones a intervalos de 0,2 segundos, con balón en juego y jugador de campo identificado a más de cinco metros del balón en todas ellas. Se contó un desplazamiento rápido si la posición final quedaba al menos cuatro metros de la inicial. Se excluyeron porteros y jugadores sin posición declarada.

| Equipo | Segundos de jugador válidos | Con desplazamiento rápido |
|---|---:|---:|
| Colonia | 29.157 | 12,40 % |
| Bayern | 29.007 | 11,91 % |
| Bochum | 22.588 | 12,08 % |
| Leverkusen | 20.494 | 12,90 % |

[Movimiento medido](movimiento.csv). Incluye desplazamientos en fase ofensiva y defensiva. La distancia al balón no identifica por sí sola un desmarque intencional. Las cuatro observaciones proceden de una sola fecha y no hay continuidad para la evaluación. No intervinieron en la selección, entrenamiento ni comparación de X14.1.
