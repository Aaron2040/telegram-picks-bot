# LuckyGuy | Comparación de V2 y los cuatro retadores

**Corte histórico del 22 de diciembre de 2026.** Informe del 25 de diciembre de 2026, UTC. Diez ligas, 87 fechas y los mismos 1.320 partidos de la temporada 2026/27 desde la jornada 2. Los resultados proceden de las predicciones y las matrices archivadas. Se verificaron las identidades, los cortes temporales, la referencia V2 y las métricas por encuentro. No se entrenó ni se activó ninguna variante.

[Abrir informe interactivo](informe.html) | [Comparación por partido y modelo](partidos.csv) | [Resumen por liga y confianza](grupos.csv) | [Protocolo vigente](../experimentos.md)

## Decisión

Mantener V2 en producción y R1 en paralelo. **Ningún retador superó los 370 aciertos de V2 en el top 3.** R1 conservó los mismos tres marcadores en el mismo orden y obtuvo la menor pérdida del marcador. Su intervalo todavía incluye cero. R2, R3 y R4 incumplieron el filtro histórico y permanecen descartados. El registro paralelo de R1 contiene 120 pronósticos previos al inicio, con 0 pares resueltos de los 300 nuevos requeridos al consultar el registro. Los 1.320 históricos no cuentan para esa validación.

## Resultados emparejados

En 1X2 se puntúa el signo favorito. En top 1 y top 3 se comprueba si el marcador real fue el primero o estuvo entre los tres primeros. El log loss evalúa la probabilidad asignada al resultado observado. El RPS mide el error de las probabilidades acumuladas de local, empate y visitante. Para ambas pérdidas y el RPS es preferible un valor menor.

| Modelo | 1X2 | Top 1 | Top 3 | Log loss 1X2 | Log loss marcador | RPS |
|---|---:|---:|---:|---:|---:|---:|
| V2 | 727 (55,08 %) | 125 (9,47 %) | 370 (28,03 %) | 0,968361 | 3,086100 | 0,198377 |
| R1 | 727 (55,08 %) | 125 (9,47 %) | 370 (28,03 %) | 0,968361 | 3,080827 | 0,198377 |
| R2 | 724 (54,85 %) | 123 (9,32 %) | 361 (27,35 %) | 0,970069 | 3,089953 | 0,198832 |
| R3 | 727 (55,08 %) | 128 (9,70 %) | 366 (27,73 %) | 0,969975 | 3,087181 | 0,198514 |
| R4 | 728 (55,15 %) | 128 (9,70 %) | 363 (27,50 %) | 0,968746 | 3,085254 | 0,198348 |

### Qué enseñó cada prueba

- **V2 activa.** El marcador procede de la mezcla de goles de V2 y el Híbrido, con pesos de 75 % y 25 %. El 1X2 usa la rama con datos UEFA y temperatura 0,8. La simulación reescala el marcador al 1X2. Esto permite que dos pantallas asignen diferentes probabilidades a una misma celda.
- **[R1.1, matriz única](../r1/resultado/INFORME.md).** Impone la coherencia entre el 1X2, los marcadores y las escenas, protegiendo los tres primeros marcadores y su orden. Dio más probabilidad al resultado observado en 780 partidos y menos en 540. Por construcción, no puede ganar aciertos de top 3 respecto a V2.
- **[R2.1, once probable](../r2/resultado/INFORME.md).** Mezcló escenarios de titularidad. Solo modificó 401 pronósticos con evidencia suficiente. En esos partidos el top 3 pasó de 115 a 106 aciertos. Queda por evaluar la información adicional de alineaciones oficiales capturadas antes del encuentro.
- **[R3.1, Dixon-Coles](../r3/resultado/INFORME.md).** Ajustó cuatro marcadores bajos. Bajó de 913 a 823 pronósticos principales de 1-1, pero la lista perdió cuatro aciertos y el log loss 1X2 empeoró.
- **[R4.1, minuto a minuto](../r4/resultado/INFORME.md).** Cambió las tasas según tramo, marcador y expulsiones. Sumó cinco aciertos de top 3 en los partidos que acabaron teniendo expulsiones en campo y perdió doce en los demás. Las expulsiones reales se conocieron después y no pueden servir para elegir el modelo antes del inicio.

| Frente a V2 | Cambió la composición del top 3 | Nuevos aciertos | Aciertos perdidos | Diferencia neta | Top 3 desde noviembre sobre 557 |
|---|---:|---:|---:|---:|---:|
| V2 | — | — | — | — | 161 |
| R1 | 0 | 0 | 0 | 0 | 161 |
| R2 | 114 | 9 | 18 | −9 | 152 |
| R3 | 137 | 7 | 11 | −4 | 157 |
| R4 | 396 | 25 | 32 | −7 | 159 |

En 405 encuentros el marcador real figuró entre las tres opciones de al menos uno de los cinco modelos. Incluso si se pudiera elegir retrospectivamente qué lista completa usar en cada partido, la cobertura sería 405/1.320 (30,68 %). Es un límite descriptivo para seleccionar una lista ya existente. No es una predicción alcanzada ni limita un futuro modelo que genere nuevas combinaciones.

### Incertidumbre frente a V2

Intervalos del 95 % de la diferencia retador menos V2. Se reutilizan los 10.000 remuestreos emparejados por fechas completas de cada informe. La columna top 3 se expresa en puntos porcentuales. Las diferencias numéricas menores a 10⁻¹² se presentan como cero.

| Modelo | Top 3 | Log loss 1X2 | Log loss marcador |
|---|---:|---:|---:|
| R1 | 0 a 0 | 0 a 0 | −0,011710 a +0,001317 |
| R2 | −1,469 a +0,002 | −0,000656 a +0,004373 | +0,000396 a +0,007581 |
| R3 | −0,992 a +0,403 | +0,000384 a +0,003053 | −0,000650 a +0,002965 |
| R4 | −1,675 a +0,565 | −0,000705 a +0,001550 | −0,006807 a +0,005209 |

El intervalo del log loss del marcador de R2 y el del 1X2 de R3 están enteramente del lado desfavorable. Ninguna reducción de pérdida está respaldada por un intervalo enteramente favorable. Las pequeñas diferencias de aciertos no acreditan una mejora estable.

## Empates

Hubo **307 empates en 1.320 partidos (23,26 %)**. Ningún modelo eligió la X como favorita en el 1X2. Un 1-1 puede ser el marcador individual más probable y aun así sumar menos que todos los marcadores de victoria local juntos. La probabilidad publicada de X en V2 alcanzó un máximo de 29,55 %. Al estar por debajo de un tercio, siempre hubo otro signo con mayor probabilidad.

| Modelo | Empates esperados por 1X2 | Brier X ↓ | AUC X ↑ | X favorita | 1-1 principal | Marcador de empate acertado en top 3 / 307 | Top 3 sin empate / 1.013 |
|---|---:|---:|---:|---:|---:|---:|---:|
| V2 | 273,8 | 0,17708 | 0,573 | 0 | 913 | 115 | 255 |
| R1 | 273,8 | 0,17708 | 0,573 | 0 | 913 | 115 | 255 |
| R2 | 273,6 | 0,17724 | 0,571 | 0 | 908 | 115 | 246 |
| R3 | 269,2 | 0,17762 | 0,561 | 0 | 823 | 114 | 252 |
| R4 | 273,4 | 0,17735 | 0,567 | 0 | 1.008 | 120 | 243 |

El Brier de empate es el promedio del error cuadrático entre la probabilidad de X y si ocurrió. El AUC mide con qué frecuencia se asigna mayor probabilidad de X a un empate real que a un partido sin empate, dando medio punto a las igualdades. Un AUC de 0,573 revela una separación limitada. La probabilidad media de V2 fue del 20,74 %. En el quinto de partidos con más probabilidad de X empataron 73/264 (27,65 %), frente a 41/264 (15,53 %) en el quinto inferior.

### Dónde aparece el desfase

| Confianza original | N | Empates reales | Matriz de marcadores V2 | Rama UEFA previa a la calibración | 1X2 publicado |
|---|---:|---:|---:|---:|---:|
| Alta | 235 | 29 | 41,9 | 41,9 | 33,5 |
| Media | 347 | 85 | 79,1 | 79,2 | 69,9 |
| Baja | 738 | 193 | 184,5 | 184,6 | 170,4 |
| Total | 1.320 | 307 | 305,5 | 305,7 | 273,8 |

Las tres últimas columnas suman probabilidades, por eso admiten decimales. Son pasos de la misma V2. La temperatura 0,8 reduce en 31,9 la suma de empates de la rama UEFA. El cambio conserva el orden de los tres signos, así que retirarlo tampoco convertiría la X en favorita. La suma global casi correcta de la matriz esconde errores de distinto signo según la confianza.

### El problema concreto del top 3

| Marcador | Veces que ocurrió | Veces que V2 lo incluyó | Aciertos top 3 V2 | Frecuencia esperada en la matriz V2 |
|---|---:|---:|---:|---:|
| 0-0 | 70 | 14 | 1 | 73,6 |
| 1-1 | 121 | 1.180 | 113 | 141,4 |
| 2-2 | 92 | 15 | 1 | 71,2 |
| 3-3 o superior | 24 | 0 | 0 | 19,3 |

La matriz anticipó aproximadamente la frecuencia del 0-0, aunque pocas veces lo situó en los tres primeros puestos. En 81 de los 92 empates 2-2, ese marcador ocupó las posiciones 6 a 10. Mover únicamente el tercer y cuarto puesto dejaría fuera a esos 81. En los 1.320 partidos, el resultado real quedó en los puestos 4 o 5 en 212 casos. V2 concedió de media 30,04 % de probabilidad a sus tres opciones y acertó el 28,03 %.

## Qué probar después, por orden

Estas propuestas quedan sin entrenar. Cada una exige una entrada previa en el protocolo y se mide por separado frente a la misma V2.

1. **Top 3. Modelar la variación del total de goles.** Mantener la media prevista por V2 y el reparto esperado entre local y visitante. Sustituir únicamente la distribución Poisson del total por una binomial negativa con un parámetro común de dispersión estimado cronológicamente. Repartir cada total entre los equipos según sus proporciones actuales. La hipótesis es que la variación de ritmo puede ayudar a distinguir partidos cerrados y abiertos. Comprobar la frecuencia, el puesto y el acierto del 0-0, 1-1 y 2-2, junto con el coste en marcadores de victoria. Puede aumentar la masa en los extremos y perder otros marcadores. Una alternativa posterior es estimar dependencia entre los dos conteos con un Poisson bivariado, ensayado por separado. [Karlis y Ntzoufras](https://doi.org/10.1111/1467-9884.00366) estudian la dependencia y los empates.
2. **1X2. Estimar el empate por separado.** Predecir la probabilidad de X con una regresión regularizada que utilice la diferencia de fuerza y el total de goles esperados antes del inicio. Conservar la proporción local/visita de V2 para repartir la probabilidad restante. El top 3 se mantiene fijo en este ensayo para aislar el 1X2. Medir log loss 1X2, Brier de X, AUC, calibración por confianza, cuántas X elige y cuántas de ellas acierta. Evitar cupos y umbrales que obliguen a pronosticar empates. [Turner, Firth y Robertson](https://www.r-project.org/conferences/useR-2013/docs/useR2013_abstract_booklet.pdf#page=84) explican cómo modelar la relación entre fuerza relativa y empate.
3. **Señal externa para el marcador.** Si existen cuotas prepartido de ambos lados de la misma línea de 2,5 goles, capturadas antes de emitir, calcular la probabilidad sin margen y probarla solo como señal del total esperado. Deben coincidir partido, línea y hora de captura. Comparar las dos versiones en la misma muestra cubierta y publicar su tamaño. Los datos 1X2 por sí solos no identifican el total. El ensayo A del protocolo se mantiene aparte y requiere dos casas y 100 pares históricos válidos. [Egidi, Pauli y Torelli](https://statmod.org/smij/Vol18/Iss5-6/Egidi/Abstract.html) estudian la combinación de datos históricos y cuotas. La versión propuesta para 2,5 goles queda por validar.
4. **Información del día de partido.** Cuando existan dos onces oficiales con hora verificable, estudiar la diferencia entre el potencial ofensivo de los titulares confirmados y el del once previsto. Mantener la emisión original y registrar otra después del anuncio. Comparar con la referencia del mismo momento y excluir futbolistas sin historial suficiente. Este ensayo requiere nuevas capturas y difiere de la incertidumbre simulada de R2.

### Cuándo promover una propuesta

Mantener los 1.320 casos como filtro de descarte, dejar fuera la fecha del encuentro al ajustar y respetar la hora real de publicación de la información previa. Con R1 en paralelo quedan como máximo dos plazas. Exigir 300 pares nuevos o más, un intervalo del 95 % por fechas íntegramente bajo cero para la diferencia de al menos una pérdida, sin empeorar la otra ni bajar el top 3. Si se cumple, presentar los resultados y esperar confirmación. No repetir temperaturas, Dixon-Coles ni las versiones descartadas sobre esta muestra.
