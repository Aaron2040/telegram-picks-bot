# Seguimiento de pronósticos sellados · 2026/27

Corte del 26/12/2026 a las 17:17 UTC. **7 partidos finalizados**. Bélgica (2), Premier League (5).

## Acumulado por modelo

| Modelo | Partidos | 1X2 | Principal | Top 3 | Log loss 1X2 | RPS |
|:--|--:|--:|--:|--:|--:|--:|
| V2 | 7 | 3 (42,9 %) | 0 (0,0 %) | 2 (28,6 %) | 1,1617 | 0,2421 |
| R1.1 | 7 | 3 (42,9 %) | 0 (0,0 %) | 2 (28,6 %) | 1,1617 | 0,2421 |
| M1 | 5 | 3 (60,0 %) | 0 (0,0 %) | 1 (20,0 %) | 1,0730 | 0,2370 |
| X5.1 | 5 | 2 (40,0 %) | 0 (0,0 %) | 1 (20,0 %) | 1,0909 | 0,2445 |

## Mismos partidos para los cuatro modelos

| Modelo | Partidos | 1X2 | Principal | Top 3 | Log loss 1X2 | RPS |
|:--|--:|--:|--:|--:|--:|--:|
| V2 | 5 | 2 (40,0 %) | 0 (0,0 %) | 1 (20,0 %) | 1,0924 | 0,2444 |
| R1.1 | 5 | 2 (40,0 %) | 0 (0,0 %) | 1 (20,0 %) | 1,0924 | 0,2444 |
| M1 | 5 | 3 (60,0 %) | 0 (0,0 %) | 1 (20,0 %) | 1,0730 | 0,2370 |
| X5.1 | 5 | 2 (40,0 %) | 0 (0,0 %) | 1 (20,0 %) | 1,0909 | 0,2445 |

Hay 5 partidos con captura de M1 desfasada respecto a la emisión de V2. Solo cuentan emisiones y capturas anteriores al inicio. Para M1 se prefiere la captura principal y, si falta, la primera válida desfasada. Las comparaciones son descriptivas.

## Error absoluto medio por equipo

Cada celda muestra el error de la previsión sin redondear y, entre paréntesis, el número de observaciones de equipo. El guion indica falta de cobertura. La posesión se mide en puntos porcentuales.

| Estadística | V2 | R1.1 | M1 | X5.1 |
|:--|--:|--:|--:|--:|
| Goles | 1,125 (14) | 1,134 (14) | 1,267 (10) | 1,281 (10) |
| Remates | 4,131 (14) | — | — | 3,692 (10) |
| Al arco | 1,858 (14) | — | — | 1,928 (10) |
| Córners | 1,950 (14) | — | — | 1,871 (10) |
| Faltas | 2,689 (14) | — | — | 2,798 (10) |
| Amarillas | 0,965 (14) | — | — | 0,845 (10) |
| Expulsiones | 0,122 (14) | — | — | 0,092 (10) |
| Fueras de juego | 1,006 (14) | — | — | 0,902 (10) |
| Bloqueados | 1,738 (14) | — | — | 1,757 (10) |
| Paradas | 1,104 (14) | — | — | 1,052 (10) |
| Posesión (pp) | — | — | — | 7,051 (10) |
| Saques de banda | — | — | — | — |

## Error en partidos comunes

| Estadística | V2 | R1.1 | M1 | X5.1 |
|:--|--:|--:|--:|--:|
| Goles | 1,262 (10) | 1,261 (10) | 1,267 (10) | 1,281 (10) |
| Remates | 3,253 (10) | — | — | 3,692 (10) |
| Al arco | 1,929 (10) | — | — | 1,928 (10) |
| Córners | 1,865 (10) | — | — | 1,871 (10) |
| Faltas | 2,839 (10) | — | — | 2,798 (10) |
| Amarillas | 0,859 (10) | — | — | 0,845 (10) |
| Expulsiones | 0,118 (10) | — | — | 0,092 (10) |
| Fueras de juego | 0,902 (10) | — | — | 0,902 (10) |
| Bloqueados | 1,769 (10) | — | — | 1,757 (10) |
| Paradas | 1,080 (10) | — | — | 1,052 (10) |
| Posesión (pp) | — | — | — | 7,051 (10) |
| Saques de banda | — | — | — | — |

## Método y ejecución

- 1X2 cuenta aciertos del signo más probable. Principal y Top 3 cuentan marcadores exactos. Log loss usa logaritmo natural y RPS se divide entre dos. En ambos, menos es mejor.
- V2 usa su 1X2 calibrado y su lista original. M1 y R1.1 solo sellan medias de goles entre las cantidades.
- Fuente de finales y estadísticas: [ESPN](https://www.espn.com/soccer/scoreboard). Se comprueban hora UTC, local, visitante, estado final y concordancia con el acta. Los datos recientes pueden corregirse.
- Desde la raíz, con los registros privados locales, ejecuta `python -m modelo_europa.v2.paso15.corte_sellados`. Añade `--refrescar` para consultar también las actas consolidadas. Cada ejecución recompone el acumulado sin duplicar partidos. Solo se publica esta tabla agregada.
- La tarea local revisa los finales cada hora y al iniciar sesión. Solo publica cambios de contenido en esta rama. El corte corresponde al último cambio publicado. [Instrucciones de seguimiento](auto/SEGUIMIENTO.md).
