# X7.3 | Especialistas por equipo frente a V2

**La señal más clara es faltas.** X7.3 acertó 321 de 2.640 cantidades frente a 281 de V2. También redujo el error medio en ocho de las diez ligas. Para posesión redujo el error en nueve ligas, aunque la diferencia en aciertos exactos todavía es incierta. Fueras de juego y paradas superan el umbral descriptivo con intervalos que incluyen cero. Ningún especialista ha pasado una confirmación prospectiva.

[Protocolo](experimentos.md) · [Ajuste](ajuste.json) · [Cortes progresivos](cortes.csv) · [Tabla completa por liga](comparacion.csv) · [Huellas de evaluación](huellas.json)

## Comparación principal

Diez ligas de 2026/27, desde la segunda jornada al 22 de diciembre. Los 1.320 partidos ocupan 87 fechas. En cada par aparece primero V2 y después X7.3. Las cantidades se evalúan por equipo. Cada partido aporta dos observaciones por campo válido. La columna «Propios» indica los encuentros con una predicción de X7.3 para ese campo. Los demás conservan V2.

En las nueve estadísticas comunes de X5, V2 acertó **3.826/23.760 (16,10 %)** y X7.3 **3.936/23.760 (16,57 %)**. La diferencia fue de +0,463 puntos porcentuales, IC 95 % de −0,011 a +0,904. Se incluyen goles sin modificar, remates, al arco, córners, faltas, fueras, bloqueados, paradas y posesión. Es una tasa por cantidad individual, no la proporción de partidos con todo correcto. El agregado es descriptivo y se excluyen tarjetas y bandas de esa cifra.

| Campo | Partidos | Propios | Aciertos V2 / X7.3 | Extra | Diferencia en pp [IC 95 %] |
|---|---:|---:|---:|---:|---:|
| Remates | 1320 | 1320 | 214 / 192 | -22 | -0,833 [-2,400 a +0,640] |
| Al arco | 1320 | 1320 | 448 / 449 | 1 | +0,038 [-1,300 a +1,377] |
| Córners | 1320 | 1320 | 382 / 368 | -14 | -0,530 [-2,070 a +0,958] |
| Faltas | 1320 | 1320 | 281 / 321 | 40 | +1,515 [+0,153 a +2,890] |
| Amarillas | 1310 | 1310 | 739 / 736 | -3 | -0,115 [-1,332 a +1,211] |
| Fueras de juego | 1320 | 1210 | 656 / 691 | 35 | +1,326 [-0,126 a +2,754] |
| Remates bloqueados | 1320 | 1210 | 434 / 467 | 33 | +1,250 [-0,136 a +2,604] |
| Paradas | 1320 | 1210 | 492 / 518 | 26 | +0,985 [-0,620 a +2,558] |
| Posesión | 1320 | 1320 | 96 / 107 | 11 | +0,417 [-0,696 a +1,528] |
| Saques de banda | 119 | 113 | 21 / 15 | -6 | -2,521 [-5,660 a +1,327] |

## Error absoluto medio por equipo

Menor es mejor. El MAE se expresa en acciones o puntos porcentuales de posesión. La comparación usa la estimación sin redondear. La columna de ligas cuenta aquellas en que bajó el error. «Candidato» exige reducción de MAE sin retroceder en aciertos, sin autorización para activar.

| Campo | MAE V2 / X7.3 | Diferencia [IC 95 %] | Ligas | Filtro |
|---|---:|---:|---:|---|
| Remates | 3,971 / 3,991 | +0,0206 [-0,0520 a +0,0943] | 4/10 | Descartado |
| Al arco | 1,867 / 1,886 | +0,0195 [-0,0080 a +0,0473] | 3/10 | Descartado |
| Córners | 2,162 / 2,175 | +0,0126 [-0,0172 a +0,0414] | 4/10 | Descartado |
| Faltas | 2,980 / 2,919 | -0,0608 [-0,0991 a -0,0225] | 8/10 | Candidato |
| Amarillas | 1,036 / 1,030 | -0,0061 [-0,0180 a +0,0058] | 6/10 | Descartado |
| Fueras de juego | 1,159 / 1,155 | -0,0037 [-0,0157 a +0,0090] | 6/10 | Candidato |
| Remates bloqueados | 1,870 / 1,890 | +0,0204 [+0,0003 a +0,0408] | 4/10 | Descartado |
| Paradas | 1,582 / 1,561 | -0,0206 [-0,0449 a +0,0032] | 7/10 | Candidato |
| Posesión | 7,121 / 6,772 | -0,3491 [-0,4598 a -0,2476] | 9/10 | Candidato |
| Saques de banda | 3,991 / 4,297 | +0,3061 [+0,0909 a +0,4661] | 2/10 | Descartado |

Por ejemplo, bloqueados registró 33 aciertos más y empeoró el error medio. En bandas, de 790 emisiones de X7.3 solo 113 coincidían con un par completo evaluable. En otros seis partidos se mantuvo V2. No se extrapolan esas 113 comparaciones al resto de la temporada.

## Cuánto aporta la binomial negativa

Pérdida logarítmica del número observado, menor es mejor. La primera comparación es la previsión completa frente a V2 con los respaldos. La última columna aísla el cambio de distribución manteniendo idéntica la media LightGBM, solo cuando X7.3 se aplicó. Las columnas no siempre tienen el mismo denominador. En amarillas la dispersión aprendida fue cero, equivalente a Poisson. No se asignó a V2 una distribución de bandas inexistente. En posesión solo se evaluaron valores puntuales.

| Campo | V2 / X7.3 | Diferencia [IC 95 %] | N propios | NB menos Poisson X7.3 [IC 95 %] |
|---|---:|---:|---:|---:|
| Remates | 3,108 / 3,010 | -0,0975 [-0,1336 a -0,0620] | 1320 | -0,1063 [-0,1284 a -0,0836] |
| Al arco | 2,244 / 2,252 | +0,0085 [-0,0072 a +0,0239] | 1320 | -0,0079 [-0,0130 a -0,0029] |
| Córners | 2,417 / 2,365 | -0,0521 [-0,0732 a -0,0331] | 1320 | -0,0492 [-0,0647 a -0,0335] |
| Faltas | 2,740 / 2,712 | -0,0279 [-0,0413 a -0,0149] | 1320 | -0,0051 [-0,0090 a -0,0012] |
| Amarillas | 1,630 / 1,624 | -0,0060 [-0,0148 a +0,0020] | 1310 | 0,0000 [0,0000 a 0,0000] |
| Fueras de juego | 1,689 / 1,688 | -0,0010 [-0,0127 a +0,0116] | 1210 | -0,0075 [-0,0146 a -0,0010] |
| Remates bloqueados | 2,251 / 2,218 | -0,0330 [-0,0476 a -0,0177] | 1210 | -0,0612 [-0,0774 a -0,0449] |
| Paradas | 2,051 / 2,043 | -0,0078 [-0,0260 a +0,0080] | 1210 | -0,0063 [-0,0124 a -0,0003] |
| Saques de banda | ND | ND | 113 | -0,0494 [-0,0837 a -0,0120] |

En remates y córners, la distribución de probabilidades de X7.3 obtuvo menor pérdida que la de V2, mientras el número exacto redondeado tuvo menos aciertos. Al arco, la dispersión ayudó frente al Poisson del propio especialista pero no compensó el error frente a V2. Las distribuciones son marginales por equipo. No se ha simulado una secuencia conjunta ni probado la rentabilidad de cuotas.

## Entrenamiento y límites

- LightGBM 4.6.0 aislado. En los históricos se usaron 6.070 partidos con conteos de 2023/24 y 2024/25 y 5.360 con posesión. Para la dispersión de los cinco conteos históricos se entrenó en 2023/24 y se obtuvieron previsiones sobre 2024/25 antes del ajuste final de la media con ambas campañas. No se consultó 2025/26 para el entrenamiento. Los historiales de los clubes se reinician al comenzar cada temporada.
- Para fueras, bloqueados, paradas y bandas se emitieron predicciones progresivas con ambos cortes estrictos de fecha y jornada. Los 937 ajustes se registraron antes de la puntuación. No se entrenó con información del mismo partido ni se cambiaron hiperparámetros tras la prueba.
- La plantilla comparada usa las previsiones archivadas de la V2 activa. Se comprobó que se mantienen 727 aciertos de 1X2, 125 de marcador principal y 370 de top 3. Los goles y expulsiones son controles sin cambios. No se entrenaron mercados de jugadores.
- 10.000 remuestreos pareados por fechas, semilla 2627. Los intervalos no corrigen multiplicidad ni el uso previo de esta muestra. Se necesitan al menos 300 pares futuros y otra autorización antes de considerar una promoción. No se cambió la aplicación, las tareas, V2 ni los registros anteriores.
- Los modelos binarios de trabajo y las previsiones individuales se conservan en el directorio privado local. En el repositorio se incluyen código, parámetros, huellas, resúmenes y cortes sin observaciones de proveedores. El commit e274915 congela el diseño antes de puntuar.

## Reproducción en una copia aislada con las fuentes locales autorizadas

Instalar las dependencias de requirements.txt del experimento en un entorno separado. Ejecutar desde la raíz en una copia con la base histórica local y los archivos congelados de V2. Los pasos de escritura requieren directorios de modelos y resultados de destino nuevos. No sobrescribir los archivos de la evaluación cerrada.

1. `python -m modelo_europa.v2.paso15.x73.especialistas`
2. `python -m modelo_europa.v2.paso15.x73.progresivo`
3. `python -m modelo_europa.v2.paso15.x73.comparar`
4. `python -m unittest modelo_europa.v2.paso15.x73.test_x73 modelo_europa.v2.paso15.x73.test_resultados`
