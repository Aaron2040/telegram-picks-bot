# Seguimiento de pronósticos sellados · 2026/27

Corte del 28/12/2026 a las 19:50 UTC. **20 partidos finalizados**. Bélgica (9), Premier League (10), Primeira Liga (1).

## Acumulado por modelo

| Modelo | Partidos | 1X2 | Principal | Top 3 | Log loss 1X2 | RPS |
|:--|--:|--:|--:|--:|--:|--:|
| V2 | 20 | 10 (50,0 %) | 1 (5,0 %) | 6 (30,0 %) | 1,0717 | 0,2110 |
| R1.1 | 20 | 10 (50,0 %) | 1 (5,0 %) | 6 (30,0 %) | 1,0717 | 0,2110 |
| M1 | 10 | 6 (60,0 %) | 1 (10,0 %) | 4 (40,0 %) | 1,0498 | 0,2065 |
| X5.1 | 10 | 5 (50,0 %) | 1 (10,0 %) | 4 (40,0 %) | 1,0645 | 0,2083 |

## Mismos partidos para los cuatro modelos

| Modelo | Partidos | 1X2 | Principal | Top 3 | Log loss 1X2 | RPS |
|:--|--:|--:|--:|--:|--:|--:|
| V2 | 10 | 5 (50,0 %) | 1 (10,0 %) | 4 (40,0 %) | 1,0625 | 0,2081 |
| R1.1 | 10 | 5 (50,0 %) | 1 (10,0 %) | 4 (40,0 %) | 1,0625 | 0,2081 |
| M1 | 10 | 6 (60,0 %) | 1 (10,0 %) | 4 (40,0 %) | 1,0498 | 0,2065 |
| X5.1 | 10 | 5 (50,0 %) | 1 (10,0 %) | 4 (40,0 %) | 1,0645 | 0,2083 |

Hay 10 partidos con captura de M1 desfasada respecto a la emisión de V2. Solo cuentan emisiones y capturas anteriores al inicio. Para M1 se prefiere la captura principal y, si falta, la primera válida desfasada. Las comparaciones son descriptivas.

## Error absoluto medio por equipo

Cada celda muestra el error de la previsión sin redondear y, entre paréntesis, el número de observaciones de equipo. El guion indica falta de cobertura. La posesión se mide en puntos porcentuales.

| Estadística | V2 | R1.1 | M1 | X5.1 |
|:--|--:|--:|--:|--:|
| Goles | 0,949 (40) | 0,939 (40) | 0,909 (20) | 0,914 (20) |
| Remates | 3,967 (40) | — | — | 3,159 (20) |
| Al arco | 1,837 (40) | — | — | 1,540 (20) |
| Córners | 1,850 (40) | — | — | 2,004 (20) |
| Faltas | 2,618 (40) | — | — | 2,376 (20) |
| Amarillas | 0,926 (40) | — | — | 0,801 (20) |
| Expulsiones | 0,150 (40) | — | — | 0,093 (20) |
| Fueras de juego | 1,309 (40) | — | — | 1,216 (20) |
| Bloqueados | 1,899 (40) | — | — | 1,722 (20) |
| Paradas | 1,310 (40) | — | — | 1,267 (20) |
| Posesión (pp) | — | — | — | 6,945 (20) |
| Saques de banda | — | — | — | — |

## Error en partidos comunes

| Estadística | V2 | R1.1 | M1 | X5.1 |
|:--|--:|--:|--:|--:|
| Goles | 0,907 (20) | 0,899 (20) | 0,909 (20) | 0,914 (20) |
| Remates | 3,232 (20) | — | — | 3,159 (20) |
| Al arco | 1,536 (20) | — | — | 1,540 (20) |
| Córners | 2,005 (20) | — | — | 2,004 (20) |
| Faltas | 2,496 (20) | — | — | 2,376 (20) |
| Amarillas | 0,844 (20) | — | — | 0,801 (20) |
| Expulsiones | 0,114 (20) | — | — | 0,093 (20) |
| Fueras de juego | 1,216 (20) | — | — | 1,216 (20) |
| Bloqueados | 1,753 (20) | — | — | 1,722 (20) |
| Paradas | 1,275 (20) | — | — | 1,267 (20) |
| Posesión (pp) | — | — | — | 6,945 (20) |
| Saques de banda | — | — | — | — |

## Método y ejecución

- 1X2 cuenta aciertos del signo más probable. Principal y Top 3 cuentan marcadores exactos. Log loss usa logaritmo natural y RPS se divide entre dos. En ambos, menos es mejor.
- V2 usa su 1X2 calibrado y su lista original. M1 y R1.1 solo sellan medias de goles entre las cantidades.
- Fuente de finales y estadísticas: [ESPN](https://www.espn.com/soccer/scoreboard). Se comprueban hora UTC, local, visitante, estado final y concordancia con el acta. Los datos recientes pueden corregirse.
- Desde la raíz, con los registros privados locales, ejecuta `python -m modelo_europa.v2.paso15.corte_sellados`. Añade `--refrescar` para consultar también las actas consolidadas. Cada ejecución recompone el acumulado sin duplicar partidos. Solo se publica esta tabla agregada.
- La tarea local revisa los finales cada hora y al iniciar sesión. Solo publica cambios de contenido en esta rama. El corte corresponde al último cambio publicado. [Instrucciones de seguimiento](auto/SEGUIMIENTO.md).
