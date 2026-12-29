# Seguimiento de pronósticos sellados · 2026/27

Corte del 29/12/2026 a las 22:20 UTC. **27 partidos finalizados**. Bélgica (9), Premier League (13), Primeira Liga (5).

## Acumulado por modelo

| Modelo | Partidos | 1X2 | Principal | Top 3 | Log loss 1X2 | RPS |
|:--|--:|--:|--:|--:|--:|--:|
| V2 | 27 | 13 (48,1 %) | 3 (11,1 %) | 8 (29,6 %) | 1,0641 | 0,1923 |
| R1.1 | 27 | 13 (48,1 %) | 3 (11,1 %) | 8 (29,6 %) | 1,0641 | 0,1923 |
| M1 | 13 | 7 (53,8 %) | 2 (15,4 %) | 5 (38,5 %) | 1,0685 | 0,1925 |
| X5.1 | 13 | 6 (46,2 %) | 2 (15,4 %) | 5 (38,5 %) | 1,1206 | 0,2046 |

## Mismos partidos para los cuatro modelos

| Modelo | Partidos | 1X2 | Principal | Top 3 | Log loss 1X2 | RPS |
|:--|--:|--:|--:|--:|--:|--:|
| V2 | 13 | 6 (46,2 %) | 2 (15,4 %) | 5 (38,5 %) | 1,1155 | 0,2040 |
| R1.1 | 13 | 6 (46,2 %) | 2 (15,4 %) | 5 (38,5 %) | 1,1155 | 0,2040 |
| M1 | 13 | 7 (53,8 %) | 2 (15,4 %) | 5 (38,5 %) | 1,0685 | 0,1925 |
| X5.1 | 13 | 6 (46,2 %) | 2 (15,4 %) | 5 (38,5 %) | 1,1206 | 0,2046 |

Hay 13 partidos con captura de M1 desfasada respecto a la emisión de V2. Solo cuentan emisiones y capturas anteriores al inicio. Para M1 se prefiere la captura principal y, si falta, la primera válida desfasada. Las comparaciones son descriptivas.

## Error absoluto medio por equipo

Cada celda muestra el error de la previsión sin redondear y, entre paréntesis, el número de observaciones de equipo. El guion indica falta de cobertura. La posesión se mide en puntos porcentuales.

| Estadística | V2 | R1.1 | M1 | X5.1 |
|:--|--:|--:|--:|--:|
| Goles | 0,934 (54) | 0,926 (54) | 1,013 (26) | 1,013 (26) |
| Remates | 4,130 (54) | — | — | 3,327 (26) |
| Al arco | 1,753 (54) | — | — | 1,621 (26) |
| Córners | 1,936 (54) | — | — | 1,880 (26) |
| Faltas | 2,770 (54) | — | — | 2,620 (26) |
| Amarillas | 1,063 (54) | — | — | 0,961 (26) |
| Expulsiones | 0,145 (54) | — | — | 0,094 (26) |
| Fueras de juego | 1,257 (54) | — | — | 1,238 (26) |
| Bloqueados | 1,947 (54) | — | — | 1,665 (26) |
| Paradas | 1,343 (54) | — | — | 1,225 (26) |
| Posesión (pp) | — | — | — | 6,248 (26) |
| Saques de banda | — | — | — | — |

## Error en partidos comunes

| Estadística | V2 | R1.1 | M1 | X5.1 |
|:--|--:|--:|--:|--:|
| Goles | 1,021 (26) | 1,017 (26) | 1,013 (26) | 1,013 (26) |
| Remates | 3,478 (26) | — | — | 3,327 (26) |
| Al arco | 1,614 (26) | — | — | 1,621 (26) |
| Córners | 1,869 (26) | — | — | 1,880 (26) |
| Faltas | 2,691 (26) | — | — | 2,620 (26) |
| Amarillas | 0,992 (26) | — | — | 0,961 (26) |
| Expulsiones | 0,118 (26) | — | — | 0,094 (26) |
| Fueras de juego | 1,238 (26) | — | — | 1,238 (26) |
| Bloqueados | 1,710 (26) | — | — | 1,665 (26) |
| Paradas | 1,284 (26) | — | — | 1,225 (26) |
| Posesión (pp) | — | — | — | 6,248 (26) |
| Saques de banda | — | — | — | — |

## Método y ejecución

- 1X2 cuenta aciertos del signo más probable. Principal y Top 3 cuentan marcadores exactos. Log loss usa logaritmo natural y RPS se divide entre dos. En ambos, menos es mejor.
- V2 usa su 1X2 calibrado y su lista original. M1 y R1.1 solo sellan medias de goles entre las cantidades.
- Fuente de finales y estadísticas: [ESPN](https://www.espn.com/soccer/scoreboard). Se comprueban hora UTC, local, visitante, estado final y concordancia con el acta. Los datos recientes pueden corregirse.
- Desde la raíz, con los registros privados locales, ejecuta `python -m modelo_europa.v2.paso15.corte_sellados`. Añade `--refrescar` para consultar también las actas consolidadas. Cada ejecución recompone el acumulado sin duplicar partidos. Solo se publica esta tabla agregada.
- La tarea local revisa los finales cada hora y al iniciar sesión. Solo publica cambios de contenido en esta rama. El corte corresponde al último cambio publicado. [Instrucciones de seguimiento](auto/SEGUIMIENTO.md).
