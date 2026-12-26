# Seguimiento de pronósticos sellados · 2026/27

Corte del 26/12/2026 a las 22:20 UTC. **12 partidos finalizados**. Bélgica (5), Premier League (7).

## Acumulado por modelo

| Modelo | Partidos | 1X2 | Principal | Top 3 | Log loss 1X2 | RPS |
|:--|--:|--:|--:|--:|--:|--:|
| V2 | 12 | 5 (41,7 %) | 1 (8,3 %) | 4 (33,3 %) | 1,1008 | 0,2096 |
| R1.1 | 12 | 5 (41,7 %) | 1 (8,3 %) | 4 (33,3 %) | 1,1008 | 0,2096 |
| M1 | 7 | 4 (57,1 %) | 1 (14,3 %) | 3 (42,9 %) | 1,0823 | 0,2202 |
| X5.1 | 7 | 3 (42,9 %) | 1 (14,3 %) | 3 (42,9 %) | 1,0923 | 0,2206 |

## Mismos partidos para los cuatro modelos

| Modelo | Partidos | 1X2 | Principal | Top 3 | Log loss 1X2 | RPS |
|:--|--:|--:|--:|--:|--:|--:|
| V2 | 7 | 3 (42,9 %) | 1 (14,3 %) | 3 (42,9 %) | 1,0924 | 0,2209 |
| R1.1 | 7 | 3 (42,9 %) | 1 (14,3 %) | 3 (42,9 %) | 1,0924 | 0,2209 |
| M1 | 7 | 4 (57,1 %) | 1 (14,3 %) | 3 (42,9 %) | 1,0823 | 0,2202 |
| X5.1 | 7 | 3 (42,9 %) | 1 (14,3 %) | 3 (42,9 %) | 1,0923 | 0,2206 |

Hay 7 partidos con captura de M1 desfasada respecto a la emisión de V2. Solo cuentan emisiones y capturas anteriores al inicio. Para M1 se prefiere la captura principal y, si falta, la primera válida desfasada. Las comparaciones son descriptivas.

## Error absoluto medio por equipo

Cada celda muestra el error de la previsión sin redondear y, entre paréntesis, el número de observaciones de equipo. El guion indica falta de cobertura. La posesión se mide en puntos porcentuales.

| Estadística | V2 | R1.1 | M1 | X5.1 |
|:--|--:|--:|--:|--:|
| Goles | 1,002 (24) | 0,997 (24) | 1,015 (14) | 1,024 (14) |
| Remates | 4,238 (24) | — | — | 3,372 (14) |
| Al arco | 1,908 (24) | — | — | 1,662 (14) |
| Córners | 1,879 (24) | — | — | 1,832 (14) |
| Faltas | 2,584 (24) | — | — | 2,656 (14) |
| Amarillas | 0,984 (24) | — | — | 0,971 (14) |
| Expulsiones | 0,130 (24) | — | — | 0,094 (14) |
| Fueras de juego | 1,362 (24) | — | — | 1,342 (14) |
| Bloqueados | 1,947 (24) | — | — | 1,483 (14) |
| Paradas | 1,214 (24) | — | — | 1,101 (14) |
| Posesión (pp) | — | — | — | 7,093 (14) |
| Saques de banda | — | — | — | — |

## Error en partidos comunes

| Estadística | V2 | R1.1 | M1 | X5.1 |
|:--|--:|--:|--:|--:|
| Goles | 1,005 (14) | 0,997 (14) | 1,015 (14) | 1,024 (14) |
| Remates | 3,142 (14) | — | — | 3,372 (14) |
| Al arco | 1,638 (14) | — | — | 1,662 (14) |
| Córners | 1,826 (14) | — | — | 1,832 (14) |
| Faltas | 2,789 (14) | — | — | 2,656 (14) |
| Amarillas | 0,984 (14) | — | — | 0,971 (14) |
| Expulsiones | 0,118 (14) | — | — | 0,094 (14) |
| Fueras de juego | 1,342 (14) | — | — | 1,342 (14) |
| Bloqueados | 1,582 (14) | — | — | 1,483 (14) |
| Paradas | 1,086 (14) | — | — | 1,101 (14) |
| Posesión (pp) | — | — | — | 7,093 (14) |
| Saques de banda | — | — | — | — |

## Método y ejecución

- 1X2 cuenta aciertos del signo más probable. Principal y Top 3 cuentan marcadores exactos. Log loss usa logaritmo natural y RPS se divide entre dos. En ambos, menos es mejor.
- V2 usa su 1X2 calibrado y su lista original. M1 y R1.1 solo sellan medias de goles entre las cantidades.
- Fuente de finales y estadísticas: [ESPN](https://www.espn.com/soccer/scoreboard). Se comprueban hora UTC, local, visitante, estado final y concordancia con el acta. Los datos recientes pueden corregirse.
- Desde la raíz, con los registros privados locales, ejecuta `python -m modelo_europa.v2.paso15.corte_sellados`. Añade `--refrescar` para consultar también las actas consolidadas. Cada ejecución recompone el acumulado sin duplicar partidos. Solo se publica esta tabla agregada.
- La tarea local revisa los finales cada hora y al iniciar sesión. Solo publica cambios de contenido en esta rama. El corte corresponde al último cambio publicado. [Instrucciones de seguimiento](auto/SEGUIMIENTO.md).
