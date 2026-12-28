# X13 · Qué cambia al recuperar las estadísticas

**Resultado retrospectivo en 2025/26.** Faltas, fueras de juego y paradas redujeron el error medio sin perder aciertos exactos en el conjunto de partidos. Los tres conservaron el intervalo de pérdida bajo cero al ajustar por diez comparaciones. Ninguno demostró un aumento estadísticamente concluyente de la tasa de aciertos exactos. Las mejoras de los tres proceden principalmente del historial de liga. No se activó ninguna variante.

[Protocolo previo](PROTOCOLO.md) en 3f4b9ef. [Métricas por liga](resultados.csv), [resumen](resumen.csv), [inventario por temporada](cobertura.csv), [control entre fuentes](control.csv) y [tamaño del entrenamiento](entrenamiento.csv). La referencia de este trabajo es X13, sin intervención en V2.

## Comparación en partidos idénticos

R es la receta de X13 de cada objetivo. Para los tres campos antes vacíos es el especialista X7.3 progresivo con al menos 100 partidos de esa temporada y solo días anteriores. L utiliza el historial de liga ampliado. LC añade ejemplos de UEFA y copas con peso 0,50 y 0,25. Cada columna muestra error absoluto medio por equipo, salvo 1X2, donde se muestra RPS por partido. Un valor menor es mejor. La diferencia y los aciertos comparan LC con R, salvo 1X2, que compara L con R con el mismo calendario de X8-B.

| Objetivo | Partidos | R | L | LC | Δ [IC 95 %] | Aciertos | Casos |
|:--|--:|--:|--:|--:|--:|--:|--:|
| Remates | 3173 | 3,68612 | 3,68137 | 3,68372 | -0,00241 [-0,00909, 0,00473] | 555 → 578 | 6346 |
| Al arco | 3173 | 1,79929 | 1,79690 | 1,79758 | -0,00171 [-0,00544, 0,00202] | 1098 → 1102 | 6346 |
| Córners | 3173 | 2,11306 | 2,11173 | 2,11248 | -0,00058 [-0,00453, 0,00323] | 935 → 924 | 6346 |
| Faltas | 3169 | 2,90340 | 2,88367 | 2,88198 | -0,02142 [-0,03150, -0,01178] | 695 → 702 | 6338 |
| Amarillas | 3167 | 1,06725 | 1,06492 | 1,06505 | -0,00219 [-0,00430, 0,00004] | 1767 → 1775 | 6334 |
| Fueras de juego | 3022 | 1,11080 | 1,10410 | 1,10438 | -0,00641 [-0,01024, -0,00249] | 1695 → 1701 | 6044 |
| Bloqueados | 2997 | 1,76973 | 1,75200 | 1,75168 | -0,01805 [-0,02732, -0,00887] | 1100 → 1079 | 5994 |
| Paradas | 2327 | 1,47674 | 1,45774 | 1,45879 | -0,01795 [-0,02767, -0,00852] | 929 → 956 | 4654 |
| Posesión | 3169 | 6,86104 | 6,71397 | 6,71656 | -0,14448 [-0,20264, -0,08600] | 298 → 282 | 6338 |
| 1X2 de X8-B | 3173 | 0,20233 | 0,20237 | — | 0,00005 [-0,00031, 0,00041] | 1613 → 1627 | 3173 |

Se compararon una sola vez las predicciones congeladas. Los intervalos son percentiles de 10.000 remuestreos de fechas completas con semilla 2627. El resultado favorable exige todo el intervalo del error bajo cero y al menos los mismos aciertos. Se informa también un intervalo del 99,5 % por contraste para la sensibilidad Bonferroni. Los aciertos se calculan con redondeo al entero más próximo. La posesión está en puntos porcentuales.

- La incorporación de UEFA y copas frente a L no pasó ambas condiciones en ninguna estadística. En faltas, LC redujo el error frente a L, pero bajó de 711 a 702 aciertos. En paradas, L obtuvo 961 aciertos frente a 956 de LC.
- La posesión y los bloqueados redujeron el error, pero perdieron 16 y 21 aciertos respectivamente. En remates, al arco, amarillas y córners el IC de la diferencia LC frente a R incluye cero.
- En 1X2 se pasó de 1.613 a 1.627 signos de 3.173. El log loss cambió de 0,9962 a 0,9961. El RPS empeoró ligeramente y su intervalo incluye cero. Se mantuvo el criterio primario. El núcleo Poisson de X13 solo consume goles y sus datos de entrada no cambiaron. No se repitió la prueba de marcadores ni la de los 1.320 partidos de 2026/27.

## Consistencia por liga

Diferencia de MAE de LC menos R. Un signo negativo favorece el historial ampliado. Los tamaños de muestra dependen de la estadística y pueden consultarse en resultados.csv.

| Liga | Faltas | Fueras | Paradas |
|:--|--:|--:|--:|
| ENG | -0,00820 | -0,01193 | -0,03137 |
| ESP | 0,00440 | -0,00230 | -0,01064 |
| ITA | 0,01914 | -0,00349 | -0,02247 |
| GER | 0,01667 | -0,00052 | -0,00523 |
| FRA | 0,00256 | -0,01227 | -0,01507 |
| NED | 0,00741 | -0,01600 | 0,00019 |
| POR | -0,01404 | -0,01368 | 0,00621 |
| BEL | 0,00177 | -0,00193 | -0,04330 |
| TUR | -0,03160 | -0,00282 | -0,00418 |
| DEN | -0,36411 | 0,00554 | -0,09111 |

En faltas bajó el error en cuatro ligas. Al excluir Dinamarca, la diferencia agregada ponderada es 0,00019. Es una comprobación descriptiva posterior, sin elegir modelo por país. En fueras de juego y paradas el error bajó en nueve y ocho ligas respectivamente.

## Datos realmente incorporados

Se conservaron los valores de X13 en los cruces previos. Cada cifra de campo indica partidos adicionales con las dos cifras de equipo. Los 15.373 partidos de liga vinculados forman parte de los 16.104 ya inventariados. Los 902 de UEFA y 387 de copa incluyen también la temporada de prueba, que no se emplea para ajustar los árboles históricos. Solo pasaron a la ampliación encuentros de ambos clubes identificados en las diez ligas, finalizados en tiempo reglamentario, con datos de acciones y controles de consistencia.

| Torneo | Cruces | Remates | Al arco | Córners | Faltas | Amar. | Rojas | Pos. | Fueras | Bloq. | Paradas |
|:--|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|
| ENG | 1899 | 567 | 567 | 567 | 760 | 760 | 760 | 575 | 1894 | 1889 | 1840 |
| ESP | 1747 | 493 | 493 | 493 | 683 | 683 | 683 | 505 | 1741 | 1729 | 1710 |
| ITA | 1748 | 504 | 504 | 504 | 684 | 684 | 684 | 517 | 1743 | 1732 | 1690 |
| GER | 1494 | 407 | 407 | 407 | 578 | 578 | 578 | 414 | 1482 | 1478 | 1447 |
| FRA | 1677 | 570 | 570 | 570 | 760 | 760 | 760 | 576 | 1670 | 1667 | 1640 |
| NED | 1489 | 576 | 576 | 576 | 576 | 576 | 576 | 590 | 1482 | 1482 | 1159 |
| POR | 1528 | 612 | 612 | 612 | 612 | 612 | 612 | 623 | 1527 | 1521 | 1129 |
| BEL | 1408 | 477 | 477 | 477 | 477 | 477 | 477 | 489 | 1404 | 1402 | 1090 |
| TUR | 1569 | 614 | 614 | 614 | 614 | 614 | 614 | 1569 | 1567 | 1563 | 1197 |
| DEN | 814 | 651 | 651 | 651 | 814 | 812 | 777 | 637 | 810 | 814 | 647 |
| ENG_EFL | 71 | 71 | 71 | 71 | 71 | 71 | 71 | 71 | 71 | 71 | 60 |
| ENG_FA | 60 | 60 | 60 | 60 | 60 | 60 | 57 | 60 | 60 | 60 | 47 |
| ESP_REY | 42 | 42 | 42 | 42 | 42 | 42 | 42 | 42 | 42 | 42 | 32 |
| FRA_FR | 37 | 37 | 37 | 37 | 37 | 37 | 34 | 37 | 37 | 37 | 29 |
| GER_DFB | 43 | 43 | 43 | 43 | 43 | 43 | 41 | 43 | 43 | 43 | 33 |
| ITA_CI | 60 | 60 | 60 | 60 | 60 | 60 | 58 | 60 | 60 | 60 | 46 |
| NED_NL | 48 | 48 | 48 | 48 | 48 | 48 | 47 | 48 | 48 | 48 | 41 |
| POR_PT | 26 | 26 | 26 | 26 | 26 | 26 | 26 | 26 | 25 | 26 | 20 |
| UCL | 505 | 505 | 505 | 505 | 505 | 505 | 497 | 505 | 503 | 504 | 446 |
| UECL | 114 | 114 | 114 | 114 | 114 | 114 | 108 | 114 | 114 | 113 | 90 |
| UEL | 283 | 283 | 283 | 283 | 283 | 283 | 272 | 283 | 283 | 282 | 248 |
| Ligas | 15373 | 5471 | 5471 | 5471 | 6558 | 6556 | 6521 | 6495 | 15320 | 15277 | 13549 |
| Copas | 387 | 387 | 387 | 387 | 387 | 387 | 376 | 387 | 386 | 387 | 308 |
| UEFA | 902 | 902 | 902 | 902 | 902 | 902 | 877 | 902 | 900 | 899 | 784 |

- UEFA aporta Champions, Europa y Conference. En copas nacionales hubo FA Cup y Copa de la Liga de Inglaterra, Copa del Rey, Copa de Italia, Copa de Alemania, Copa de Francia, Copa de Países Bajos y Copa de Portugal. No se validaron archivos equivalentes para las copas de Bélgica, Turquía y Dinamarca.
- Se apartaron dos partidos de liga con marcador contradictorio. En 8.604 cotejos con 11footy, donde hubo pares comparables, coincidieron los dos equipos en 99,6 % de fueras, 99,1 % de bloqueados y 99,5 % de paradas. Se descartaron 143 pares discrepantes de esos campos y 11footy aportó 1.953 pares ausentes. Puede haber un proveedor común. No equivale a una auditoría independiente. En remates solo coincidieron ambos equipos en 83,9 % de los 9.902 cruces con X13, motivo para conservar la definición anterior si ya había cifra.
- Las paradas de Soccer Dataset se aceptaron cuando hubo registro explícito y al menos 85 minutos de portero por lado. Los campos vacíos no se sustituyeron por ceros. El filtro de posesión, la identificación de rivales, las prórrogas excluidas y las ausencias de fuente introducen selección de muestra.
- Los cierres por fecha simulan el momento deportivo. Estos archivos se publicaron retrospectivamente y no acreditan disponibilidad comercial o en tiempo real en cada jornada. 2025/26 se había usado en otros estudios. Los valores de R pueden diferir del informe anterior por la incorporación de etiquetas de evaluación. La referencia progresiva usa fechas porque no hay numeración homogénea de jornadas.

## Procedencia y límites de uso

[Soccer Dataset](https://huggingface.co/datasets/eatpizzanot/soccer-dataset) de eatpizzanot, con atribución a API-Football y Football-Data. El compilador declara CC BY 4.0 para esta edición. [11footy](https://github.com/fm-devlab/11footy-dataset) de fm-devlab, capa feed, CC BY-NC 4.0. Estudio privado de investigación, sin redistribuir originales ni asumir autorización comercial de terceros. Fechas y huellas de las ediciones en ediciones.json. Las demás fuentes son las del inventario de X13.

El código usa los lectores y el entorno de X13 más DuckDB 1.4.4. El orden de ejecución fue fuentes, enlace, entrenar y medir. Los archivos de trabajo privados se mantienen fuera de Git. La huella de las predicciones figura en cierre.json. Los controles de test_ampliacion.py y test_x13.py usan datos sintéticos y huellas, sin volver a medir el corte.
