# X14 | ¿Cuánto añaden los perfiles tácticos al pronóstico por equipo?

**Decisión del 28 de diciembre de 2026. Mantener X14 fuera de producción.** En la muestra reciente, X13-C1 acertó dos cantidades más que X14 y su error medio fue prácticamente idéntico. En 2025/26 X14 redujo ligeramente el error conjunto, con resultados desiguales según la liga. Falta confirmación independiente.

[Protocolo previo](PROTOCOLO.md) en `6aadde9`. [Huellas congeladas](congelado.json) y medición en `5876ec3`. Corte de los finales a las 20:57:40 UTC. [Cierre](cierre.json) a las 20:59:36 UTC. Estudio local en papel. Se conservaron los pronósticos y las plazas existentes.

## Comparación actual sobre partidos idénticos

21 partidos posteriores al 22 de diciembre con V2 sellada y resultado final conciliado. Inglaterra aportó 10, Bélgica 9 y Portugal 2. Se disputaron 12 el día 26, 8 el 27 y 1 el 28. A la fecha de corte no había finales comunes con un sello previo de X13-C1. Los 21 pronósticos de X13-C1 se reconstruyeron con sus pesos congelados y el límite de datos de V2. X14 también es retrospectivo. Los resultados de los 1.320 partidos anteriores quedan fuera del ajuste y la evaluación. Sus estadísticas anteriores a cada corte pueden alimentar perfiles.

En cada celda se indica **aciertos / error absoluto medio** (MAE, en unidades de la estadística). Un acierto exige la cantidad exacta redondeada por equipo, con mitades hacia arriba. El MAE se calcula antes de redondear. Cada fila individual tiene 42 valores. El conjunto principal suma 126 y excluye las tres filas secundarias.

| Objetivo | V2 sellada | X13-C1 reconstruido | X14 |
|---|---:|---:|---:|
| Faltas | 5 / 2,5735 | 6 / 2,4329 | 6 / 2,4193 |
| Fueras de juego | 8 / 1,2939 | 8 / 1,2866 | 6 / 1,2899 |
| Paradas | 6 / 1,2968 | 9 / 1,3009 | 9 / 1,3103 |
| **Conjunto principal** | **19 / 1,7214** | **23 / 1,67345** | **21 / 1,67319** |
| Remates | 2 / 4,0029 | 2 / 4,0029 | 3 / 4,0425 |
| Al arco | 5 / 1,7728 | 5 / 1,7728 | 7 / 1,7834 |
| Córners | 13 / 1,8266 | 13 / 1,8266 | 10 / 2,0364 |

El IC 95 % de la diferencia de MAE conjunto de X14 frente a X13-C1 fue de −0,1016 a +0,0121. Frente a V2 fue de −0,6025 a −0,0023. Con tres fechas, una de ellas de un solo partido, estos intervalos son extremadamente inestables. El protocolo exige 300 pares y 20 fechas para ir más allá de una descripción. El descenso frente a V2 se concentró en faltas. En córners X14 perdió tres aciertos y aumentó el error. X13-C1 conserva V2 en los tres objetivos secundarios. X14 deja intactos 1X2, marcadores y demás mercados.

## Comparación histórica de especialistas en 2025/26

La referencia disponible es X13 LC, el conjunto de especialistas de liga y copas que aporta los tres objetivos principales a X13-C1. Para los secundarios se usaron sus especialistas experimentales LC. No hay una emisión histórica completa de V2 para este corte. Validación retrospectiva en una temporada explorada anteriormente.

| Objetivo | Partidos | MAE X13 LC | MAE X14 | IC 95 % de X14 menos LC | Aciertos LC → X14 |
|---|---:|---:|---:|---:|---:|
| Faltas | 3.169 | 2,88198 | 2,87840 | −0,00696 a −0,00016 | 702 → 712 |
| Fueras de juego | 3.126 | 1,10672 | 1,10621 | −0,00157 a +0,00050 | 1.749 → 1.760 |
| Paradas | 2.444 | 1,45788 | 1,45584 | −0,00499 a +0,00086 | 1.004 → 1.017 |
| **Tres principales completos** | **2.430** | **1,81768** | **1,81529** | **−0,00415 a −0,00064** | **2.881 → 2.917** |
| Remates | 3.173 | 3,68372 | 3,68403 | −0,00228 a +0,00289 | 578 → 580 |
| Al arco | 3.173 | 1,79758 | 1,79511 | −0,00555 a +0,00065 | 1.102 → 1.102 |
| Córners | 3.173 | 2,11248 | 2,11240 | −0,00311 a +0,00287 | 924 → 933 |

Los 2.430 partidos completos suman 14.580 cantidades. Los 36 aciertos extra equivalen a 0,247 puntos porcentuales. El error bajó un 0,13 %. En conjunto el MAE cayó en España, Italia, Francia, Portugal y Dinamarca, y subió en las otras cinco ligas. Al corregir por las tres comparaciones principales con Bonferroni, los tres intervalos individuales incluyen cero. Los intervalos se calcularon con 10.000 remuestreos emparejados por fechas completas y semilla 2627. [Resumen con cifras exactas](resumen.csv) y [desglose por liga](resultados.csv). Los grupos global y reconstruido de 2026/27 coinciden y no se deben sumar.

## Fuentes y límites

Se reutilizaron las copias locales de investigación vinculadas a las [ediciones de X13](../x13/ampliacion/ediciones.json). Los recuentos reflejan encuentros enlazados con ambos equipos identificados y campos válidos para ambos lados, sin amistosos. No son la cobertura mundial de cada proveedor.

| Corte | Partidos | Precisión de pase | Centros | Remates en área | Distancia y xG por tiro |
|---|---:|---:|---:|---:|---:|
| Ligas 2021/22 a 2025/26 | 16.104 | 15.369 | 8.522 | 15.617 | 8.753 |
| UEFA en ese período | 902 | 897 | 407 | 897 | 0 |
| Copas nacionales en ese período | 387 | 385 | 0 | 385 | 0 |
| Ligas 2026/27 | 1.410 | 1.404 | 1.192 | 474 | 430 |
| UEFA 2026/27 | 110 | 110 | 110 | 1 | 0 |
| Copas nacionales 2026/27 | 32 | 31 | 25 | 3 | 0 |

- [Soccer Dataset](https://huggingface.co/datasets/eatpizzanot/soccer-dataset), recopilación de API-Football y Football-Data, declarada CC BY 4.0. Precisión de pase, remates en el área y actividad de jugadores. Las medias por jugador exigen seis registros válidos con minutos por equipo y campo. Duelos, regates, pases clave e intercepciones se toman de la temporada previa por falta de continuidad.
- [11footy](https://github.com/fm-devlab/11footy-dataset), CC BY-NC 4.0. Pases, centros, entradas, balones largos y remates localizados. El xG medio proviene de tiros registrados en las ligas con cobertura. No se extrapola a los torneos sin coordenadas.
- [Open Matchday](https://github.com/oladeeayo/open-matchday), uso informativo y de investigación no comercial. Completa campos del curso 2026/27. Se contrastaron identidad, localía, fecha y goles. No hay hora histórica de publicación para cada rectificación.
- [OpenPlay](https://github.com/lmmaster/openplay) quedó fuera por continuidad insuficiente. No se identificó una serie homogénea para PPDA, movimientos sin balón y altura del bloque en las diez ligas y las tres competiciones UEFA. Estas fuentes tienen restricciones distintas. El uso aquí es local y de investigación.

Hay partidos de Champions, Europa League y Conference, y copas nacionales de Inglaterra, España, Italia, Francia, Alemania, Países Bajos y Portugal. Faltan cruces válidos para copas nacionales de Bélgica, Turquía y Dinamarca. [Cobertura por torneo y temporada](cobertura.csv).

## Construcción y controles

Se ajustaron seis especialistas LightGBM con pérdida Poisson entre 2021/22 y 2024/25. Los pesos son 1 para liga, 0,50 para UEFA y 0,25 para copa nacional. Se conservaron las 39 columnas y los hiperparámetros de X13 LC y se añadieron 52 columnas, derivadas de 13 indicadores para el equipo y su rival, a favor y concedidos. Dos antecedentes mínimos por campo del curso y cinco para el perfil anterior. El modelo trata las ausencias como valores faltantes. Los datos de un encuentro solo alimentan perfiles de fechas posteriores. El corte actual respeta además la fecha límite de cada sello V2 y jornadas inferiores de liga.

[Filas de entrenamiento por objetivo](ajuste.csv) y [disponibilidad de perfiles para ambos equipos](perfiles.csv). Los seis modelos y las matrices de prueba están en almacenamiento local privado. El código exige los archivos de investigación previos y el entorno local de X13. La emisión y la puntuación tienen bloqueos para evitar repetirlas. Los módulos en orden son contexto, modelo y medir dentro de `modelo_europa.v2.paso15.x14`.

Pasaron 29 pruebas de X14, X13 y X13-C1. Las seis pruebas nuevas cubren exclusión de futuro y misma fecha, jornada y corte, correspondencia de equipos, mínimos de observaciones, pesos y simetría, redondeo y remuestreo por fecha. Se comprobó además que los especialistas primarios del paquete de X13-C1 reproducen las salidas históricas de LC con tolerancia absoluta de 10⁻¹².
