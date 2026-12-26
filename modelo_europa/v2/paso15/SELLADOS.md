# Seguimiento de pronósticos sellados · 2026/27

Corte del 26/12/2026 a las 20:20 UTC. **9 partidos finalizados**. Bélgica (3), Premier League (6).

## Acumulado por modelo

| Modelo | Partidos | 1X2 | Principal | Top 3 | Log loss 1X2 | RPS |
|:--|--:|--:|--:|--:|--:|--:|
| V2 | 9 | 3 (33,3 %) | 1 (11,1 %) | 3 (33,3 %) | 1,2394 | 0,2247 |
| R1.1 | 9 | 3 (33,3 %) | 1 (11,1 %) | 3 (33,3 %) | 1,2394 | 0,2247 |
| M1 | 6 | 3 (50,0 %) | 1 (16,7 %) | 2 (33,3 %) | 1,1505 | 0,2316 |
| X5.1 | 6 | 2 (33,3 %) | 1 (16,7 %) | 2 (33,3 %) | 1,1681 | 0,2331 |

## Mismos partidos para los cuatro modelos

| Modelo | Partidos | 1X2 | Principal | Top 3 | Log loss 1X2 | RPS |
|:--|--:|--:|--:|--:|--:|--:|
| V2 | 6 | 2 (33,3 %) | 1 (16,7 %) | 2 (33,3 %) | 1,1652 | 0,2325 |
| R1.1 | 6 | 2 (33,3 %) | 1 (16,7 %) | 2 (33,3 %) | 1,1652 | 0,2325 |
| M1 | 6 | 3 (50,0 %) | 1 (16,7 %) | 2 (33,3 %) | 1,1505 | 0,2316 |
| X5.1 | 6 | 2 (33,3 %) | 1 (16,7 %) | 2 (33,3 %) | 1,1681 | 0,2331 |

Hay 6 partidos con captura de M1 desfasada respecto a la emisión de V2. Solo cuentan emisiones y capturas anteriores al inicio. Para M1 se prefiere la captura principal y, si falta, la primera válida desfasada. Las comparaciones son descriptivas.

## Error absoluto medio por equipo

Cada celda muestra el error de la previsión sin redondear y, entre paréntesis, el número de observaciones de equipo. El guion indica falta de cobertura. La posesión se mide en puntos porcentuales.

| Estadística | V2 | R1.1 | M1 | X5.1 |
|:--|--:|--:|--:|--:|
| Goles | 1,085 (18) | 1,095 (18) | 1,151 (12) | 1,146 (12) |
| Remates | 3,847 (18) | — | — | 3,695 (12) |
| Al arco | 1,885 (18) | — | — | 1,808 (12) |
| Córners | 1,831 (18) | — | — | 1,920 (12) |
| Faltas | 2,462 (18) | — | — | 2,717 (12) |
| Amarillas | 0,967 (18) | — | — | 0,850 (12) |
| Expulsiones | 0,125 (18) | — | — | 0,093 (12) |
| Fueras de juego | 1,274 (18) | — | — | 1,171 (12) |
| Bloqueados | 1,746 (18) | — | — | 1,569 (12) |
| Paradas | 1,162 (18) | — | — | 1,179 (12) |
| Posesión (pp) | — | — | — | 6,077 (12) |
| Saques de banda | — | — | — | — |

## Error en partidos comunes

| Estadística | V2 | R1.1 | M1 | X5.1 |
|:--|--:|--:|--:|--:|
| Goles | 1,124 (12) | 1,126 (12) | 1,151 (12) | 1,146 (12) |
| Remates | 3,277 (12) | — | — | 3,695 (12) |
| Al arco | 1,803 (12) | — | — | 1,808 (12) |
| Córners | 1,928 (12) | — | — | 1,920 (12) |
| Faltas | 2,743 (12) | — | — | 2,717 (12) |
| Amarillas | 0,870 (12) | — | — | 0,850 (12) |
| Expulsiones | 0,117 (12) | — | — | 0,093 (12) |
| Fueras de juego | 1,171 (12) | — | — | 1,171 (12) |
| Bloqueados | 1,677 (12) | — | — | 1,569 (12) |
| Paradas | 1,132 (12) | — | — | 1,179 (12) |
| Posesión (pp) | — | — | — | 6,077 (12) |
| Saques de banda | — | — | — | — |

## Método y ejecución

- 1X2 cuenta aciertos del signo más probable. Principal y Top 3 cuentan marcadores exactos. Log loss usa logaritmo natural y RPS se divide entre dos. En ambos, menos es mejor.
- V2 usa su 1X2 calibrado y su lista original. M1 y R1.1 solo sellan medias de goles entre las cantidades.
- Fuente de finales y estadísticas: [ESPN](https://www.espn.com/soccer/scoreboard). Se comprueban hora UTC, local, visitante, estado final y concordancia con el acta. Los datos recientes pueden corregirse.
- Desde la raíz, con los registros privados locales, ejecuta `python -m modelo_europa.v2.paso15.corte_sellados`. Añade `--refrescar` para consultar también las actas consolidadas. Cada ejecución recompone el acumulado sin duplicar partidos. Solo se publica esta tabla agregada.
- La tarea local revisa los finales cada hora y al iniciar sesión. Solo publica cambios de contenido en esta rama. El corte corresponde al último cambio publicado. [Instrucciones de seguimiento](auto/SEGUIMIENTO.md).
