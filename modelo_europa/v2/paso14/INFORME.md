# V2 combinada de LuckyGuy

La versión predeterminada conserva los cinco marcadores exactos y las estadísticas de V2. Para local, empate y visitante usa la estimación de V2 entrenada con 324 partidos de las fases de liga de Champions, Europa League y Conference League. Las dobles oportunidades se calculan con ese mismo 1X2. El Híbrido queda disponible para comparar.

## Evaluación sobre los mismos partidos

Se cruzaron liga, jornada, fecha y ambos clubes. La muestra contiene 1.320 partidos finalizados de diez ligas desde la segunda jornada de 2026/27 hasta el 22 de diciembre de 2026. Se excluyeron los 120 programados. Son pronósticos reconstruidos con datos anteriores a cada encuentro. La elección de la combinación se hizo conociendo estos resultados, por lo que falta validarla en jornadas nuevas.

| Modelo | Marcador real entre los tres primeros | Ganador o empate |
|---|---:|---:|
| V2 anterior | 370 (28,03 %) | 721 (54,62 %) |
| V2 con UEFA | 365 (27,65 %) | 727 (55,08 %) |
| **V2 combinada** | **370 (28,03 %)** | **727 (55,08 %)** |

La combinación recupera cinco marcadores respecto a V2 con UEFA y seis signos respecto a V2 anterior. El primer marcador acertó en 125 de 1.320 casos (9,47 %). La distribución de los marcadores y las escenas responde a la V2 anterior. Como el 1X2 se calcula por separado, las frecuencias de victoria de las escenas pueden diferir de las probabilidades 1X2 del panel.

## Entrenamiento adicional

Se ensayaron dos grupos de variables y tres intensidades de regularización. El primero recalibra las estimaciones originales de gol. El segundo incorpora el rendimiento relativo en goles, remates, tiros al arco, córners, empates y descanso en hasta diez partidos previos. Se da más peso a los recientes. Los ajustes se entrenan con meses anteriores, excluyendo en la propia liga jornadas iguales o posteriores a la que se predice. En la estimación de goles se usa Poisson y para el signo se estima el empate y, si hay ganador, la victoria local.

| Ensayo | Aciertos en los tres primeros | Aciertos 1X2 |
|---|---:|---:|
| Sin ajuste adicional | 370 | 727 |
| Calibración 40 | 359 | 720 |
| Calibración 160 | 359 | 725 |
| Calibración 640 | 370 | 725 |
| Forma y remates 40 | 356 | 721 |
| Forma y remates 160 | 358 | 719 |
| Forma y remates 640 | 354 | 725 |

La pérdida logarítmica entre septiembre y noviembre seleccionó «Forma y remates 640» para el marcador y «Forma y remates 40» para el signo. En los 251 encuentros de diciembre, el primer ajuste bajó de 73 a 70 aciertos entre los tres marcadores y el segundo subió de 125 a 126 aciertos 1X2. Ningún ajuste superó la referencia en el conjunto de la temporada. Se conservan los parámetros de las dos versiones originales.

- [Predicciones y resultados por encuentro](resultados/pronosticos.csv)
- [Ensayos completos y pérdidas logarítmicas](resultados/ensayos.csv)
- [Modelo para la Mini App](resultados/panel.json)
