# Inventario v2 de las diez ligas europeas

Corte de la temporada al 22 de diciembre de 2026. Auditoría de disponibilidad, sin entrenamiento ni selección de variables.

## Temporada 2026/27

| Liga | Partidos | Goles | xG | Tiros | Dos onces en acta | Bajas de ambos | Última fecha |
|---|---:|---:|---:|---:|---:|---:|---|
| Premier League | 160 | 160 | 155 | 160 | 160 | 100 | 2026-12-21 |
| LaLiga | 172 | 172 | 137 | 172 | 172 | 72 | 2026-12-21 |
| Serie A | 160 | 160 | 129 | 160 | 160 | 29 | 2026-12-20 |
| Bundesliga | 126 | 126 | 96 | 126 | 126 | 44 | 2026-12-20 |
| Ligue 1 | 126 | 126 | 100 | 126 | 126 | ND | 2026-12-13 |
| Eredivisie | 151 | 151 | 123 | 151 | 151 | 128 | 2026-12-20 |
| Primeira Liga | 134 | 134 | 103 | 134 | 134 | 115 | 2026-12-22 |
| Bélgica | 135 | 135 | 104 | 135 | 135 | ND | 2026-12-20 |
| Süper Lig | 144 | 144 | 96 | 144 | 144 | ND | 2026-12-21 |
| Superliga | 102 | 102 | 85 | 102 | 102 | ND | 2026-12-07 |
| Total | 1410 | 1410 | 1128 | 1410 | 1410 | 488 | — |

De los 1128 encuentros con xG, 1047 tienen una entrega o revisión fechada identificable. Solo se podría usar esa versión a partir del día siguiente al de esa revisión. No se conoce la hora de primera publicación del resto.

No se identificaron capturas de los dos onces confirmados anteriores al inicio, ni series verificables de entrenadores, árbitros o cuotas 1X2. Estos cuatro campos quedan como ND en cada liga y temporada. Los titulares del acta sirven para reconstruir la continuidad en encuentros posteriores. Los partes de bajas son recuentos de club, con definiciones distintas por fuente.

## Temporadas anteriores

Cada celda muestra partidos con goles, xG y tiros en ese orden. Se indica la fuente de la fila con mayor cobertura de marcadores y se añade, cuando procede, la muestra de XG Mind en otra línea. Las muestras se solapan. No deben sumarse.

| Liga | 2023/24 | 2024/25 | 2025/26 |
|---|---|---|---|
| Premier League | XG Mind 380 / 380 / 380 | XG Mind 380 / 380 / 380 | OpenFootball 380 / ND / ND<br>XG Mind 379 / 379 / 372 |
| LaLiga | XG Mind 380 / 380 / 380 | XG Mind 380 / 380 / 380 | OpenFootball 380 / ND / ND<br>XG Mind 379 / 379 / 368 |
| Serie A | XG Mind 380 / 380 / 380 | XG Mind 379 / 379 / 379 | XG Mind 380 / 380 / 367 |
| Bundesliga | XG Mind 306 / 306 / 306 | XG Mind 306 / 306 / 306 | XG Mind 306 / 306 / 299 |
| Ligue 1 | XG Mind 306 / 306 / 306 | XG Mind 306 / 306 / 306 | XG Mind 306 / 306 / 299 |
| Eredivisie | XG Mind 306 / 306 / 306 | XG Mind 309 / 309 / 309 | ESPN 308 / ND / ND<br>XG Mind 292 / 292 / 292 |
| Primeira Liga | XG Mind 306 / 306 / 306 | XG Mind 306 / 306 / 306 | OpenFootball 306 / ND / ND<br>XG Mind 297 / 297 / 294 |
| Bélgica | XG Mind 309 / 309 / 309 | XG Mind 313 / 313 / 313 | ESPN 312 / ND / ND<br>XG Mind 301 / 301 / 301 |
| Süper Lig | OpenFootball 380 / ND / ND | OpenFootball 338 / ND / ND | ESPN 306 / ND / ND |
| Superliga | OpenFootball 193 / ND / ND<br>XG Mind 7 / 7 / 7 | OpenFootball 192 / ND / ND<br>XG Mind 15 / 15 / 15 | ESPN 192 / ND / ND<br>XG Mind 168 / 168 / 167 |

## Cómo leer la cobertura

ND indica que falta evidencia. Cada número cuenta encuentros con datos válidos para los dos equipos. Una cifra de goles igual a cero sí cuenta como observada. Se mide cobertura del archivo y no se infiere que esté completa una temporada. Pueden incluirse fases de clasificación o eliminatorias según el proveedor.

En las temporadas anteriores los archivos identificados son retrospectivos. Se conocen las fechas de juego y de descarga, pero no se ha verificado la publicación de cada dato antes de un partido posterior. Los cortes mensuales de ESPN identifican encuentros terminados en tiempo reglamentario. En 2026/27 se usa la clave de liga, fecha, local y visitante del panel, con los alias daneses normalizados. No se suman copas ni duplicados.

La cobertura de bajas requiere un parte de cada equipo entre uno y diez días anteriores al partido. Se conserva el día del parte de cada lado. Una ausencia de parte no equivale a una plantilla sana. Un once exige once titulares distintos por equipo. El número de actuaciones por sí solo no identifica un once inicial.

Para decidir variables conviene distinguir la fuerza y forma histórica reconstruibles con goles de los campos con disponibilidad previa documentada. La ausencia de una fecha de publicación impide certificar una predicción histórica como si se hubiera emitido en directo.

## Archivos de auditoría

- [Inventario de las 40 combinaciones de liga y temporada](inventario.csv)
- [Cobertura independiente por fuente](por_fuente.csv)
- [Fechas, partes y revisiones de los partidos del panel](disponibilidad.csv)
- [Fuentes, licencias, alcance y método](FUENTES_V2.md)
