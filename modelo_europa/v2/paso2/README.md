# LuckyGuy · V2 experimental del marcador

Abre [el informe interactivo](resultados/informe.html) en un navegador local. El selector permite contrastar tres muestras que se solapan. El bloque de diciembre es la prueba reservada. El resto aporta contexto y no debe sumarse a ese bloque.

| Muestra | Partidos | Top 3 V2 | Top 3 de referencia | Diferencia V2, IC del 95 % en puntos porcentuales |
| --- | ---: | ---: | ---: | ---: |
| 1 al 22 de diciembre de 2026 | 251 | 70 | 59 de Híbrido J2 | +4,38 [−1,63 a +9,16] |
| Temporada 2026/27 desde J2 | 1.320 | 363 | 353 de Híbrido J2 | +0,76 [−1,32 a +2,86] |
| Con el perfil Híbrido completo disponible | 92 | 27 | 29 de Híbrido | −2,17 [−6,67 a +12,50] |

Híbrido J2 corresponde al campo `movil`. El perfil habitual `hibrido` dispone de pronósticos completos en 92 partidos. Las diferencias de top 3 admiten tanto mejoras como retrocesos. En diciembre, las frecuencias de marcador por liga acertaron 72 de 251 en el top 3. Se recomienda conservar el modelo en servicio.

## Datos y entrenamiento

- Se leyeron 9.593 resultados de las tres temporadas anteriores y 1.410 de 2026/27 hasta el 22 de diciembre. La jornada inicial de cada liga sirve para construir el historial. La comparación actual comienza en la segunda.
- El código lee el inventario de la fase 1, sus fuentes locales y la copia en `informes/revision_j2/copia/modelo_europa`. La evaluación histórica es una reconstrucción. Puede haber correcciones de proveedores posteriores a la fecha del partido. Los horarios originales de publicación de cada variable no siempre están registrados.
- Se ajustó un Poisson regularizado por equipo, con base de goles de su liga en los 365 días previos. Las cinco variables elegidas son localía, fuerza ofensiva, defensa rival, forma ofensiva propia y forma defensiva rival. Las dos últimas usan hasta diez partidos con peso decreciente y ajuste por rival. Los equipos sin historial parten de la media de liga.
- Se evaluaron 27 configuraciones en 4.297 partidos de validación temporal. Solo se usó la pérdida logarítmica del marcador para elegir. Ganó la variante con semivida de 300 días y penalización L2 de 15. Añadir el intervalo entre partidos de liga y la continuidad de los dos últimos onces no redujo suficientemente la pérdida para ganar. Las bajas, el cambio de entrenador y los onces confirmados carecían de cobertura histórica o trazabilidad previa suficiente para este núcleo.
- Cada corte se ajusta con partidos de fechas anteriores. Para el historial de la temporada se exigen también jornadas anteriores. Diciembre quedó fuera de la selección y del ajuste de coeficientes. Se fijaron los parámetros con 10.752 partidos hasta el 30 de noviembre. La forma se actualiza antes de cada fecha con resultados ya conocidos. La evaluación desde J2 usa el modelo que se habría elegido en cada corte anterior.
- La V2 calcula directamente la distribución conjunta de goles de dos Poisson independientes. Se exportan las probabilidades local, empate y visitante, los cinco marcadores principales y una estimación de goles por equipo. Otras estadísticas quedan fuera de este núcleo.
- Los marcadores propuestos y el 1X2 de cada híbrido proceden de la copia guardada. Para medir la pérdida incluso cuando el resultado queda fuera de sus cinco opciones, se reconstruye la probabilidad del marcador observado con la distribución del simulador de la copia. La referencia por liga suaviza las frecuencias con 40 partidos equivalentes.
- El informe incluye log loss, RPS, Brier, error de calibración de la opción más probable en diez intervalos y aciertos. Los intervalos se calculan con 10.000 remuestreos pareados por fecha, semilla 20261223. Diciembre tiene 17 fechas, por lo que la incertidumbre es considerable.

## Mercados

La [muestra de Betfair España](referencia_betfair.json) registra las fichas y los umbrales observados el 23 de diciembre de 2026. Se exige coincidencia de liga, local, visitante y fecha. Se usa una línea de medio punto publicada para ese partido y se calcula la probabilidad sobre ella. Cuando hay varias líneas de goles se toma como referencia una de precios equilibrados entre ambos lados. El archivo conserva los umbrales y enlaces, sin histórico de cuotas. La disponibilidad depende de la hora y el país.

Hay 71 encuentros con al menos un mercado contrastado entre 120 programados. En 49 no se encontró una referencia verificable. Las selecciones se ordenan por probabilidad y se destacan solo las de al menos el 70 %, sin forzar una cantidad. El umbral es un criterio de presentación. Falta evaluar los aciertos de esas selecciones una vez finalizados los encuentros. Los córners solo se incluyen si existe una simulación de Híbrido J2 para la misma línea y se distinguen de las predicciones de la V2. Las líneas no intervienen en el entrenamiento.

## Reproducción

Desde esta carpeta, con Python 3.12, NumPy y las dependencias del proyecto disponibles, ejecutar en orden los siguientes comandos. Se requiere conservar la copia histórica y los archivos locales de la fase 1.

```powershell
$env:PYTHONDONTWRITEBYTECODE = "1"
$env:OPENBLAS_NUM_THREADS = "1"
python evaluar.py
python mercados.py
python informe.py
python test_v2.py
```

Los resultados de referencia están en [resultados](resultados/). Los archivos JSON de la raíz de esta carpeta son del ajuste inicial. La secuencia anterior regenera los entregables de resultados usando datos locales, sin publicar en Telegram ni modificar el registro real.

- [Coeficientes y fecha de corte](resultados/modelo.json)
- [Selección cronológica](resultados/seleccion.json)
- [Intervalos y calibración](resultados/evaluacion.json)
- [Comparativa por partido](resultados/por_partido.csv) y [por liga](resultados/por_liga.csv)
- [Pronósticos del experimento](resultados/pronosticos.json) y [líneas identificadas](resultados/lineas.csv)
- [Pruebas](resultados/pruebas.txt)
