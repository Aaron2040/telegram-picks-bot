# Seguimiento de pronósticos sellados · 2026/27

Corte del 01/01/2027 a las 16:20 UTC. **36 partidos finalizados**. Bélgica (9), Premier League (20), Primeira Liga (7).

## Acumulado por modelo

| Modelo | Partidos | 1X2 | Principal | Top 3 | Log loss 1X2 | RPS |
|:--|--:|--:|--:|--:|--:|--:|
| V2 | 36 | 20 (55,6 %) | 4 (11,1 %) | 9 (25,0 %) | 1,0039 | 0,1813 |
| R1.1 | 36 | 20 (55,6 %) | 4 (11,1 %) | 9 (25,0 %) | 1,0039 | 0,1813 |
| M1 | 20 | 13 (65,0 %) | 2 (10,0 %) | 6 (30,0 %) | 0,9580 | 0,1761 |
| X5.1 | 20 | 12 (60,0 %) | 2 (10,0 %) | 6 (30,0 %) | 0,9885 | 0,1830 |

## Mismos partidos para los cuatro modelos

| Modelo | Partidos | 1X2 | Principal | Top 3 | Log loss 1X2 | RPS |
|:--|--:|--:|--:|--:|--:|--:|
| V2 | 20 | 12 (60,0 %) | 2 (10,0 %) | 5 (25,0 %) | 0,9870 | 0,1832 |
| R1.1 | 20 | 12 (60,0 %) | 2 (10,0 %) | 5 (25,0 %) | 0,9870 | 0,1832 |
| M1 | 20 | 13 (65,0 %) | 2 (10,0 %) | 6 (30,0 %) | 0,9580 | 0,1761 |
| X5.1 | 20 | 12 (60,0 %) | 2 (10,0 %) | 6 (30,0 %) | 0,9885 | 0,1830 |

Hay 20 partidos con captura de M1 desfasada respecto a la emisión de V2. Solo cuentan emisiones y capturas anteriores al inicio. Para M1 se prefiere la captura principal y, si falta, la primera válida desfasada. Las comparaciones son descriptivas.

## Error absoluto medio por equipo

Cada celda muestra el error de la previsión sin redondear y, entre paréntesis, el número de observaciones de equipo. El guion indica falta de cobertura. La posesión se mide en puntos porcentuales.

| Estadística | V2 | R1.1 | M1 | X5.1 |
|:--|--:|--:|--:|--:|
| Goles | 0,919 (72) | 0,903 (72) | 0,959 (40) | 0,983 (40) |
| Remates | 4,107 (72) | — | — | 3,982 (40) |
| Al arco | 1,948 (72) | — | — | 2,124 (40) |
| Córners | 2,006 (72) | — | — | 2,153 (40) |
| Faltas | 2,769 (72) | — | — | 2,476 (40) |
| Amarillas | 1,033 (72) | — | — | 0,889 (40) |
| Expulsiones | 0,169 (72) | — | — | 0,155 (40) |
| Fueras de juego | 1,218 (72) | — | — | 1,259 (40) |
| Bloqueados | 1,950 (72) | — | — | 1,727 (40) |
| Paradas | 1,475 (72) | — | — | 1,665 (40) |
| Posesión (pp) | — | — | — | 6,429 (40) |
| Saques de banda | — | — | — | — |

## Error en partidos comunes

| Estadística | V2 | R1.1 | M1 | X5.1 |
|:--|--:|--:|--:|--:|
| Goles | 0,994 (40) | 0,974 (40) | 0,959 (40) | 0,983 (40) |
| Remates | 3,936 (40) | — | — | 3,982 (40) |
| Al arco | 2,127 (40) | — | — | 2,124 (40) |
| Córners | 2,159 (40) | — | — | 2,153 (40) |
| Faltas | 2,485 (40) | — | — | 2,476 (40) |
| Amarillas | 0,920 (40) | — | — | 0,889 (40) |
| Expulsiones | 0,172 (40) | — | — | 0,155 (40) |
| Fueras de juego | 1,259 (40) | — | — | 1,259 (40) |
| Bloqueados | 1,831 (40) | — | — | 1,727 (40) |
| Paradas | 1,611 (40) | — | — | 1,665 (40) |
| Posesión (pp) | — | — | — | 6,429 (40) |
| Saques de banda | — | — | — | — |

## Método y ejecución

- 1X2 cuenta aciertos del signo más probable. Principal y Top 3 cuentan marcadores exactos. Log loss usa logaritmo natural y RPS se divide entre dos. En ambos, menos es mejor.
- V2 usa su 1X2 calibrado y su lista original. M1 y R1.1 solo sellan medias de goles entre las cantidades.
- Fuente de finales y estadísticas: [ESPN](https://www.espn.com/soccer/scoreboard). Se comprueban hora UTC, local, visitante, estado final y concordancia con el acta. Los datos recientes pueden corregirse.
- Desde la raíz, con los registros privados locales, ejecuta `python -m modelo_europa.v2.paso15.corte_sellados`. Añade `--refrescar` para consultar también las actas consolidadas. Cada ejecución recompone el acumulado sin duplicar partidos. Solo se publica esta tabla agregada.
- La tarea local revisa los finales cada hora y al iniciar sesión. Solo publica cambios de contenido en esta rama. El corte corresponde al último cambio publicado. [Instrucciones de seguimiento](auto/SEGUIMIENTO.md).
