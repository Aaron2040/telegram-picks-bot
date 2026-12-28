# X13 · ¿Mejoran los modelos con más datos?

**Ninguna ampliación pasó el criterio completo en 2025/26.** Las probabilidades de Poisson mejoraron frente a su propia base, pero el 1X2 perdió diez aciertos. El marcador sumó cuatro aciertos entre las tres opciones y perdió uno en la primera. No se emite ningún sello de X13. V2, sus registros, sus tareas y la Mini App siguen intactos.

El [protocolo](PROTOCOLO.md) quedó en `6abcaed`, la [elección](eleccion.json) en `59c740b` y el [descarte](cierre_2025.json) en `5a8b86b`, antes de la comparación final. X13 sustituye los pendientes X10, X11 y de calibración.

## Qué aporta cada ampliación

[Inventario por liga, copa y temporada](cobertura.csv). Cada campo exige los dos equipos. ND indica ausencia de archivo utilizable. Cero indica cero parejas disponibles en ese fichero. Los partidos de segunda se restringen a los que disputaron clubes que subieron al año siguiente. Los partidos inventariados y los que entran al modelo difieren por identidad, marcador a 90 minutos y cobertura.


| Campaña | Liga | Remates | Al arco | Córners | Faltas | Amarillas | Rojas | Posesión | UEFA | Copas | Segunda | Ascendidos enlazados |
|:--|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|
| 2021/22 | 3256 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 405 | 463 | 745 | 20 |
| 2022/23 | 3218 | 965 | 965 | 965 | 0 | 0 | 0 | 965 | 407 | 471 | 712 | 19 |
| 2023/24 | 3249 | 3055 | 3055 | 3055 | 3055 | 3055 | 3055 | 2676 | 407 | 476 | 745 | 20 |
| 2024/25 | 3208 | 3015 | 3015 | 3015 | 3015 | 3015 | 3015 | 2684 | 531 | 1181 | 735 | 21 |
| 2025/26 | 3173 | 3148 | 3148 | 3148 | 2981 | 2981 | 2981 | 2756 | 189 | 48 | 314 | 14 |

- **A** empieza en 2023/24 con liga. **B** incorporó 6.474 partidos con goles y 965 con remates, al arco, córners y posesión. La ampliación no añadió faltas ni tarjetas.
- **C** parte de B en las tres selecciones de goles y resultado. Antes de validar, añadió 484 partidos UEFA y 175 de copa. **D** parte de C y añade 2.199 de segunda. Para confirmar, C disponía de 693 UEFA y 294 de copa, y D de 2.933 de segunda adicionales. Para el bloque final fueron 821, 297 y 3.247. Estos son los antecedentes anteriores a cada campaña. En X8-B los extras actualizan ratings y en Poisson entran al ajuste.
- **Límites en X7.3.** Durante el ajuste anterior a 2024/25 faltaron conteos en copas nacionales y solo se cruzaron 64 partidos de segunda con remates. Se omitieron C y D para estadísticas. Sin etiquetas históricas para fueras de juego, bloqueados ni paradas, y sin especialista de expulsiones en X7.3. Se registran sus coberturas, sin comparar esas secciones. Los algoritmos de conteo emplean la media de LightGBM. El parámetro de dispersión de X7.3 no interviene en MAE, redondeo ni calibración de la media.
- [Fuentes de validación](fuentes_2024.csv), [confirmación](fuentes_2025.csv) y [comparación final](fuentes_2026.csv). L, U, C y D indican liga, UEFA, copa y segunda. Las columnas de curso en Poisson y X8 son inventario de esa campaña, disponible progresivamente. En estadísticas se cuentan las etiquetas para entrenar los árboles de campañas cerradas. Los perfiles de club se actualizan en la campaña en curso.

## Validación 2024/25

A–D corresponden a los mismos partidos de cada objetivo. Cada celda muestra la pérdida primaria, menor es mejor. RPS para 1X2, log loss para marcador y error absoluto medio por equipo para estadísticas. Un guion identifica una variante sin datos suficientes. V2 solo tiene referencia comparable en 2026/27. [Rejilla](rejilla.csv) y [métricas por liga](metricas_2024.csv).


| Sección | Partidos | A | B | C | D | V2 | Elegida |
|:--|--:|--:|--:|--:|--:|--:|--:|
| Poisson 1X2 | 3208 | 0,19991 | 0,19888 | 0,19876 | 0,19884 | — | C |
| Poisson marcador | 3208 | 2,93775 | 2,92553 | 2,92483 | 2,92328 | — | D |
| X8-B 1X2 | 3208 | 0,20094 | 0,19943 | 0,19879 | 0,19950 | — | C |
| Remates | 3015 | 3,70733 | 3,70423 | — | — | — | B |
| Al arco | 3015 | 1,79349 | 1,78973 | — | — | — | B |
| Córners | 3015 | 2,13296 | 2,12741 | — | — | — | B |
| Faltas | 3015 | 2,89344 | — | — | — | — | A |
| Amarillas | 3015 | 1,11157 | — | — | — | — | A |
| Posesión | 2684 | 6,76914 | 6,77415 | — | — | — | A |

La ventana ganadora de cada familia abarcó todo el historial de su variante. Poisson A utilizó 180 días para 1X2 y 365 para marcador. Las ampliaciones elegidas usaron 365 días. En 1X2 el contraste incluye esa elección de semivida, de modo que no separa por completo el efecto de los datos y el del decaimiento. X8-B conservó sus hiperparámetros y reinició los ratings al principio de cada ventana. A falta de jornadas uniformes, las seis primeras apariciones de cada club en la campaña inicial alimentaron solo los ratings. Esto cambia ligeramente el arranque frente al calendario específico de X8.

## Confirmación 2025/26

Solo se midió la elección frente a A. Cada par de aciertos indica elegida / referencia. En marcador figura primero el principal y luego el top 3. En estadísticas se cuentan dos observaciones por partido. El intervalo corresponde a la diferencia de pérdida, elegida menos referencia. Para pasar, el límite superior debe ser inferior a cero y todos los aciertos deben mantenerse o subir.


| Sección | Var. | Partidos | Elegida | A | Diferencia [IC 95 %] | Aciertos elegida / A |
|:--|--:|--:|--:|--:|--:|--:|
| Poisson 1X2 | C | 3173 | 0,20136 | 0,20240 | -0,00104 [-0,00190, -0,00016] | 1633 / 1643 |
| Poisson marcador | D | 3173 | 2,90839 | 2,91578 | -0,00739 [-0,01125, -0,00358] | 395 / 396 · 1033 / 1029 |
| X8-B 1X2 | C | 3173 | 0,20233 | 0,20312 | -0,00079 [-0,00183, 0,00026] | 1613 / 1629 |
| Remates | B | 3148 | 3,68922 | 3,68832 | 0,00090 [-0,00344, 0,00509] | 552 / 559 |
| Al arco | B | 3148 | 1,79823 | 1,79697 | 0,00126 [-0,00123, 0,00377] | 1091 / 1088 |
| Córners | B | 3148 | 2,11399 | 2,11171 | 0,00229 [0,00017, 0,00443] | 928 / 923 |
| Faltas | A | 2981 | 2,87997 | 2,87997 | 0,00000 [0,00000, 0,00000] | 653 / 653 |
| Amarillas | A | 2981 | 1,07239 | 1,07239 | 0,00000 [0,00000, 0,00000] | 1657 / 1657 |
| Posesión | A | 2756 | 6,62899 | 6,62899 | 0,00000 [0,00000, 0,00000] | 266 / 266 |

X8-B no superó el criterio de RPS y perdió signos. Las ampliaciones de remates, tiros al arco y córners aumentaron el error. En posesión se conservó A durante la validación. Para faltas y amarillas solo existía A. Las filas A contra A expresan identidad aritmética y no aportan evidencia.


## Comparación descriptiva 2026/27 frente a V2

### Desde la jornada 2 hasta el 22 de diciembre

La referencia son las previsiones archivadas de V2 con su 1X2 calibrado. Se verificaron fecha límite, identidad, goles y la masa Poisson de los tres marcadores archivados. Diez partidos carecen de amarillas conciliadas.


| Sección | Var. | Partidos | Elegida | V2 | Diferencia [IC 95 %] | Aciertos elegida / V2 |
|:--|--:|--:|--:|--:|--:|--:|
| Poisson 1X2 | C | 1320 | 0,20056 | 0,19838 | 0,00218 [-0,00009, 0,00437] | 716 / 727 |
| Poisson marcador | D | 1320 | 3,09862 | 3,08610 | 0,01252 [0,00018, 0,02500] | 126 / 125 · 359 / 370 |
| X8-B 1X2 | C | 1320 | 0,20195 | 0,19838 | 0,00357 [0,00106, 0,00614] | 712 / 727 |
| Remates | B | 1320 | 3,99658 | 3,97080 | 0,02578 [-0,04503, 0,09690] | 204 / 214 |
| Al arco | B | 1320 | 1,88296 | 1,86689 | 0,01607 [-0,01121, 0,04387] | 446 / 448 |
| Córners | B | 1320 | 2,17576 | 2,16189 | 0,01387 [-0,01521, 0,04206] | 368 / 382 |
| Faltas | A | 1320 | 2,91854 | 2,98010 | -0,06157 [-0,10013, -0,02339] | 314 / 281 |
| Amarillas | A | 1310 | 1,02898 | 1,03575 | -0,00677 [-0,01765, 0,00433] | 737 / 739 |
| Posesión | A | 1320 | 6,76578 | 7,12076 | -0,35497 [-0,46097, -0,25888] | 111 / 96 |

### 26 y 27 de diciembre, con sello previo de V2

**Muestra insuficiente.** Solo hay dos fechas. El remuestreo no puede representar otras jornadas con dos grupos. Los intervalos son mecánicos y no permiten confirmar superioridad. X13 se reconstruyó retrospectivamente. Solo V2 había emitido estos pronósticos antes de jugar.


| Sección | Var. | Partidos | Elegida | V2 | Diferencia [IC 95 %] | Aciertos elegida / V2 |
|:--|--:|--:|--:|--:|--:|--:|
| Poisson 1X2 | C | 20 | 0,20516 | 0,21104 | -0,00588 [-0,00600, -0,00570] | 11 / 10 |
| Poisson marcador | D | 20 | 2,80392 | 2,82226 | -0,01834 [-0,01998, -0,01724] | 1 / 1 · 7 / 6 |
| X8-B 1X2 | C | 20 | 0,20431 | 0,21104 | -0,00673 [-0,01136, -0,00364] | 10 / 10 |
| Remates | B | 20 | 3,98663 | 3,96660 | 0,02002 [-0,02383, 0,04926] | 3 / 2 |
| Al arco | B | 20 | 1,83308 | 1,83685 | -0,00377 [-0,02151, 0,00806] | 4 / 4 |
| Córners | B | 20 | 1,98832 | 1,85041 | 0,13791 [0,13389, 0,14395] | 10 / 12 |
| Faltas | A | 20 | 2,49093 | 2,61813 | -0,12720 [-0,19436, -0,08243] | 5 / 5 |
| Amarillas | A | 20 | 0,90240 | 0,92598 | -0,02359 [-0,02880, -0,02011] | 12 / 11 |
| Posesión | A | 20 | 7,29053 | 6,98500 | 0,30553 [-0,08476, 0,56572] | 2 / 1 |

En los 1.320 partidos, V2 acertó 727 signos y 370 marcadores entre tres. Poisson acertó 716 signos y D acertó 359 entre tres. Faltas y posesión mostraron menos error que V2, pero ambas corresponden a A. Esa diferencia no puede atribuirse a las campañas añadidas.

## Auditoría

- Tablas completas de [confirmación](metricas_2025.csv) y [comparación con V2](metricas_2026.csv), con log loss, RPS, aciertos e intervalos individuales y pareados. Cada fecha se remuestrea completa 10.000 veces con semilla 2627. Las filas TOTAL se ponderan por partidos, no por ligas. Los aciertos como tasa se expresan de 0 a 1. La posesión está en puntos porcentuales.
- Calibración de la media por tramos de cinco unidades en [2024/25](calibracion_2024.csv), [2025/26](calibracion_2025.csv) y [2026/27](calibracion_2026.csv). El sesgo es previsión menos observado. Se redondea al entero más próximo para aciertos. No interpretar una media bien calibrada como una probabilidad de acierto exacto.
- Pruebas de [aislamiento temporal](test_x13.py) con datos sintéticos. Se alteran los resultados del día y posteriores y se comprueban pronósticos, perfiles y entradas. Se comprueban ventanas, demora de segunda, masa, remuestreo y huellas. Cada cierre es de una sola escritura. Los recuentos por fecha son retrospectivos. Se conoce la fecha de juego, pero no siempre la de primera publicación ni las rectificaciones de los proveedores. La correspondencia de nombres se audita con calendarios completos sin usar resultados como entrada.
- 2023/24 y 2024/25 ya aparecieron en X1c, X8, H1/H2 y otros trabajos. [H1/H2](../historicos/INFORME.md) ya evaluaron 2025/26 con otra receta. Los 1.320 de 2026/27 se utilizaron reiteradamente. No consta una evaluación equivalente de 2021/22 o 2022/23 en los informes revisados. No hay corrección por comparaciones múltiples.
- La cobertura de calendarios es parcial, en particular Bélgica y Dinamarca en campañas antiguas y las copas de 2025/26. Los marcadores sin desenlace reglamentario identificable se excluyen de las ampliaciones. Las bajas, los mercados y la información en directo quedan fuera.

## Fuentes y reproducción

Se usaron las copias de investigación ya autorizadas. [D. Caribou](https://www.kaggle.com/datasets/davidcariboo/player-scores) para goles de liga 2021–23, edición CC0 basada en Transfermarkt. [OpenFootball](https://github.com/openfootball) para calendarios de copas, UEFA y segunda, CC0. [Football-Data](https://football-data.co.uk/) para liga desde 2023 según la autorización adicional declarada en el proyecto. [XG Mind](https://github.com/ddzyx/xgmind-football-xg-dataset), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), con filtrado, cruce y agregación de remates, córners y posesión. Historial unificado HU, X6.2 y [Open Matchday](https://github.com/oladeeayo/open-matchday) para los registros locales y el corte de V2. Los finales posteriores proceden del registro de resultados ya conciliado. Véanse las [condiciones documentadas del proyecto](../x1/entrega/fase0/INFORME.md). No se distribuyen ficheros originales ni datos de partidos.

Desde la raíz, con Python 3.11, NumPy, SciPy, CatBoost 1.2.8 y LightGBM 4.6.0, definir X13_ROOT como ruta del proyecto local con las fuentes autorizadas. En PowerShell, las pruebas sintéticas y la lectura de agregados se ejecutan con estos comandos.

~~~powershell
$env:X13_ROOT = $PWD.Path
$m = 'modelo_europa.v2.paso15.x13'
python -B -m "$m.test_x13" -v
python -B -m "$m.informe"
~~~

El orden original en un directorio de trabajo nuevo fue descarga de calendarios de OpenFootball, datos, ajuste, seleccion y evaluar con argumentos 2024, 2025 y 2026 sucesivamente. Los cierres y la elección ya existen en la rama publicada. El código rechaza sobrescribirlos. Los datos privados son necesarios para reproducir el cálculo completo. El informe solo lee los agregados.
