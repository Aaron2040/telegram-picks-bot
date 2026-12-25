# LuckyGuy · Pronósticos previos al partido

Cálculo privado del 22 de diciembre de 2026 con datos hasta el 21 de diciembre, según la liga. Diez primeras divisiones europeas y datos de la temporada 2026/27. Los partidos de la misma fecha se pronostican antes de incorporar sus resultados. El marcador local figura primero.

## Marcador ajustado del 22 de diciembre

Los seis bloques de validación contienen 731 partidos anteriores al 5 de diciembre. Cada bloque se ajusta solo con fechas anteriores. El modelo estima por separado el nivel de goles de local y visitante por liga, suavizado con la media de las diez ligas. Después combina creación de ocasiones, fuerza del calendario, descanso y variables de contexto. Se probaron 108 configuraciones. El criterio minimiza la pérdida logarítmica conjunta menos 0,65 veces la tasa de acierto principal y 0,35 veces la tasa de acierto entre las tres opciones. La cantidad de 1-1 se mide al final y no se fuerza.

El ajuste seleccionado utiliza contexto, penalización 1,5, factor de ritmo 1,3 y contraste entre equipos 1,15. Los coeficientes se vuelven a estimar con resultados hasta la víspera de cada fecha de evaluación. El modelo ajustado usa 100.000 simulaciones por partido. El orden visual es alternativa, principal y alternativa. Los datos y los enlaces de simulación conservan el orden de probabilidad.

| Muestra | Original principal | Ajustado principal | Original entre tres | Ajustado entre tres | 1-1 como principal, original / ajustado | 1-1 reales |
|---|---:|---:|---:|---:|---:|---:|
| Referencia de 89 partidos | 11 | 13 | 29 | 27 | 69 / 53 | 13 |
| Último partido de cada club, 92 encuentros | 11 | 13 | 30 | 28 | 71 / 58 | 13 |
| 230 finalizados del 5 al 21 de diciembre | 23 | 26 | 61 | 55 | 168 / 139 | 25 |

El modelo ajustado es la vista inicial para priorizar el marcador principal. En las tres opciones juntas sigue por delante el original, accesible en el selector. Las muestras se solapan y ya se han revisado en versiones anteriores. Estos resultados retrospectivos no establecen una mejora futura. Un 1-1 puede ser la combinación individual más probable y tener poca probabilidad absoluta.

El registro de previas conserva cada versión. Para la comparación prospectiva se cuentan solo partidos con ambos modelos registrados antes de la fecha del encuentro. Las previsiones del mismo día no se presentan como previas confirmadas si falta la hora.

## Historial del 21 de diciembre, antes del ajuste

| Muestra retrospectiva | Original, 10.000 | Original, 100.000 | Experimental, 100.000 |
|---|---:|---:|---:|
| Marcador en el top 3 de los 89 originales | 29 | 26 | 27 |
| Último encuentro de cada club, 92 sin repetir | 30 | 27 | 28 |
| Todos los 230 finalizados del 5 al 21 de diciembre | 61 | 56 | 54 |

Las muestras se solapan. El original se mantenía por defecto en esa versión. En los 89 de referencia el primer marcador pasó de 11 a 12 aciertos y el 1X2 de 46 a 45. Para llegar al 90 % del top 3 se necesitarían 81 de 89. Frente al original, la variante calibrada recuperó dos y perdió cuatro. La prueba exacta pareada de McNemar da p = 0,6875. Esta muestra ya se había consultado en iteraciones anteriores del proyecto. La comprobación verdaderamente nueva será la de pronósticos cerrados antes de jugar.

## Cómo se entrena

1. Se verifican identidad, localía, fecha, duplicados, marcadores y estadísticas. El modelo de equipo empieza tras tres partidos anteriores de ambos clubes. El once se construye a partir de partidos previos. Un jugador ausente no se considera automáticamente lesionado.
2. Se estiman la fuerza ofensiva y defensiva con ajuste por rival, la localía, la carga de partidos, rotación, rendimiento de los titulares, xG y señales de estilo. Las líneas calculadas a partir de posiciones se identifican como estimaciones. No hay seguimiento físico de jugadores.
3. Para los goles se comparan 84 configuraciones en cuatro bloques anteriores al 5 de diciembre. Se ajustan 144 combinaciones de ritmo, localía, diferencia de nivel y peso del original en predicciones de cortes anteriores. El ajuste eligió una mezcla geométrica al 50 % y un factor de 1,2 sobre la diferencia de goles en escala logarítmica. La etapa sin calibrar acertó 23 de los 89 en el top 3.
4. Se comparan 21 ajustes para las otras estadísticas. Las 100.000 simulaciones por encuentro sirven para estimar probabilidades. El entrenamiento y la evaluación se basan en partidos reales. Los resultados simulados pueden variar con la semilla, especialmente entre marcadores muy próximos.
5. Las predicciones individuales se condicionan a jugar. Se evalúa la mediana de conteos frente a la media anterior redondeada y se muestra la probabilidad de al menos una acción. Se excluyen los registros ausentes. El error absoluto de las medias continuas también se conserva en el JSON. Acertar ceros frecuentes, por ejemplo en asistencias, puede elevar la tasa de aciertos incluso sin anticipar correctamente quién asistirá.
6. En el panel, «Pronósticos guardados antes del partido» solo incluye registros con fecha de cálculo anterior al encuentro. Se conserva el primer pronóstico de cada modelo para el partido. Si se reprograma cambia su clave. El sistema evalúa los resultados al actualizar los datos en la Mini App. Las comparaciones de diciembre permanecen como referencia fija.

## Procedencia y límites

- [Open Matchday](https://github.com/oladeeayo/open-matchday), [PL Catalogue](https://github.com/oladeeayo/pl-catalogue) y fichas de ESPN. Resultados, estadísticas y jugadores. Las correcciones retrospectivas del proveedor pueden cambiar el histórico.
- [11footy](https://github.com/fm-devlab/11footy-dataset), CC BY-NC 4.0. Se agregan remates y se extraen formaciones de la entrega del 10 de noviembre.
- [XG Mind](https://github.com/ddzyx/xgmind-football-xg-dataset), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Se normalizan clubes y se cruzan resultados. Se conserva la primera revisión observada para cada encuentro. La edición abierta anuncia un retraso de 30 días. Para el cálculo se usa la fecha real de cada revisión consultada.
- [Eredivisie](https://github.com/TopMarx/eredivisie) y [Liga Portugal](https://github.com/TopMarx/ligaportugal) de TopMarx. Se conservan recuentos por equipo de estados de lesión, sin nombres ni diagnósticos. Los datos subyacentes pertenecen a sus proveedores.
- [Bundesliga](https://www.bundesliga.com/de/bundesliga/news/voraussichtliche-aufstellungen-14-spieltag-ausfalle-verletzungen-sperren-40460), [Cadena SER](https://cadenaser.com/nacional/2026/12/14/laliga-fantasy-jugadores-sancionados-y-lesionados-para-la-jornada-17-y-posibles-sustitutos-cadena-ser/), [PlayerManager](https://www.playermanager.info/2026/12/18/fantacalcio-guida-alla-formazione-tutti-gli-assenti-della-16-giornata/) y boletines puntuales. Las fechas y enlaces están en partes_2627.json y fuentes_recientes.py. Los recuentos de prensa se incorporaron manualmente. Pueden incluir jugadores en revisión. Carecer de un parte válido deja un valor ausente. No se asume que el club esté sano.
- Las temporadas pasadas están excluidas. Estos cálculos son reconstrucciones a partir de estadísticas finalizadas y cortes disponibles. Para los agregados históricos sin marca de publicación se usa la fecha del encuentro ya terminado. El historial no garantiza que todos los proveedores publicaran en ese mismo momento.

## Reproducción

Desde la raíz del proyecto, con el entorno de Python y NumPy, los pasos reproducibles son los siguientes.

```powershell
python modelo_europa/fuentes_recientes.py
python modelo_europa/evaluar_temporal.py
python modelo_europa/actual.py --local
```

La opción `--descargar` de fuentes_recientes.py busca nuevos cortes. La actualización habitual de la Mini App refresca las fuentes automáticas, conserva los partes manuales y vuelve a entrenar con los nuevos resultados. No se ejecuta un ciclo infinito sobre la misma prueba. La auditoría queda en salida/evaluacion_temporal.json, salida/partidos_temporales.csv y salida/fuentes_2627.csv.
