# Protocolo de investigación de LuckyGuy

Registro UTC 2026-12-24T21:21:11.900734Z. Los 1.320 partidos previos solo filtran hipótesis. Se mantiene la V2 combinada calibrada, con su top 3 original. No se seleccionan parámetros en esa muestra. Ningún ensayo altera la aplicación ni promueve un modelo automáticamente.

## Regla común

Antes de evaluar, registrar una única modificación, el código y su versión. El filtro retrospectivo exige predicciones anteriores a cada encuentro y las mismas fechas para los dos brazos. Se descarta si aumenta la pérdida logarítmica 1X2 o desciende el top 3. Si no hay datos para evaluarlo se mantiene pendiente. No se reconstruyen horarios de publicación ausentes.

El segundo filtro admite hasta tres retadores simultáneos. La primera emisión válida de cada versión se conserva. Usar solo partidos nuevos con resultado adjudicado y las dos previsiones previas. Se exige un mínimo de 300 pares y que el extremo superior del intervalo del 95 % para la pérdida del retador menos la del activo quede por debajo de cero, sin bajar el top 3. Remuestreo de 10.000 bloques de fechas UTC completas con reemplazo y semilla fija. La salida es una recomendación para revisión, nunca un cambio de producción.

## Orden y registro previo

| ID | Hipótesis y única variable | Métrica y condición adicional | Estado inicial |
|---|---|---|---|
| A | Mezclar 80 % del 1X2 activo con 20 % de la mediana sin margen disponible al emitir, sin cambiar marcadores | Regla común. Al menos dos casas en cada observación y 100 pares históricos anteriores al inicio para el filtro | Pendiente. Ningún partido liquidado con cuota previa válida |
| B | Aumentar conjuntamente el peso del bloque de disponibilidad del once confirmado y las ausencias nominales | Regla común. Exige dos onces y bajas capturados antes del inicio. Fijar el peso en acta previa al ensayo | Pendiente |
| C | Añadir el árbitro exclusivamente al pronóstico auxiliar de faltas y tarjetas | MAE por conteo emparejado. Sin efecto en el 1X2 y sin posibilidad de aprobar un cambio del modelo principal por esa sola vía | Pendiente |
| D | Añadir la interacción de carga de copa entre semana con distancia a las plazas en disputa | Regla común. Esperar a jornadas de final de temporada con puntos y calendario verificados | Pendiente |
| E | Añadir una única variable de declaraciones públicas anteriores al partido | Regla común. Exige 300 encuentros distintos con autor, enlace, texto y captura UTC | Pendiente |

## Ensayos anteriores excluidos

Se excluyen forma de diez partidos, historial entre rivales, descanso, temperaturas alternativas, factor de liga, matriz ajustada como lista de marcadores y reentrenamiento mensual. El último cambio redujo de 370 a 362 los aciertos top 3 en la referencia aportada. El análisis de importancia quedó inconcluso. Los rechazos posteriores se registran en eventos de solo anexado con su motivo y fecha. No se reutilizan los mismos datos para buscar variantes de los experimentos rechazados.

## Complemento de simulación · 2026-12-24T21:48:51.133667Z

**Propuesta R2 pendiente de confirmación.** Esta anotación no abre un retador ni permite ajustar un parámetro. Sigue activa la V2 combinada con temperatura 0,8 y 100.000 simulaciones. Los anteriores 1.320 partidos solo sirven para descartar. La iniciativa A sigue esperando observaciones. Se comparte un máximo de tres retadores entre ambos programas.

### Limitación conocida y orden

El top de marcadores usa la matriz del paso 9. El 1X2 emplea la salida UEFA del paso 14 y la temperatura del paso 15. Las escenas se muestrean de una matriz reescalada al 1X2. Por eso el porcentaje de una celda en la lista puede diferir de su frecuencia en las escenas. La asignación de minutos y posiciones es ilustrativa. Se difiere R1 hasta después de R2 y R3. R4 se mantiene al final, sujeto a la verificación de minutos de goles y expulsiones con identidad de equipo y secuencia de eventos.

### R2 · Una variable, la incertidumbre del once

**Hipótesis.** La mezcla de escenarios de titulares plausibles puede reducir la pérdida logarítmica al anticipar rotaciones con suficiente historial. Sincronizar el pronóstico con la publicación de un once confirmado podría reducirla otra vez. La estimación se comparará contra el activo congelado, nunca contra una versión posterior.

**Datos disponibles.** En 1.320 partidos desde J2 se pudieron vincular 41.320 actuaciones por liga, fecha y ambos equipos. De ellas 411 traen otra jornada. Excluir esos conflictos hasta conciliarlos deja 1.307 partidos completos y 40.909 actuaciones. Hay 40.906 registros con minutos y 40.679 con posición. Los onces reconstruidos de las fichas finales sirven para entrenar la identificación de titulares en fechas posteriores. No equivalen a una captura prepartido. Al corte no hay onces oficiales con hora anterior al inicio. Mantener separados los identificadores de club, jugador, temporada y fecha. No imputar ausencias, lesiones, goles ni minutos dudosos.

**Antes del once.** Fijar el corte al emitir la previa de ambos modelos, siempre antes de la fecha del partido. Para cada jugador con participación reciente, estimar la probabilidad de titularidad con las doce últimas convocatorias observables del equipo, ponderación temporal 0,72 por partido como en previa_equipos.profile y ajuste por posición. Un partido sin ficha no prueba que un jugador estuviera lesionado. Condicionar por bajas nominales solo si están confirmadas a esa hora. Considerar clave al titular probable que haya iniciado al menos seis de los últimos doce. No derivar la convocatoria de las estadísticas del encuentro objetivo.

**Un solo cambio.** Estimar con los partidos previos el ajuste del ataque y defensa en presencia de distintos titulares. Usar como referencia las intensidades base congeladas y regularización compartida por posición. Controlar por rival y localía mediante la referencia. Requerir al menos cinco titularidades y cinco partidos sin ser titular con fichas completas para estimar un contraste individual. Si falla la cobertura, conservar la contribución base y señalar la falta de evidencia. No presentar esa decisión como un efecto medido de cero. No incluir el cociente de xG del ejemplo del 26 como coeficiente de un jugador.

**Escenarios.** Generar onces compatibles con roles y un portero por lado, sin jugadores duplicados. Mezclar las matrices de goles de cada escenario por sus pesos normalizados, sin aumentar el presupuesto total de simulaciones. Mantener la transformación activa para cada salida y la temperatura actuales. No probar simultáneamente una nueva mezcla de mercado, una unificación de matrices ni correcciones de empates. El peso por escenario debe ser independiente del resultado final.

**Con el once.** Al recibir dos onces oficiales completos con hora de captura UTC y fuente verificable, añadir otra emisión antes del inicio. Se requerirán 22 identificadores comprobados y un inicio que coincida. Si ya hay una emisión para el momento y la versión, no se modifica. Si llega tarde, registrar el motivo de exclusión. Los datos del propio día se limitan a los explícitamente admitidos por el protocolo. No usar las estadísticas reales de los jugadores del encuentro para producir esta previsión.

**Medición.** Separar las cohortes «antes del once» y «con el once». Para la segunda, comparar también con la primera sobre el mismo subconjunto. Medir log loss de marcador y 1X2, RPS, acierto top 1, top 3, calibración por liga y confianza, cobertura y partidos excluidos. Medir además la probabilidad de titularidad con Brier. No contar dos veces un mismo partido para alcanzar el mínimo. Conservar las probabilidades originales de la matriz completa o sus parámetros reproducibles, las ternas y los cortes. No derivar log loss del marcador a partir de cinco marcadores truncados.

**Decisión previa a cualquier uso.** Filtro histórico por fechas. Si empeora una pérdida o el top 3, descartar y dejar constancia sin repetir con esa muestra. Donde no haya capturas prepartido, no validar «con el once» retrospectivamente. Para cada salida candidata, exigir al menos 300 partidos nuevos pareados, IC del 95 % por remuestreo de fechas UTC para retador menos activo, extremo superior negativo en al menos una de las dos pérdidas y la otra sin empeorar, además de top 3 no inferior. Mantener también la exigencia anterior de mejora 1X2 para el programa A–E. Fechas completas con reemplazo, 10.000 réplicas, semilla 20261224, sin modificar el número de escenas. Si supera los filtros, presentar la tabla y solicitar autorización expresa antes de promover, versionar, actualizar las referencias y dejar un interruptor de vuelta. Si falla, desactivar y documentar. No hacer búsquedas adicionales con los mismos partidos.

[Diagnóstico ilustrativo de Aston Villa–Leeds](resultados/previa_26/INFORME.md) · [Disponibilidad por jugador](resultados/previa_26/plantillas.csv)

## R2.1 · Autorización de entrenamiento y diseño cerrado · 2026-12-24T21:52:23.466080Z

El usuario autoriza el entrenamiento de R2, la comparación con V2 y la entrega de resultados antes de R3. Sigue prohibido cambiar el activo. Se conserva todo el protocolo anterior. La autorización sustituye el estado de propuesta pendiente de la sección previa.

- Una comparación retrospectiva de los 1.320 finalizados desde J2. Se usan las dos intensidades congeladas, sin volver a ajustar V2. Cada corte excluye la fecha completa y jornadas iguales o posteriores dentro de la liga. J1 solo aporta historial del once por carecer de previsión V2 de referencia. Las actas inconsistentes no entran en el ajuste individual.
- Los onces se generan con las doce últimas fichas completas anteriores de cada club. Se ponderan por 0,72 elevado a la antigüedad en encuentros. Se combinan los bloques de portero y defensa con mediocampo y ataque de formaciones iguales. Si una permuta repite jugadores, se conserva la formación original. Clave significa seis o más titularidades en la ventana. Se informa también de la probabilidad empírica de participar. Sin parte nominal fechado no se supone una baja.
- Ajuste Poisson de goles sobre la intensidad de marcador de V2 como referencia fija. Se estiman contribuciones al ataque del propio equipo y a los goles que concede, simultáneamente, por liga y club. Se exige un mínimo de cinco titularidades y cinco no titularidades anteriores con dos onces completos y pronóstico previo. Cada indicador de titularidad se centra con la frecuencia anterior del club. Se fija penalización 12 sobre los coeficientes y 12 sobre las desviaciones de la media de su grupo posicional, sin buscar hiperparámetros. Sin contraste se mantiene la referencia. No se estiman efectos causales.
- Se aplica el mismo cambio logarítmico a las dos ramas. Mezcla exacta de matrices Poisson sobre los escenarios de once, sin añadir simulaciones. Se calibra el 1X2 solo después de mezclar, a temperatura 0,8. Se comparan las dos pérdidas y el top 3 en todos los pares, con el subconjunto modificado solo como diagnóstico. Se informa de top 1, signo, RPS, Brier, calibración y remuestreo pareado por fecha. Sin capturas válidas, la cohorte con once confirmado queda sin medir.
- Si empeora alguna pérdida o cae el top 3, cerrar R2.1 sin desplegarla. Superar el filtro histórico solo permite la fase prospectiva, nunca el reemplazo. R3 queda en espera.

## R2.1 descartado en el filtro histórico | 2026-12-24T22:00:58.992839Z

El ajuste por onces probables empeoró las dos pérdidas y redujo los aciertos del top 3. La comparación utiliza exactamente los mismos 1.320 encuentros que la referencia de la jornada 2 en adelante. Diferencia calculada como R2 menos V2. Los intervalos se obtuvieron con 10.000 remuestreos pareados de las 87 fechas.

| Métrica | V2 activa | R2.1 | IC 95 % de la diferencia |
|---|---:|---:|---:|
| 1X2 | 727 | 724 | −0,8065 a +0,3516 pp |
| Top 1 | 125 | 123 | −0,7194 a +0,3971 pp |
| Top 3 | 370 | 361 | −1,4685 a +0,0016 pp |
| Log loss 1X2 | 0,968361 | 0,970069 | −0,000656 a +0,004373 |
| Log loss del marcador | 3,086100 | 3,089953 | +0,000396 a +0,007581 |
| RPS | 0,198377 | 0,198832 | −0,000256 a +0,001218 |

En 401 encuentros cambió la distribución. En 114 cambió la composición del top 3, recuperando 9 marcadores y perdiendo 18. Las 13 fichas con jornada contradictoria se excluyeron del historial de jugadores. Sus partidos siguen en la evaluación de ambos. No hay onces oficiales ni bajas nominales con captura previa para esta muestra. La parte con once oficial queda sin evaluar.

Se cierra R2.1 sin activar ni registrar emisiones en paralelo. No repetir el ajuste con los mismos partidos. V2, Híbrido, la Mini App y el registro previo permanecen intactos. R3 queda pendiente. La lista de marcadores y las escenas mantienen sus matrices distintas. R1 queda para más adelante.

[Informe](r2/resultado/INFORME.md) | [Detalle por partido](r2/resultado/partidos.csv) | [Resultados numéricos](r2/resultado/resumen.json)

## R3.1 | Dixon-Coles para resultados bajos | 2026-12-24T22:39:23.955622Z

El usuario autoriza el entrenamiento y la comparación de R3 con V2 antes de R1. Este ensayo queda aislado del servicio y del registro de emisiones. R2.1 continúa descartado.

**Hipótesis.** La dependencia entre los goles del local y el visitante en los cuatro marcadores bajos podría mejorar la probabilidad del marcador exacto o del 1X2, manteniendo la otra pérdida y el top 3. Solo se añade rho. No se entrena de nuevo el núcleo, no se cambia la temperatura, no se altera el número de simulaciones y no se incorporan los ajustes de R2.

**Diseño fijado antes de evaluar.** Los mismos 1.320 cruces de 2026/27 desde la segunda jornada y su referencia congelada. Un parámetro compartido entre ligas para cada corte, estimado solo con fechas anteriores, excluyendo además jornadas iguales o posteriores de la propia liga. Los números de jornadas no se equiparan entre ligas independientes. J1 carece de referencia V2 y no informa el ajuste. La estimación usa únicamente la verosimilitud del marcador en la rama de goles. Se maximizan los logaritmos de los factores Dixon-Coles con regularización normal centrada en cero y desviación 0,10, fijada para estabilizar los primeros cortes con pocas observaciones y sin buscar alternativas en esta muestra. Sin información, rho vale cero. Se restringe a factores positivos y se comprueba la validez para las dos intensidades del partido sin usar su resultado.

Para intensidades local h y visitante a se multiplica 0-0 por 1−haρ, 0-1 por 1+hρ, 1-0 por 1+aρ y 1-1 por 1−ρ. Se preservan las marginales de goles y las demás celdas. [Referencia de la corrección](https://opisthokonta.net/?p=890). La regularización es una decisión de este ensayo. Se aplica el mismo rho a la rama de marcadores y a la matriz UEFA antes de sumar los tres signos y aplicar la temperatura 0,8. No se favorece la X ni se limita el 1-1. R1 queda pendiente y las escenas permanecen intactas.

**Criterio.** Comparar las dos pérdidas logarítmicas, RPS, 1X2, top 1, top 3, calibración, empates y cuatro marcadores afectados. Para R3 menos V2, intervalos descriptivos del 95 % mediante 10.000 réplicas pareadas por fecha completa y semilla 20261224. Si aumenta una pérdida o baja el top 3 en los 1.320, se descarta esta versión sin repetir la muestra. El tramo desde noviembre y las ligas solo dan contexto. El filtro histórico no puede aprobar una sustitución. Siguen vigentes 300 partidos nuevos registrados, intervalo del 95 % estrictamente bajo cero en al menos una pérdida sin empeorar la otra ni el top 3, y autorización explícita para promover. R1 requiere una instrucción posterior.

Versión cerrada de [R3.1](r3/entrenar.py) antes del cálculo, con [huellas del código probado](r3/version.json) y nueve pruebas sintéticas superadas. Registro UTC 2026-12-24T22:41:46.782128Z.

## R3.1 descartado en el filtro histórico | 2026-12-24T22:42:51.836463Z

El ajuste de los cuatro marcadores bajos obtuvo tres aciertos adicionales en la primera opción, pero perdió cuatro en el top 3 y aumentó ambas pérdidas. Las 52 pruebas pasaron y la auditoría de las 1.320 matrices y ternas confirmó los resultados.

| Métrica | V2 activa | R3.1 | IC 95 % para R3 menos V2 |
|---|---:|---:|---:|
| Signo | 727 | 727 | 0 pp |
| Top 1 | 125 | 128 | −0,6983 a +1,2850 pp |
| Top 3 | 370 | 366 | −0,9915 a +0,4026 pp |
| Log loss 1X2 | 0,968361 | 0,969975 | +0,000384 a +0,003053 |
| Log loss del marcador | 3,086100 | 3,087181 | −0,000650 a +0,002965 |
| RPS | 0,198377 | 0,198514 | +0,000024 a +0,000270 |

R3 modificó la primera opción en 129 partidos y la composición del top 3 en 137. El 1-1 pasó de 913 a 823 primeras opciones. El favorito 1X2 nunca cambió. Hubo 307 empates y ningún modelo eligió la X como favorita. En los 557 encuentros desde noviembre, el top 3 también bajó, de 161 a 157.

Se cierra R3.1 sin emisiones en paralelo, promoción ni otra variante sobre esta muestra. Se mantiene la V2 activa. R1 queda pendiente hasta que el usuario revise los resultados.

[Informe](r3/resultado/INFORME.md) | [Comparador](r3/resultado/comparador.html) | [Cortes de estimación](r3/resultado/cortes.csv) | [Resumen](r3/resultado/resumen.json)

## R1.1 | Matriz única con orden protegido | 2026-12-24T22:48:00.999760Z

El usuario autoriza probar R1 en el laboratorio antes de pasar a R4. V2 sigue congelada. No se inicia R4. Se mantiene el descarte de R2.1 y R3.1. En la fase 5 el reescalado proporcional como lista perdió cuatro aciertos del top 1 y uno del top 3 desde noviembre. No se vuelve a ensayar esa lista.

**Hipótesis y única intervención.** Una proyección de mínima divergencia relativa puede hacer coherentes las salidas y mejorar la probabilidad del marcador real sin sacrificar los aciertos de la lista. Para cada partido se construye una distribución Q de 24 × 24 que minimiza KL(Q || P), donde P es la matriz de marcadores congelada. Se exige que las masas de victoria local, empate y victoria visitante coincidan con la V2 UEFA calibrada a temperatura 0,8. Se conserva el orden de las tres primeras celdas de P y su precedencia ante todas las demás. Se fija una separación relativa de 1e−7 para desempate numérico. La optimización utiliza exclusivamente las previsiones previas. No se ajustan coeficientes con resultados, no se cambia la V2, no se restringe el 1-1 ni se fuerza la X. Una vez obtenida Q, todas las salidas se calculan de ella. No hay ordenación correctiva posterior.

**Alcance.** El diseño conserva por construcción las tasas 1X2, top 1 y top 3. La variable de interés es la pérdida logarítmica del marcador y se audita la coherencia. Las sumas por signo de Q, los cinco primeros marcadores, más o menos 2,5 goles, ambos anotan y el muestreo de escenas provienen de la misma distribución. Se mantiene el límite de 100.000 escenarios por partido. Los minutos de las escenas siguen siendo ilustrativos. Se conserva la separación entre probabilidades exactas y frecuencias de muestreo. Se informará también del cambio de goles medios. Como referencia descriptiva de los dos eventos binarios se usan las sumas de la distribución de las escenas de V2, identificadas como derivadas.

**Prueba y decisión.** Una ejecución en los 1.320 pares congelados desde J2 de 2026/27. Se comprueban cortes, identidades y referencia antes de medir. Sin datos del día ni posteriores para calcular Q. Si algún par no se puede unificar, no se omite y falla el filtro. Intervalos de R1 menos V2 con remuestreo por fechas completas, semilla 20261224 y 10.000 réplicas. Las diferencias absolutas inferiores a 1e−12 se consideran redondeo numérico. Se descarta si empeora una pérdida, cae el top 1 o el top 3, o falla la coherencia. El tramo desde noviembre es descriptivo. Si supera el filtro solo puede quedar en evaluación paralela, nunca como activo. Se mantiene el límite de tres retadores y el requisito de 300 pares nuevos, intervalo del 95 % íntegramente negativo en al menos una de las pérdidas sin empeorar la otra ni perder top 3 y autorización posterior. La muestra histórica nunca cuenta para esa aprobación.

Versión cerrada de [R1.1](r1/evaluar.py) antes del cálculo, con [huellas del código](r1/version.json) y diez pruebas sintéticas superadas. Registro UTC 2026-12-24T22:50:38.889886Z.

## R1.1 supera el filtro histórico y queda en evaluación paralela | 2026-12-24T22:53:21.754096Z

Ningún cambio en V2 ni en la Mini App. La referencia se conserva para 1X2, top 1 y top 3 por construcción. Se verificaron 1.320 pares de 87 fechas y 132.000.000 de marcadores simulados. Los intervalos usan 10.000 réplicas por fechas de R1 menos V2.

| Indicador | V2 | R1.1 | IC 95 % de la diferencia |
|---|---:|---:|---:|
| 1X2 | 727 | 727 | 0 pp |
| Top 1 | 125 | 125 | 0 pp |
| Top 3 | 370 | 370 | 0 pp |
| Log loss 1X2 | 0,968361 | 0,968361 | 0 al redondear |
| Log loss del marcador | 3,086100 | 3,080827 | −0,011710 a +0,001317 |
| RPS | 0,198377 | 0,198377 | 0 al redondear |

La menor pérdida del marcador es descriptiva. El intervalo incluye cero. El margen entre los dos primeros marcadores quedó por debajo de 0,01 puntos porcentuales en 461 encuentros, frente a siete en V2. Es una limitación del orden protegido.

El registro paralelo de R1.1 se mantiene separado del registro original. Tiene interruptor propio. Solo se usan previsiones previas con inicio confirmado y se guarda una emisión por identidad. Los 1.320 históricos quedan excluidos de los 300 pares nuevos exigidos. La comparación de ambas pérdidas emplea una tolerancia de 1e−12 para no interpretar ruido numérico como mejora. No se aprueba el reemplazo. R4 queda en espera.

[Resultados](r1/resultado/INFORME.md) | [Comparador](r1/resultado/comparador.html) | [Cifras](r1/resultado/resumen.json) | [Registro independiente](r1/paralelo.py)

Primera emisión independiente de R1.1 el 2026-12-24 a las 22:53 UTC. Se registraron 120 partidos nuevos de las diez ligas y cero resultados adjudicados al corte. La segunda ejecución no añadió duplicados. La aplicación y el registro de V2 se conservan intactos. El comando paralelo es independiente del ciclo de producción.

## R4.1 | Secuencia temporal de goles y expulsiones | 2026-12-24T23:18:51.642079Z

Se autoriza exclusivamente la comparación histórica de R4 con la V2 activa. R1.1 se mantiene en paralelo. Se respeta el máximo de tres retadores. No se edita V2, la Mini App ni las previsiones ya registradas.

**Condición de datos.** ESPN ofrece los minutos de los goles y las tarjetas por equipo en los partidos enlazados. Solo se ejecuta el ensayo si se verifican las 1.320 identidades desde la segunda jornada, el orden, los goles finales, los totales de expulsiones por jugador de ambos clubes y el descanso cuando está disponible. En las sanciones, la alineación y los cambios deben acreditar que el jugador estaba en campo. Las sanciones que exceden el acta sin jugador identificable se dejan en un registro de exclusiones. La reconstrucción sirve para partidos posteriores. No se entrega el guion de acciones real al simulador.

**Hipótesis y única modificación.** Permitir que la intensidad de gol varíe durante el encuentro en función del tiempo, el marcador y la ventaja numérica puede mejorar la pérdida del marcador o del signo. R4 parte directamente de la V2 y conserva sus dos ramas. No incorpora R1, R2 ni R3. No se reentrena el núcleo ni se modifican sus pesos o su temperatura. La media prepartido de rojas de la V2 se usa como aproximación de riesgo. No se reajustan las predicciones de tarjetas.

**Cortes.** Mismos partidos y fechas de 2026/27 que R1, R2 y R3. El ajuste es común a las ligas disponibles antes de cada día. Se excluye además toda jornada igual o posterior de la misma liga, aunque se hubiera adelantado. Para estimar efectos se parte de J2, que es donde existen las intensidades históricas congeladas de V2. Sin observaciones previas se usa la referencia. Las actas se recuperaron retrospectivamente y no constituyen capturas hechas en la fecha original del encuentro.

**Método fijado.** Los 90 minutos se agrupan en seis tramos de 15 con dos intervalos adicionales para el descuento de cada parte. Estos dos intervalos son unidades normalizadas de exposición, sin suponer cuántos minutos anunció el árbitro. Cada equipo aporta en cada unidad la intensidad V2 del marcador dividida entre 92. Los estados distinguen ventaja, empate y desventaja en goles y en efectivos. Se ajusta un modelo de Poisson con doce términos, ocho para tiempo y cuatro de estado respecto a igualdad, y penalización cuadrática 12. Se usa el estado al inicio de cada minuto y el orden comprobado para eventos consecutivos. Se reparte el riesgo previo de expulsión por las frecuencias temporales anteriores en campo, con suavizado de 12 observaciones equivalentes. Sin forzar expulsiones o empates. Sin seleccionar parámetros después de ver los resultados.

**Motor.** Proceso de saltos en tiempo continuo, con actualización tras cada evento. Se integran sus transiciones por tramo para puntuar sin ruido de simulación, con soporte de 0 a 23 goles por lado y hasta cuatro expulsiones por equipo. Se aplican los mismos factores a los dos pares de intensidades anteriores al partido. La distribución del marcador se obtiene de la rama habitual y el 1X2 de la rama UEFA con temperatura 0,8. Se muestrean hasta 100.000 trayectorias por partido desde la rama de marcadores. Los tiempos simulados son ilustrativos y se mantienen separados de los registros reales.

**Criterio.** En los 1.320 pares se miden 1X2, top 1, top 3, ambas pérdidas y RPS. Se descarta R4.1 si una pérdida aumenta o baja el top 3. Se informan intervalos del 95 % para R4 menos V2 con 10.000 remuestreos pareados de fechas completas, semilla 20261224. El desglose por expulsiones reales es exclusivamente diagnóstico, posterior al pronóstico. El tramo desde noviembre no elige la variante. No se repite ninguna versión descartada con la muestra. Pasar solo habilita una prueba prospectiva, con un mínimo de 300 pares nuevos y el criterio de pérdidas y top 3 previamente acordado. Nunca se promueve sin autorización.

Versión R4.1 cerrada antes de evaluar el rendimiento, [huellas del código y los eventos](r4/version.json). Las diez pruebas sintéticas pasaron. Cobertura verificada de 4.119 goles y 235 rojas en campo en los 1.320 partidos. Las otras cinco rojas de jugadores son de dos suplentes sin participación y tres jugadores ya sustituidos. Se excluyen también 22 anotaciones adicionales sin jugador. Registro UTC 2026-12-24T23:22:12.773440Z.

## R4.1 descartado en el filtro histórico | 2026-12-24T23:23:42.821516Z

Se validaron los 1.320 partidos y los 496 cortes. Las 132.000.000 de simulaciones proceden únicamente de entradas previas a cada fecha. El motor reprodujo 6.600 trayectorias archivadas con los recuentos finales correspondientes. Las 74 pruebas pasaron. El 1X2 mantuvo la rama UEFA y la temperatura 0,8. Se conservó la matriz propia de marcadores para el muestreo de trayectorias.

| Indicador | V2 | R4.1 | IC 95 % de la diferencia R4 menos V2 |
|---|---:|---:|---:|
| 1X2 | 727 | 728 | −0,245 a +0,412 pp |
| Top 1 | 125 | 128 | −0,679 a +1,069 pp |
| Top 3 | 370 | 363 | −1,675 a +0,565 pp |
| Log loss 1X2 | 0,968361 | 0,968746 | −0,000705 a +0,001550 |
| Log loss marcador | 3,086100 | 3,085254 | −0,006807 a +0,005209 |
| RPS | 0,198377 | 0,198348 | −0,000248 a +0,000204 |

La pérdida 1X2 aumentó y el top 3 bajó siete aciertos. Se descarta la versión sin emitir en paralelo ni repetir el ensayo en esta muestra. Los 222 encuentros que finalmente tuvieron expulsiones en el campo aportaron cinco aciertos más de top 3. Los otros 1.098 perdieron doce. Esta distinción se obtuvo después del encuentro y no sirve para elegir qué modelo usar antes del inicio. V2 y R1 se mantienen como estaban.

[Informe completo](r4/resultado/INFORME.md) | [Reproductor y comparación](r4/resultado/comparador.html) | [Auditoría de fuentes](r4/cobertura/partidos.csv)

## H1 y H2. Históricos de las diez ligas. Protocolo previo

Registro UTC 2026-12-25T03:13:09.412700+00:00. Versión H1.1 y H2.1. Uso privado de investigación autorizado por el titular. Datos de Football-Data recogidos por temporada. Ninguna variante se conecta a producción.

**Alcance común.** Reproducción reducida con el motor nacional de goles de V2 (365, 12, prior 0,1, 1.100 días, remates al 50 %, temperatura 0,8), sin la mezcla con Híbrido J2 ni el ajuste UEFA de 2026/27. Faltan sus previsiones previas y el historial completo de copas de esos años. Se mantienen los hiperparámetros actuales con fines de diagnóstico. Su desarrollo usó 2025/26 o períodos posteriores. El bloque 2025/26 se reserva exclusivamente para evaluar estos dos experimentos y no constituye una prueba prospectiva independiente de V2. Se aplican cortes por fecha estrictamente anterior y por liga con al menos 30 partidos previos. Se arranca en julio de 2023, sin rellenar partidos ni remates ausentes. Los CSV no identifican jornadas. Para la comparación nacional se excluye el estreno de cada club en la temporada. La alineación de nombres con la copia del proyecto solo se usa para auditoría.

**H1.1.** Hipótesis de que el consenso anterior al cierre mejora la probabilidad nacional 1X2. Remates de la temporada en curso y goles previos disponibles. Para cada casa con terna completa se elimina el margen por normalización. Mediana por signo y nueva normalización, con dos casas o más, sin máximos, promedios, intercambios ni Pinnacle. La señal previa al cierre documentada por el proveedor se evalúa como referencia retrospectiva. No hay hora verificable por captura ni prueba de disponibilidad simultánea. Las cuotas C son solo una referencia posterior y nunca participan en el ajuste. Dinamarca solo tiene precios C. Elegir un único peso global de mercado en [0, 1] en pasos de 0,01 minimizando log loss 1X2 de 2023/24 y 2024/25 combinadas. Desempate hacia menor peso. Conservar los extremos, aunque el mejor sea solo mercado.

**H2.1.** Único cambio frente a H1, incorporar también los remates totales y a puerta de temporadas previas dentro de la ventana, conservando los límites y pesos del motor. Mismo método de selección del peso de la mezcla. Comparar también los dos motores sin mercado para aislar el efecto de los remates.

**Evaluación única.** Bloquear ambos pesos antes de calcular métricas sobre 2025/26. Una sola pasada cronológica de ambos modelos, sin modificar resultados guardados. Sobre los mismos partidos, reportar log loss natural y RPS normalizado 1X2, intervalos percentiles del 95 % por remuestreo conjunto de fechas (5.000 réplicas, semilla 2627), diferencias pareadas y top 3 de los motores de goles. Conservar aparte la cobertura del cierre. Para superar el filtro se exige menor log loss que la referencia, límite superior de la diferencia bajo cero, sin empeorar RPS ni top 3 donde esté definido. Para H1 la referencia es el motor reducido y también se contrasta con el mercado. Para H2 se contrasta con H1. No promover ni iniciar retadores. No repetir el bloque reservado para elegir variantes.

### H1.1 y H2.1. Cierre de diseño | 2026-12-25T03:18:28.336819+00:00

Antes de calcular pérdidas, el inventario detectó cuatro partidos sin remates en las nueve ligas evaluables. Se excluyen como objetivos y antecedentes en ambos brazos. Son Istanbulspor contra Trabzonspor, Antwerp contra Beerschot, Union Berlin contra Bochum y Galatasaray contra Adana Demirspor. Las dos fuentes discrepan en los marcadores de Antwerp y Union Berlin. Se cuentan los cuatro en la cobertura. Siete pruebas sintéticas superadas.

- __init__.py  `0c17ebcf60c8aa5c7c7ffcbd3a4b735b3c4d9d1def0cf2b67fc59be5fb140d93`
- cobertura.py  `5e38aa8008a2fd37404b5cc69457a0ca24240b57142f024c6a644669e7e3f74e`
- comprobar.py  `70da1b184f48385719c501fae82ff1a59de4ec041b0a47ca557167ca1896b812`
- descarga_fd.py  `46692d642132eb485c37326a8be80e3475bf47c65f8eb53482f2b2ea7b1c31c3`
- estudio.py  `ab17acbb9bc6d75a78db38700082c60354e245a4242593417e02649b659acc4a`

### Pesos bloqueados antes de H1 y H2 | 2026-12-25T03:19:30.935909+00:00

En 5704 partidos de desarrollo, ambas mezclas seleccionaron el extremo de 100 % mercado. Se evalúa sin cambiar la cuadrícula ni forzar una contribución del motor. Los dos motores también se evalúan solos. Huella de los pesos y las fuentes locales `ca98bd7534b74cde56ce04226823005e34eca14d3631317004a8c8ff26f737fe`.

### Resultado H1.1 y H2.1 | 2026-12-25T03:21:09.863303+00:00

**Mantener la V2 activa.** El mercado previo acertó 1.536 signos frente a 1.496 del núcleo reducido. La diferencia de log loss a favor del mercado fue de 0,01728, con intervalo del 95 % de 0,01157 a 0,02302. H1 y H2 eligieron el 100 % de mercado en desarrollo, así que reproducen ese referente. Ninguna mezcla aporta una ventaja sobre él. El cierre, evaluado aparte, consiguió ocho aciertos más que el consenso previo, pero la diferencia en pérdida no quedó confirmada.

Al añadir remates históricos al motor, el primer marcador pasó de 376 a 386 aciertos y el top 3 de 954 a 947. La pequeña reducción de log loss del motor incluye cero en su intervalo y el top 3 pierde siete aciertos. H2 no supera el filtro. El efecto del historial de remates en la mezcla es exactamente cero porque el peso del motor quedó en cero.

En los mismos 2.895 partidos de 196 fechas. Los intervalos se obtienen por remuestreo pareado de fechas. El contraste usa el núcleo reducido, no acredita cómo rendiría la V2 combinada. Sin promoción ni emisión.

| Método | Log loss 1X2 | RPS |
|---|---:|---:|
| V2r | 0.993513 | 0.199794 |
| Mercado | 0.976232 | 0.195607 |
| H1 | 0.976232 | 0.195607 |
| V2r_remates | 0.992939 | 0.199453 |
| H2 | 0.976232 | 0.195607 |
| Cierre | 0.974611 | 0.195209 |

[Informe, intervalos y cobertura](historicos/INFORME.md) | [Resultados por liga](historicos/evaluacion.json)

### A-2627.1 | Contraste retrospectivo de la V2 activa y el mercado previo

Registro UTC 2026-12-25T03:28:12.760510+00:00 antes de calcular rendimientos. Hipótesis de A: incorporar la mediana de las probabilidades sin margen de al menos dos casas puede reducir el log loss y aumentar los aciertos 1X2. El peso ya registrado es 80 % de la V2 activa calibrada con UEFA y 20 % de mercado. No se seleccionarán pesos en esta muestra.

Se usa la última entrega nacional cerrada al 22/12/2026, desde J2, con historial estrictamente anterior. El cruce exige liga, fecha, ambos clubes, orden local/visita e igualdad de marcador para validar la identidad. Se documentan faltantes y conflictos. Fuente de precios: Football-Data 2026/27. Solo ternas 1X2 sin C de B365, BFD, BV, BW, PP y SKB. Excluir cierres, medias, máximos, intercambios, ternas inválidas e incompletas. Normalización inversa por casa, mediana por signo y renormalización. No se cuenta como prueba limpia ni como captura a la hora de emisión. El archivo carece de marca individual por cuota y los partidos comparados son reconstrucciones históricas.

El bloque 1X2 usa A sin tocar el marcador. Para la pregunta adicional sobre el top 3 se proyecta únicamente esa misma terna combinada sobre la matriz de goles de V2, conservando la proporción de celdas dentro de cada signo. Se contrasta contra los tres marcadores efectivamente mostrados en V2. Para separar el efecto de las cuotas del de alinear la matriz, se contabiliza como control el top 3 implícito en la matriz de simulación ya existente. No se asignan marcadores al mercado solo. No se prueban pesos alternativos ni se ajusta el ranking al observar los goles.

Métricas sobre los mismos cruces: acierto 1X2, log loss, RPS, top 1, top 3 y pérdida de marcador, con diferencias pareadas y percentiles 95 % sobre 10.000 remuestreos de fechas completas, semilla 2627. Desglose por liga y desde noviembre, sin elegir ganadores por subgrupo. Se exige aumento de aciertos para hablar de mejora en cada objetivo. Para atribuírsela al mercado se contrasta también con el control. Se exige menor log loss 1X2 y que no caiga el top 3 para superar el filtro retrospectivo. La evaluación no autoriza promociones, emisión ni cambios en la V2 o R1. El experimento A prospectivo con cuotas efectivamente observadas al emitir queda independiente.

**Cierre de diseño A-2627.1, 2026-12-25T03:30:29.720549+00:00.** Antes de evaluar los aciertos, 1.223 cruces desde J2 cumplen los requisitos de identidad y precios. Se excluyen 96 partidos de Dinamarca sin consenso previo y el Rayo Vallecano contra Athletic Club por discrepancia de fecha del proveedor. Pasaron siete pruebas sintéticas.

- comparar.py  `08239c4dbe05239bb8bbc5249008c248a04fcd162960efc73a9c7c95ead92b9e`
- comprobar.py  `b1971feedebb676070608b55f4eb95fedf09cc56da9cb0458b6e36b1cd8bd5f7`
- corte.json  `b89a9bd38cc62f0fa8dd57bf606b7469999b3a7bd07cbe3e668998f3dca7c8bc`

### Resultado A-2627.1 | 2026-12-25T03:30:35.745343+00:00

Comparación retrospectiva cerrada en 1.223 encuentros de 80 fechas. El log loss de la mezcla frente a la activa bajó 0,003332 (IC 95 % de la diferencia entre −0,005138 y −0,001487), con un signo acertado menos. La lista proyectada recuperó un top 3 frente a la publicada y perdió uno frente a la matriz de simulación existente. Se cumple el filtro numérico histórico de pérdidas y top 3, sin evidencia de más aciertos por la incorporación de cuotas. La hora de las cotizaciones al emitir no es verificable. Cero observaciones prospectivas, sin aprobación ni activación. Se mantiene el estado de A para capturas reales.

| Método | 1X2 | Top 3 | Log loss | RPS |
|---|---:|---:|---:|---:|
| V2 activa | 674 | 342 | 0.964652 | 0.198327 |
| Mercado previo | 667 | — | 0.956909 | 0.196866 |
| 80/20 con proyección | 673 | 343 | 0.961320 | 0.197538 |
| Simulación de V2 sin mercado | 674 | 344 | 0.964652 | 0.198327 |

[Informe y límites](mercado_2627/INFORME.md) | [Detalle](mercado_2627/partidos.csv)

### M2.5, MAH, MAM y F1, F2 | Diseño previo a la comparación de señales

Registrado 2026-12-25T04:01:36.419053+00:00 UTC. Ensayo independiente con el corte 22/12/2026 desde J2. Se mantiene la V2 activa combinada, su versión, los registros y los parámetros sin cambios. No se ajustarán pesos ni se probarán alternativas en respuesta a los resultados.

* M2.5. Hipótesis de que los precios de más y menos 2,5 de bet365 orientan la masa de marcadores con tres o más goles.
* MAH. Hipótesis de que la línea asiática del local y las dos cuotas de bet365 mejoran la distribución de la diferencia de goles. Se divide cada cuarto en dos medias apuestas sobre las líneas inmediatamente adyacentes y se distingue la parte ganada, devuelta y perdida.
* MAM. Hipótesis de que la probabilidad de ambos anotan afecta a la frecuencia de goles de ambos lados. Mediana sin margen de al menos dos casas con ambas opciones en el mismo evento y revisión de Open Matchday, a tiempo completo. Última revisión elegible de los 14 días anteriores, con fecha de publicación estrictamente anterior al día del partido, actualización anterior o igual a la revisión y comienzo posterior. Se excluyen las horas o identidades ambiguas.

Una señal por ensayo. Para M2.5 y MAH solo se aceptan los pares previos al cierre documentados en Football-Data con coincidencia completa, sin inventar hora de captura. Se quita el margen normalizando inversas. El objetivo conserva el peso de 80 % del modelo y 20 % del precio sin margen. La probabilidad de liquidación es E[parte ganada] dividida por E[parte ganada + parte perdida]. Se proyecta por mínima divergencia relativa hasta alcanzar el objetivo. Las devoluciones completas no se consideran derrotas. Se conserva la separación de ramas de la aplicación: para el top 3 se actualiza la matriz original de goles y para el 1X2 la matriz de simulación con la terna calibrada de UEFA. Una cuota idéntica a la del modelo debe producir cambio cero.

Factores propios de entrenamiento, sin cuotas, uno por prueba:
* F1. La concentración de remates en pocos jugadores podría hacer menos estable el ataque. Proporción de pares de remates hechos por el mismo jugador en las apariciones previas del equipo en la liga. Medida acumulada desde la primera jornada con partidos anteriores y jugadores identificados, al menos dos partidos completos y dos remates. Se ajusta solo la tasa de ataque del lado correspondiente.
* F2. El rendimiento relativo después del descanso puede aportar información sobre ajustes tácticos y profundidad de plantilla. Cambio de diferencia de goles de la segunda mitad respecto a la primera en los partidos previos de cada equipo, dividido por el número de partidos más cinco. Se usa la diferencia entre rivales con signo invertido para la visita. Al menos dos partidos previos válidos. Sin resultado parcial del encuentro objetivo.

Ambos factores usan por separado una regresión Poisson con las tasas de V2 como referencia, un coeficiente aprendido regularizado hacia cero (penalización 12), centrado y escala solo en la historia anterior al corte. Se exigen 100 partidos anteriores elegibles de entrenamiento. Se omiten el mismo día y jornadas iguales o posteriores de la liga objetivo. Se aplica el cociente de probabilidades de las dos matrices de goles a la rama de simulación para propagar la señal al 1X2 manteniendo la corrección UEFA. Sin datos suficientes no se emite el ensayo y se compara solo en pares disponibles. No se mezclan factores, no se optimiza sobre los aciertos.

Comparaciones pareadas frente a los pronósticos archivados de la V2. Se informa la cobertura de cada señal y la intersección de los tres mercados. Acierto 1X2, top 1, top 3, log loss del signo y del marcador y RPS. Intervalos exploratorios del 95 % por 10.000 remuestreos de fechas completas, semilla 2627. Como filtro por múltiples contrastes se muestran intervalos simultáneos conservadores (Bonferroni para 5 señales por 2 aciertos). El filtro básico exige menor pérdida 1X2 y que no baje el top 3. La comparación histórica solo sirve para descartar. Se exigen al menos 300 pares nuevos y aprobación expresa antes de modificar producción. No se crean retadores activos.

#### Cierre de diseño de señales, 2026-12-25T04:04:02.950079+00:00

Nueve pruebas unitarias superadas antes de evaluar. M2.5 cuenta con 1.223 cruces y MAH con 1.221. Las 335 observaciones de MAM dejan 316 encuentros comparables en los tres mercados.

- modelo.py  `488f70f9cba386ef62fc77b456ce79c6a7128dee4e52344854d206c59fea5cc1`
- preparar_senales.py  `8925d83d8e310c129c12ce08ce442b0f89137c72aef0abf2f78cef745f188910`
- btts.py  `c0f684ea4276f07bacf19364dfff0f85efb6ec82c4b865c2d029eb1b0db403ab`
- comprobar.py  `cbe3c1fe3bc7690a305263721ab22312bc430ed74a66de45755e08d3cae51fd0`
- muestra.json  `874aaa072fbc3e039f0408f574c9a0348d4d0e9e716afcf55b45be224adaa637`
- btts.json  `7ace45ec383f6c72dbeab643217093bda28f50e2ea3039d6ad0b99d511c59ece`

### Resultado de M2.5, MAH, MAM, F1 y F2 | 2026-12-25T04:04:11.295460+00:00

| Señal añadida | Partidos | 1X2 | Top 1 | Top 3 |
| --- | ---: | ---: | ---: | ---: |
| Más/menos 2,5 | 1223 | 674 (55,11 %) → 674 (55,11 %) | 117 (9,57 %) → 116 (9,48 %) | 342 (27,96 %) → 336 (27,47 %) |
| Hándicap asiático | 1221 | 674 (55,20 %) → 672 (55,04 %) | 117 (9,58 %) → 126 (10,32 %) | 342 (28,01 %) → 333 (27,27 %) |
| Ambos marcan | 335 | 170 (50,75 %) → 170 (50,75 %) | 37 (11,04 %) → 36 (10,75 %) | 94 (28,06 %) → 93 (27,76 %) |
| Concentración de remates | 1095 | 598 (54,61 %) → 597 (54,52 %) | 109 (9,95 %) → 110 (10,05 %) | 311 (28,40 %) → 309 (28,22 %) |
| Cambio tras el descanso | 1029 | 564 (54,81 %) → 561 (54,52 %) | 104 (10,11 %) → 104 (10,11 %) | 291 (28,28 %) → 290 (28,18 %) |
  
Las flechas comparan V2 con cada ensayo en los mismos partidos. En los 316 comunes, V2 acierta 163 signos y 90 top 3. MAH acierta 166 y 88, M2.5 y MAM aciertan 163 y 88 cada uno. Ninguna variante pasa el filtro del top 3. Las cinco quedan descartadas para esta muestra. Sin activación ni cambio de modelos o registros. Ver [método e intervalos](senales_2627/INFORME.md).

### FC.1 | Modelo experimental de corrección por factores | 2026-12-25T04:18:48.522268+00:00

Comparación solicitada por el responsable. Estudio de descarte, con el corte congelado del 22/12/2026 desde J2. No repetir F1, F2, las mezclas con cuotas, el ajuste de once de R2 ni el factor de importancia de fin de temporada. Cada columna se prueba sola sobre la misma V2 combinada. Hipótesis individuales:

- O. Una buena selección de ocasiones puede tener más efecto si el rival también permite tiros de calidad. Media geométrica entre xG por tiro del ataque y xG por tiro admitido, con 30 remates de referencia a 0,105 por lado y fecha de disponibilidad estrictamente anterior.
- I. La pérdida o ganancia neta de remates por cambios en el once probable puede anticipar variación del ataque. Diferencia de tasas individuales suavizadas por 90 minutos entre el último once conocido y el habitual de los cinco encuentros anteriores. Solo sustituciones con historial medible. No equivale a una baja confirmada.
- D. La probabilidad de que un tiro encuentre un defensor depende de los bloqueos sufridos por el atacante y logrados por el rival. Media geométrica de las dos fracciones históricas.
- P. Los goles evitados por el último guardameta titular, frente al xG previo de los contrarios, podrían anticipar el poder de contención. Sumar xG menos goles imputables con la identidad de paradas comprobada, dividir por partidos más cinco. Aproximación colectiva que incluye defensa, sin atribuir al guardameta el xG posterior al remate.
- T. Un ataque que acierta centros puede explotar a quien los permite. Media geométrica de centros acertados por 100 pases del equipo y de los rivales del contrario.
- F. La fatiga del último once observado puede expresarse en sus minutos medios de liga en los 14 días anteriores. Se requiere historial de al menos 14 días. No se reconstruyen minutos de copa.
- V. Un desplazamiento UEFA reciente puede afectar el siguiente partido. Comparar el número de apariciones como visitante en las tres fases de liga en los últimos siete días, frente al rival, una vez iniciada la competición. No se inventan kilómetros.
- C. La cantidad de rivales a los que se podría adelantar estrictamente con una victoria puede asociarse con iniciativa. Fracción de clubes con entre cero y dos puntos más en la tabla previa reconstruida, desde cinco encuentros. No implica una plaza oficial ni mide la importancia de la recta final.
- M. El desacuerdo sistemático en partidos anteriores entre el consenso 1X2 sin margen y V2 podría revelar fuerza infravalorada. Diferencia histórica de puntos esperados del equipo y su rival con al menos dos partidos válidos por lado. Nunca usar las cuotas del encuentro objetivo.

Se exige información de ambos equipos, al menos dos partidos para perfiles acumulados y 100 partidos anteriores utilizables para estimación. Ajuste expansivo por corte real y jornada con exclusión del día de corte y la jornada objetivo o superior de la liga. Un coeficiente Poisson regularizado hacia cero (12) por salida sobre la media de V2, estandarizado solo con datos del entrenamiento. Aplicar el cociente entre matrices de goles corregida y original a la distribución con signos calibrados. En posesión, regresión regularizada de la diferencia de porcentajes con la diferencia de perfil y suma de 100. En saques de banda se conserva la estimación si faltan pares. No se ajustan tarjetas. Sin datos o varianza suficiente se mantiene V2. No se optimiza la receta por aciertos.

Métricas principales en pares comparables y sobre 1.320 con retorno a V2. Aciertos de 1X2, top 1, top 3, pérdidas logarítmicas y RPS. Por estadística, error absoluto medio y acierto al entero por equipo. Intervalos pareados con 10.000 remuestreos por fecha y semilla 2627, más control de Bonferroni para las 18 comparaciones de aciertos. Se exige menor log loss 1X2 y mantener el top 3 para el primer filtro. Para afirmar ventaja en ambos aciertos deben subir los dos. Nunca aprobar con esta muestra. No se activa ningún retador ni se escribe en el registro. Sin búsqueda de variantes al ver los resultados.

#### FC.1 | Cierre del diseño | 2026-12-25T04:23:04.234989+00:00

Once pruebas previas superadas. No se han calculado los resultados de los factores.

- datos_fc.py `12f22023b8b9a98cae1df266280d453da24b24aeff35e4ce5a592376ca02892e`
- modelo_fc.py `fb325a8b849bdf98e00571d77c0aeb9fc6ca756ac694e2510db984ef40d9f0e5`
- pruebas.py `c0d58a0c7db34a3ccf3a934c0da49b092c3067c13f29f0f6523d1144c1eedc91`
- privado/entradas.json `311077f68718681e5117b7eff1e53f8e059e31a8ec5ce70a9c0c46eb228b9c9c`
- privado/estado.json `ff0a59deea98c1860447f7c0d22da6197f2b1afb9be19e3607caf0766cf5af65`

#### FC.1 | Resultado cerrado | 2026-12-25T04:26:08.204016+00:00

[Informe interactivo](factores_2627/Comparacion.html) y [métricas](factores_2627/resultados.json). La columna Pares cuenta partidos evaluables. Los aciertos y pérdidas de la tabla abarcan los 1.320 partidos con vuelta a V2 cuando falta señal.

| Factor | Pares | 1X2 | Top 1 | Top 3 | Log loss | RPS |
|---|---:|---:|---:|---:|---:|---:|
| V2 | 1320 | 727 | 125 | 370 | 0,968361 | 0,198377 |
| Calidad de ocasiones | 238 | 725 | 123 | 367 | 0,969399 | 0,198680 |
| Cambios en el once | 570 | 727 | 126 | 365 | 0,968804 | 0,198495 |
| Bloqueos defensivos | 1122 | 719 | 126 | 368 | 0,968505 | 0,198409 |
| Portero y defensa | 193 | 728 | 124 | 369 | 0,968489 | 0,198417 |
| Centros y estilo | 1010 | 723 | 124 | 363 | 0,969034 | 0,198629 |
| Carga de minutos | 862 | 725 | 124 | 370 | 0,969248 | 0,198714 |
| Visitas UEFA | 954 | 725 | 128 | 367 | 0,973982 | 0,200020 |
| Posiciones en disputa | 846 | 721 | 123 | 366 | 0,969647 | 0,198952 |
| Diferencia con el mercado | 916 | 723 | 123 | 371 | 0,968218 | 0,198464 |
        
O, I, D, P, T, F, V y C descartados en la primera etapa. M cumple el filtro numérico histórico con un top 3 adicional. En los 916 pares con M, top 3 de 261 a 262, 1X2 de 512 a 508, diferencia de log loss −0,000205 con IC del 95 % de −0,004871 a +0,004616. Ninguna señal supera a V2 en ambos objetivos. La mejora no está acreditada en jornadas nuevas. No se autoriza adopción ni se inicia registro paralelo. No repetir en este corte.

Los nueve ensayos quedan aislados con sus coeficientes, métricas y pronósticos de investigación en factores_2627. Once pruebas previas y auditoría de las 6.711 predicciones completadas. Revisión de integridad de 60 entradas, sin cambios en el registro, en V2 ni en la interfaz.

### FC.2 | Un especialista por salida | 2026-12-25T04:49:50.475051+00:00

Hipótesis del responsable. Enrutar cada salida a su mejor factor por aciertos previos puede aumentar el top 3 y el 1X2 y mejorar los conteos frente a la V2. Único cambio respecto a FC.1, el selector por salida. Se reutilizan las previsiones archivadas de FC.1 sin reentrenar sus coeficientes y sin repetir ensayos individuales. No se toca el modelo en servicio.

La única lista de tres se forma colocando primero el marcador del especialista top 1 y completando con los del especialista top 3 en su orden, sin duplicar. Si el principal no figuraba entre ellos sale el tercero. El 1X2 entrega las probabilidades completas de su especialista. La lista compuesta ordena decisiones sin atribuirles porcentajes sintéticos ni pérdida logarítmica de marcador. Los conteos son medias por equipo del especialista correspondiente. No se alteran tarjetas, ni los saques de banda con menos de 100 pares ajustados. Se mantiene la V2 para cualquier salida sin señal apta, sin ventaja neta o sin dato para el partido.

Para cada salida se elige la mayor ganancia neta de aciertos frente a V2 con al menos 100 partidos anteriores con ajuste válido. Por estadística se suman los dos equipos tras redondear al entero como en el panel. Desempate por mayor cobertura y luego código de factor ascendente. El criterio no compara tasas sobre bases de tamaños diferentes. No se optimizan pesos. Para el cálculo cronológico se excluyen el día de corte y los posteriores, y también jornadas iguales o superiores en la liga objetivo. No se conoce el marcador del encuentro ni su alineación final al decidir. El modelo final para fechas posteriores al 22 de diciembre se construye aplicando exactamente la misma regla a todo el historial disponible.

Se pide además el recuento descriptivo de combinar los ganadores ya observados. Según FC.1 son P para 1X2, V para el marcador, M para los otros dos y, en el orden del panel, M C F D T V2 V2 F T V I V2 en estadísticas. Esta reconstrucción a posteriori utiliza la selección del corte completo, no es un pronóstico prepartido ni puede decidir el filtro. Únicamente la selección cronológica se utiliza para evaluar.

En ambas lecturas se muestran los 1.320 partidos, cobertura de sustituciones, aciertos de 1X2, top 1 y top 3, log loss 1X2, RPS, acierto al entero y MAE por estadística. Medida conjunta secundaria de las nueve estadísticas con historial completo y modificables, excluidas tarjetas y saques de banda. Intervalos pareados del 95 % sobre 10.000 remuestreos de fechas, semilla 2627. Resultados por liga y partidos. Primer filtro del protocolo, menor log loss 1X2 y top 3 como mínimo igual. Se informará por separado si suben los dos aciertos prioritarios. Los datos ya estudiados no autorizan la promoción. Se requieren 300 partidos nuevos emparejados, intervalo favorable por fechas, top 3 preservado y permiso explícito. Ningún alta de retador. 

Fe de erratas de FC.1. El ensayo del once dio 150 → 156 en córners en 570 partidos comparables. La cifra anterior de 149 era incorrecta.

#### FC.2 | Cierre de diseño | 2026-12-25T04:51:37.723403+00:00

Nueve pruebas previas de FC.2 superadas. Una evaluación cerrada conforme a las dos lecturas anteriores.

- combinado.py `ad77890491e015667a45600b87153d81e415387d777a245862fc741e99aa30c7`
- pruebas.py `94b4d6ec8219cf91a4dda59a35daf1c3af08c63f9d339dbfcab09c3ad7d8c3e0`
- privado/fuentes.json `0f9b48b8a147fc4f94ee34d0862a197dbe44ef8f8e6d643424a82deed77a3e1f`

#### FC.2 | Cierre de evaluación | 2026-12-25T04:54:32.466211+00:00

[Comparación interactiva](combinado_2627/Comparacion.html) y [métricas](combinado_2627/resultados.json). Un modelo por objetivos, sin activación. Corte del 22 de diciembre, desde J2. Los 496 cortes tienen 87 fechas.

| Lectura | 1X2 | Principal | Top 3 | Log loss 1X2 | RPS | Aciertos de equipo sobre 23.760 |
|---|---:|---:|---:|---:|---:|---:|
| V2 | 727 | 125 | 370 | 0,968361 | 0,198377 | 3.826 |
| FC.2 cronológica | 725 | 124 | 364 | 0,968700 | 0,198505 | 3.847 |
| FC.2 posterior, descriptiva | 728 | 128 | 372 | 0,968489 | 0,198417 | 3.916 |

FC.2 descartada en el primer filtro. En la lectura cronológica bajan los aciertos top 3 y aumenta el log loss en 0,000339 (IC 95 % de +0,000083 a +0,000681). El cambio en estadísticas es +0,088 puntos porcentuales (IC 95 % de −0,100 a +0,263). El aumento posterior de aciertos de marcadores proviene de elegir con el corte completo. No repetir en los mismos datos. Las tarjetas y los saques de banda no cambiaron. Se validaron los 1.320 pares, los 496 cortes y los tres marcadores únicos por encuentro. Se mantienen sin cambios la V2 activa, sus registros, los retadores y la Mini App.

### FC.3 | Especialistas según el enfrentamiento | 2026-12-25T08:13:44.777826+00:00

Hipótesis. El que aporta más aciertos en encuentros similares puede diferir del ganador global de la jornada. Un cambio respecto a FC.2, sustituir la elección agregada por una regresión local de la ganancia de aciertos por especialista y objetivo. Sin reentrenar V2 ni los nueve especialistas FC.1. Un único ensayo, sin ajuste de parámetros en estos partidos.

Para cada especialista se comparan ocho características prepartido. Suma y diferencia de goles previstos, probabilidad de empate de V2, remates totales, diferencia de posesión estimada, córners totales y señal propia del especialista para local y visitante. Solo con pares anteriores elegibles se estandariza cada columna y se ignoran las de varianza nula. Regresión de núcleo gaussiano con peso exp(−suma de diferencias estandarizadas al cuadrado / 8), regularizada hacia V2 con 25 observaciones equivalentes de ganancia cero. Para cada salida se estima el incremento de aciertos respecto a V2. Se exige disponibilidad del experto, 100 partidos comparables previos y ganancia estimada positiva. Prioridad por estimación, cobertura y código. En su defecto se usa V2. Se conserva la regla FC.2 de primer marcador más dos distintos del especialista top 3 y la selección separada de probabilidades 1X2 y medias de equipo. Sin ajustar tarjetas. Los saques de banda requieren el mismo mínimo.

Validación cronológica desde J2 hasta el 22/12/2026. Filtrar antes de estimar escalas y pesos, excluyendo la fecha objetivo y posteriores y, dentro de la liga, la jornada objetivo y superiores. Ningún resultado del partido decide su predicción ni la disponibilidad del especialista. Mostrar todo el calendario y la comparación emparejada donde el selector interviene. Frente a V2 medir aciertos 1X2, principal y top 3, log loss 1X2, RPS y por equipo aciertos al entero y MAE. Nueve estadísticas completas como en FC.2. IC 95 % con 10.000 remuestreos por fecha, semilla 2627. Exigir menor log loss y no perder top 3 para pasar el filtro histórico. La muestra ya analizada solo sirve para descarte. No se abre un retador, no se modifican la Mini App ni la V2. Para aprobar harían falta 300 nuevos partidos, el intervalo favorable del protocolo y permiso explícito.

#### FC.3 | Cierre del diseño | 2026-12-25T08:15:14.132058+00:00

Nueve pruebas previas superadas. Se autoriza una evaluación cronológica histórica exclusivamente.

- selector.py `ffde385afcf4461a106295ec10ffc6c5b67e6ebbdf9288c8b669d9ba6b33729a`
- pruebas.py `1f90c954d76e0c578ab3333501919a7423a01b971a8b90e1b36757af87f856d0`
- privado/fuentes.json `3f8d118c343203cb58e23833d6ef4314ad5ad82cca6b6fc60f90940af2fe5a75`

#### FC.3 | Resultado de la evaluación | 2026-12-25T08:17:00.205929+00:00

[Informe local](selector_2627/Comparacion.html) y [métricas](selector_2627/resultados.json). Desde J2 hasta 22/12/2026.

| Modelo | 1X2 | Top 1 | Top 3 | Log loss 1X2 | RPS | Estadísticas sobre 23.760 |
|---|---:|---:|---:|---:|---:|---:|
| V2 | 727 | 125 | 370 | 0,968361 | 0,198377 | 3.826 |
| FC.2 cronológica | 725 | 124 | 364 | 0,968700 | 0,198505 | 3.847 |
| FC.3 por encuentro | 724 | 126 | 370 | 0,966816 | 0,197916 | 3.871 |

FC.3 cumple el filtro histórico al mantener el top 3 y reducir el log loss 1X2. Diferencia de −0,001545 con IC 95 % de −0,003478 a +0,000356. El acierto estadístico aumenta 0,189 puntos con IC 95 % de −0,005 a +0,387. El resultado no acredita superioridad. En 113 partidos cambió el conjunto top 3, con 9 aciertos ganados y 9 perdidos. Se eligieron combinaciones diferentes en 230 de los 307 cortes con varios partidos. Las 1.320 decisiones coinciden al extraer físicamente solo sus filas anteriores. La prueba se archiva sin repetir sobre esta muestra, sin activar, ni registrar o promover el retador. Quedan pendientes los 300 pares nuevos y los demás requisitos del protocolo.
