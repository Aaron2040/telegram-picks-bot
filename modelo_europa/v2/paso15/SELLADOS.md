# Seguimiento de pronósticos sellados · 2026/27

Corte del 27/12/2026 a las 16:53 UTC. **14 partidos finalizados**. Bélgica (6), Premier League (8).

## Acumulado por modelo

| Modelo | Partidos | 1X2 | Principal | Top 3 | Log loss 1X2 | RPS |
|:--|--:|--:|--:|--:|--:|--:|
| V2 | 14 | 6 (42,9 %) | 1 (7,1 %) | 4 (28,6 %) | 1,0936 | 0,2000 |
| R1.1 | 14 | 6 (42,9 %) | 1 (7,1 %) | 4 (28,6 %) | 1,0936 | 0,2000 |
| M1 | 8 | 5 (62,5 %) | 1 (12,5 %) | 3 (37,5 %) | 1,0161 | 0,2065 |
| X5.1 | 8 | 4 (50,0 %) | 1 (12,5 %) | 3 (37,5 %) | 1,0243 | 0,2075 |

## Mismos partidos para los cuatro modelos

| Modelo | Partidos | 1X2 | Principal | Top 3 | Log loss 1X2 | RPS |
|:--|--:|--:|--:|--:|--:|--:|
| V2 | 8 | 4 (50,0 %) | 1 (12,5 %) | 3 (37,5 %) | 1,0257 | 0,2081 |
| R1.1 | 8 | 4 (50,0 %) | 1 (12,5 %) | 3 (37,5 %) | 1,0257 | 0,2081 |
| M1 | 8 | 5 (62,5 %) | 1 (12,5 %) | 3 (37,5 %) | 1,0161 | 0,2065 |
| X5.1 | 8 | 4 (50,0 %) | 1 (12,5 %) | 3 (37,5 %) | 1,0243 | 0,2075 |

Hay 8 partidos con captura de M1 desfasada respecto a la emisión de V2. Solo cuentan emisiones y capturas anteriores al inicio. Para M1 se prefiere la captura principal y, si falta, la primera válida desfasada. Las comparaciones son descriptivas.

## Error absoluto medio por equipo

Cada celda muestra el error de la previsión sin redondear y, entre paréntesis, el número de observaciones de equipo. El guion indica falta de cobertura. La posesión se mide en puntos porcentuales.

| Estadística | V2 | R1.1 | M1 | X5.1 |
|:--|--:|--:|--:|--:|
| Goles | 0,941 (28) | 0,930 (28) | 0,956 (16) | 0,969 (16) |
| Remates | 4,125 (28) | — | — | 3,161 (16) |
| Al arco | 1,854 (28) | — | — | 1,555 (16) |
| Córners | 1,823 (28) | — | — | 1,944 (16) |
| Faltas | 2,490 (28) | — | — | 2,518 (16) |
| Amarillas | 0,952 (28) | — | — | 0,911 (16) |
| Expulsiones | 0,129 (28) | — | — | 0,094 (16) |
| Fueras de juego | 1,300 (28) | — | — | 1,306 (16) |
| Bloqueados | 1,861 (28) | — | — | 1,476 (16) |
| Paradas | 1,292 (28) | — | — | 1,138 (16) |
| Posesión (pp) | — | — | — | 7,517 (16) |
| Saques de banda | — | — | — | — |

## Error en partidos comunes

| Estadística | V2 | R1.1 | M1 | X5.1 |
|:--|--:|--:|--:|--:|
| Goles | 0,965 (16) | 0,949 (16) | 0,956 (16) | 0,969 (16) |
| Remates | 3,136 (16) | — | — | 3,161 (16) |
| Al arco | 1,550 (16) | — | — | 1,555 (16) |
| Córners | 1,933 (16) | — | — | 1,944 (16) |
| Faltas | 2,673 (16) | — | — | 2,518 (16) |
| Amarillas | 0,936 (16) | — | — | 0,911 (16) |
| Expulsiones | 0,114 (16) | — | — | 0,094 (16) |
| Fueras de juego | 1,306 (16) | — | — | 1,306 (16) |
| Bloqueados | 1,561 (16) | — | — | 1,476 (16) |
| Paradas | 1,179 (16) | — | — | 1,138 (16) |
| Posesión (pp) | — | — | — | 7,517 (16) |
| Saques de banda | — | — | — | — |

## Método y ejecución

- 1X2 cuenta aciertos del signo más probable. Principal y Top 3 cuentan marcadores exactos. Log loss usa logaritmo natural y RPS se divide entre dos. En ambos, menos es mejor.
- V2 usa su 1X2 calibrado y su lista original. M1 y R1.1 solo sellan medias de goles entre las cantidades.
- Fuente de finales y estadísticas: [ESPN](https://www.espn.com/soccer/scoreboard). Se comprueban hora UTC, local, visitante, estado final y concordancia con el acta. Los datos recientes pueden corregirse.
- Desde la raíz, con los registros privados locales, ejecuta `python -m modelo_europa.v2.paso15.corte_sellados`. Añade `--refrescar` para consultar también las actas consolidadas. Cada ejecución recompone el acumulado sin duplicar partidos. Solo se publica esta tabla agregada.
- La tarea local revisa los finales cada hora y al iniciar sesión. Solo publica cambios de contenido en esta rama. El corte corresponde al último cambio publicado. [Instrucciones de seguimiento](auto/SEGUIMIENTO.md).
