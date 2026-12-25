# V2 activa y cuotas de 2026/27 | Desde la jornada 2

**Recomiendo mantener la V2 activa.** La mezcla asignó mejores probabilidades a los signos que finalmente ocurrieron, pero perdió un acierto 1X2. El top 3 proyectado ganó un partido frente a la lista de la Mini App. Al aislar el efecto de las cuotas, perdió uno frente a la matriz de simulación que V2 ya utiliza.

## Muestra comparable

Se reprodujeron los 1.320 partidos históricos de la V2 activa con 727 aciertos 1X2, 125 de primer marcador y 370 de top 3. La comparación siguiente usa exclusivamente los **1.223 partidos emparejados** de nueve ligas en 80 fechas entre el 14 de agosto y el 22 de diciembre de 2026. Los 97 restantes se excluyen de todos los métodos.

| Referencia | Aciertos 1X2 | Top 1 | Top 3 | Log loss 1X2 | RPS | Log loss marcador |
|---|---:|---:|---:|---:|---:|---:|
| V2 activa | 674 (55,11 %) | 117 (9,57 %) | 342 (27,96 %) | 0,96465 | 0,19833 | 3,08425 |
| Mercado sin margen | 667 (54,54 %) | — | — | 0,95691 | 0,19687 | — |
| 80 % V2 + 20 % mercado, con proyección | 673 (55,03 %) | 119 (9,73 %) | 343 (28,05 %) | 0,96132 | 0,19754 | 3,07494 |
| Matriz de simulación V2 sin mercado | 674 (55,11 %) | 116 (9,48 %) | 344 (28,13 %) | 0,96465 | 0,19833 | 3,07828 |

El mercado 1X2 solo proporciona probabilidades de victoria local, empate y victoria visitante. El marcador exacto se calcula con las tasas de goles de V2. En las tres columnas de pérdida conviene el valor más bajo.

## Cuánto cambia el pronóstico

Con la receta A original solo cambia el 1X2. Los marcadores permanecerían en 342 aciertos. La columna de top 3 para la mezcla mide la extensión solicitada al trasladar el 1X2 combinado a la matriz de marcadores.

- **1X2.** Se rescataron 9 partidos que V2 falló y se perdieron 10 que V2 acertó. Frente al mercado, la mezcla acertó 6 signos más, aunque el mercado solo tuvo una pérdida media menor.
- **Marcadores.** Frente a la lista de V2, la proyección acertó 25 casos nuevos y perdió 24 correctos. Frente al control con la misma proyección y sin cuotas, ganó 9 y perdió 10.
- **Tramo reciente.** Desde noviembre la mezcla acertó un signo más y cuatro top 3 menos en 527 partidos. Es un subconjunto de la muestra anterior.

### Diferencias emparejadas de la mezcla frente a V2

Intervalos percentiles del 95 % con 10.000 remuestreos de fechas completas, semilla 2627. Cada réplica conserva juntos los partidos y los pronósticos enfrentados del mismo día. Para aciertos, los valores positivos favorecen a la mezcla. Para pérdidas, los negativos la favorecen. Los puntos porcentuales se indican con pp.

| Métrica | Diferencia | IC 95 % |
|---|---:|---:|
| Acierto 1X2 | -0,082 pp | -0,787 pp a 0,595 pp |
| Log loss 1X2 | -0,003332 | -0,005138 a -0,001487 |
| RPS | -0,000789 | -0,001302 a -0,000254 |
| Primer marcador | 0,164 pp | -0,857 pp a 1,283 pp |
| Top 3 con proyección | 0,082 pp | -1,014 pp a 1,192 pp |
| Log loss de marcador | -0,009309 | -0,014993 a -0,003726 |
| Top 3 frente al control de simulación | -0,082 pp | -0,652 pp a 0,515 pp |
| Log loss 1X2 frente al mercado | 0,004410 | -0,003323 a 0,011793 |
| Acierto 1X2 frente al mercado | 0,491 pp | -0,611 pp a 1,578 pp |

Los intervalos de pérdida 1X2 y RPS frente a la activa están por debajo de cero. Los intervalos de acierto 1X2 y top 3 abarcan tanto ganancias como pérdidas. El cambio de log loss de marcador incluye el efecto de alinear la matriz.

## Desde el 1 de noviembre

| Referencia | Aciertos 1X2 | Top 1 | Top 3 | Log loss 1X2 | RPS | Log loss marcador |
|---|---:|---:|---:|---:|---:|---:|
| V2 activa | 289 (54,84 %) | 59 (11,20 %) | 153 (29,03 %) | 0,96523 | 0,19697 | 3,06305 |
| Mercado sin margen | 285 (54,08 %) | — | — | 0,95535 | 0,19479 | — |
| 80 % V2 + 20 % mercado, con proyección | 290 (55,03 %) | 56 (10,63 %) | 149 (28,27 %) | 0,96166 | 0,19610 | 3,05320 |
| Matriz de simulación V2 sin mercado | 289 (54,84 %) | 54 (10,25 %) | 150 (28,46 %) | 0,96523 | 0,19697 | 3,05676 |

## Aciertos por liga

| Liga | Partidos | 1X2 V2 | 1X2 mercado | 1X2 mezcla | Top 3 V2 | Top 3 control | Top 3 mezcla |
|---|---:|---:|---:|---:|---:|---:|---:|
| Premier League | 150 | 71 | 70 | 72 | 45 | 49 | 49 |
| LaLiga | 161 | 89 | 89 | 88 | 55 | 55 | 54 |
| Serie A | 150 | 85 | 88 | 87 | 43 | 47 | 47 |
| Bundesliga | 117 | 66 | 65 | 65 | 30 | 30 | 31 |
| Ligue 1 | 117 | 62 | 61 | 61 | 40 | 36 | 34 |
| Eredivisie | 142 | 76 | 73 | 77 | 27 | 28 | 26 |
| Primeira Liga | 125 | 72 | 68 | 71 | 44 | 43 | 44 |
| Bélgica | 126 | 73 | 75 | 72 | 25 | 23 | 25 |
| Süper Lig | 135 | 80 | 78 | 80 | 33 | 33 | 33 |

## Método y límites

1. La referencia es la V2 combinada de la Mini App. Conserva el 1X2 con UEFA y temperatura 0,8 y los marcadores archivados. Se verificó que cada pronóstico usara un corte anterior o igual a la fecha de juego y datos estrictamente anteriores al corte.
2. Se tomaron las ternas de [Football-Data](https://www.football-data.co.uk/data.php) identificadas como previas al cierre en su [diccionario de columnas](https://www.football-data.co.uk/notes.txt). Se excluyeron cierres, promedios, máximos y bolsas de apuestas. Se eliminó el margen de cada casa normalizando las inversas de las cuotas. Después se calculó la mediana por signo y se normalizó la terna. Hubo seis casas en 1.216 partidos, cinco en otros cinco y cuatro en dos.
3. Se aplicó el peso de A fijado en [experimentos.md](../experimentos.md) antes del cálculo. Para probar el top 3 se reescaló por separado la masa de victoria local, empate y victoria visitante a las probabilidades combinadas. Cada marcador conservó su proporción relativa dentro de su signo. El control usa la matriz que ya utiliza la simulación de V2 con el 1X2 activo, sin cuotas.
4. Para [Dinamarca](https://www.football-data.co.uk/denmark.php) solo había cierres en el CSV. Se excluyeron sus 96 encuentros desde J2. El Rayo Vallecano contra Athletic Club figura el 10 de octubre en el CSV y el [9 de diciembre en LaLiga](https://www.laliga.com/partido/temporada-2026-2027-laliga-ea-sports-rayo-vallecano-athletic-club-8). Se excluyó por la fecha de las cuotas sin reconciliar.
5. Los precios no llevan una hora individual verificable. Ninguno de los partidos comparados pertenece todavía a la muestra nueva registrada con anticipación. Esta revisión retrospectiva sirve para filtrar hipótesis. La aprobación requiere pronósticos y cuotas observados antes de cada encuentro bajo el protocolo del proyecto. No se activó ningún cambio.

[Desglose por partido](partidos.csv) | [Exclusiones](excluidos.csv) | [Métricas e intervalos](resultado.json) | [Código](comparar.py) | [Pruebas](comprobar.py)
