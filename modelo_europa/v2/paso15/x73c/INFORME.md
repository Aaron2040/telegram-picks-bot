# X7.3-C1 | V2 con cuatro especialistas

**En 1.320 partidos hubo 116 aciertos adicionales sobre V2 y seis sobre X7.3 completo.** El retador supera el filtro descriptivo. La selección se hizo con estos mismos partidos y los intervalos no corrigen ese sesgo. El ensayo no prueba que la ventaja se mantenga en partidos nuevos. V2 continúa activa y no se registran emisiones del retador.

[Protocolo congelado antes de puntuar](experimentos.md) · [Por liga y cobertura](comparacion.csv) · [Por estadística](especialistas.csv) · [Huellas](huellas.json) · [X7.3 previo](../x73/INFORME.md)

## Aciertos exactos

La unidad es una cantidad entera de un solo equipo. Cada encuentro aporta dos valores por estadística, con redondeo de medias al entero más próximo y mitades hacia arriba. Los aciertos de posesión se miden en puntos porcentuales enteros.

| Muestra | Observaciones | V2 | X7.3-C1 | Cambio en pp | IC 95 % del cambio en pp |
|---|---:|---:|---:|---:|---:|
| Nueve estadísticas comunes | 23.760 | 3.826 (16,10 %) | 3.942 (16,59 %) | +0,488 | +0,219 a +0,739 |
| Solo las cuatro sustituidas | 10.560 | 1.525 (14,44 %) | 1.641 (15,54 %) | +1,098 | +0,492 a +1,663 |
| Cuatro disponibles, sin respaldo en 1.210 partidos | 9.680 | 1.423 (14,70 %) | 1.537 (15,88 %) | +1,178 | +0,524 a +1,806 |

Las nueve comunes incluyen goles, remates, al arco, córners, faltas, fueras de juego, bloqueados, paradas y posesión. Las dos primeras filas incluyen respaldos. En total se ganaron 685 aciertos y se perdieron 569. En 377 encuentros aumentó el número de aciertos, en 642 se mantuvo y en 301 disminuyó. El anterior X7.3 completo obtuvo 3.936/23.760 (16,57 %).

## Qué se sustituyó

Orden de las parejas V2 / X7.3-C1. Cada fila tiene 2.640 cantidades. Se indica en cuántos encuentros se aplicó efectivamente el especialista. Un error absoluto medio (MAE) menor es mejor. Las diferencias se calculan como retador menos V2.

| Campo | Aplicado | Aciertos | Extra | IC 95 % cambio en pp | MAE | IC 95 % cambio MAE |
|---|---:|---:|---:|---|---|---|
| Faltas | 1320 | 281 / 321 | +40 | 0,153 a 2,890 | 2,980 / 2,919 | -0,0991 a -0,0225 |
| Fueras de juego | 1210 | 656 / 691 | +35 | -0,126 a 2,754 | 1,159 / 1,155 | -0,0157 a 0,0090 |
| Paradas | 1210 | 492 / 522 | +30 | -0,503 a 2,735 | 1,582 / 1,559 | -0,0465 a 0,0006 |
| Posesión | 1320 | 96 / 107 | +11 | -0,696 a 1,528 | 7,121 / 6,772 | -0,4598 a -0,2476 |

Faltas fue el único campo en que los dos intervalos favorecen al retador. En posesión se redujo el error medio de 7,121 a 6,772 puntos porcentuales. Los intervalos de aciertos de las otras tres estadísticas incluyen cero.

Se conservaron las medias de LightGBM y las dispersiones NB2 ya aprendidas en X7.3. Para las paradas se toma el límite de tiros al arco del rival previsto por V2. Se aplicó en 48 estimaciones de equipo. Esa regla explica por qué este recuento puede diferir del X7.3 completo. En los 110 partidos sin suficiente historia de fueras y paradas se conservó V2 para esas dos variables. Las pérdidas de las distribuciones marginales de los tres conteos están en el CSV por estadística. Posesión es una previsión continua.

## Resultados de las nueve estadísticas por liga

| País | Partidos | V2 | X7.3-C1 | Extra | IC 95 % en pp |
|---|---:|---:|---:|---:|---|
| Bélgica | 126 | 354 | 365 | +11 | -0,481 a 1,496 |
| Dinamarca | 96 | 271 | 277 | +6 | -0,964 a 1,984 |
| Inglaterra | 150 | 462 | 470 | +8 | -0,597 a 1,060 |
| España | 162 | 485 | 484 | -1 | -0,962 a 0,910 |
| Francia | 117 | 335 | 352 | +17 | -0,152 a 1,821 |
| Alemania | 117 | 328 | 339 | +11 | -0,488 a 1,400 |
| Italia | 150 | 416 | 453 | +37 | 0,314 a 2,452 |
| Países Bajos | 142 | 385 | 397 | +12 | -0,298 a 1,270 |
| Portugal | 125 | 418 | 417 | -1 | -1,136 a 0,956 |
| Turquía | 135 | 372 | 388 | +16 | -0,332 a 1,573 |

## Controles y decisión

La rama de goles y las probabilidades de V2 se conservan íntegras. Se comprobaron 727 aciertos 1X2, 125 de marcador principal y 370 de top 3 sobre 1.320 partidos en ambas versiones. Tarjetas y saques de banda permanecen en V2 y se excluyen del agregado común como en X7.3.

Se comprobaron los cortes previos, los archivos congelados y las identidades de los partidos de las diez ligas, de la jornada 2 al 22 de diciembre de 2026. Los intervalos usan 10.000 remuestreos pareados de fechas completas, 87 fechas en la muestra total y semilla 2627. No se reentrenó sobre estos resultados. El código se fijó en el commit 6ffb5b0.

La condición global de reducir estrictamente la pérdida de 1X2 o de marcador no se puede cumplir sustituyendo únicamente estadísticas. Se mantiene ese criterio. Harían falta autorización, criterios prospectivos específicos para cantidades y al menos 300 partidos nuevos emparejados antes de considerar cualquier activación.

Para revisar los controles con el entorno aislado de X7.3, ejecutar desde la raíz `python -m unittest modelo_europa.v2.paso15.x73c.test_modelo modelo_europa.v2.paso15.x73c.test_resultados`. La comparación original requiere los archivos privados congelados. El detalle por encuentro y los originales no forman parte de la publicación.
