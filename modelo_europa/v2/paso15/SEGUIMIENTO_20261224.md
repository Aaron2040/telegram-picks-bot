# LuckyGuy · Seguimiento prospectivo 2026/27

**Corte del 24 de diciembre de 2026, 21:28 UTC.** El primer inicio registrado es el 26 de diciembre a las 12:30 UTC. El objetivo es comparar predicciones emitidas antes de jugar con sus resultados. Todavía no hay resultados de esta muestra y no se ha promovido un retador.

## Estado de la prueba

| Indicador | Cantidad |
|---|---:|
| Partidos registrados con Híbrido J2, V2 y V2 calibrada | 120 |
| Partidos con cuotas de bet365 y otra casa como mínimo | 20 |
| Sin ninguna casa | 100 |
| Capturas de ternas 1X2 entre todos los lotes | 760 |
| Entradas del libro principal todavía pendientes | 7 |
| Entradas de Factor suerte todavía pendientes | 8 |
| Partidos con liquidación y CLV medible | 0 |
| Variables nuevas archivadas con hora UTC y fuente | 490 |

Los dos libros pueden incluir el mismo encuentro. Sus saldos se calculan por separado. No hay apuestas reales ni en directo. Las cuotas automáticas corresponden a la Premier League. La misma ruta de Open Matchday devolvió HTTP 404 para las otras nueve ligas. La ausencia de esa fuente no significa que el evento carezca de mercado.

[Partidos sin cuotas al corte](resultados/sin_cuotas.csv) · [Reporte de la última ejecución](privado/jornadas/2026-12-24T212809751345Z-8ff9ff0d28e742d1855f8f7835e29bf1/reporte.md) · [Diferencias de calendario](privado/jornadas/2026-12-24T212809751345Z-8ff9ff0d28e742d1855f8f7835e29bf1/cambios.json) · [Control de clubes](resultados/clubes_2526_2627.csv)

## Referencia anterior

| Muestra histórica | 1X2 | Top 1 exacto | Top 3 exacto | Log loss | RPS |
|---|---:|---:|---:|---:|---:|
| V2 activa desde J2, 1.320 partidos | 727 (55,08 %) | 125 (9,47 %) | 370 (28,03 %) | 0,9684 | 0,1984 |
| V2 activa desde noviembre, 557 partidos | 305 (54,76 %) | 60 (10,77 %) | 161 (28,90 %) | 0,9670 | 0,1969 |

La segunda fila es un subconjunto de la primera. Estos valores proceden de [la comparación archivada](resultados/comparacion.csv). No se repitió la selección de variantes sobre esa muestra. No hay evidencia nueva de precisión o rentabilidad.

## 1. Cuotas y regla fijada

La política consta desde el **24/12/2026 a las 21:12:37 UTC**. Se usa bet365, seleccionada por el administrador. La entrada se determina con la V2 calibrada congelada. El libro principal toma una unidad en el signo de mayor EV estrictamente superior al 5 %. Si empatan se sigue el orden 1, X, 2. Se evalúa la última instantánea conocida al fijar la política y, si no cumple, las actualizaciones en orden de recepción hasta la primera que cumpla. Las capturas posteriores no cambian esa entrada.

Para cada casa se toma la última hora observada, con la recepción como desempate. Las dos horas tienen que preceder al inicio registrado. El cierre es la mejor aproximación disponible a partir de nuestras capturas. No se garantiza que sea la última cotización publicada por la casa. La cuota de entrada tampoco acredita que se pudiera ejecutar. La comparación de mercado normaliza los inversos de las tres cuotas de cada casa, toma la mediana por signo y vuelve a normalizar la terna. El EV se calcula como probabilidad por cuota menos uno.

En el [panel privado de Telegram](https://t.me/Sir_LuckyBot?startapp=modelo), abrir el partido y **Cuotas 1X2**. El formulario admite nuevas capturas con hora local que el servidor convierte a UTC. Se bloquea al inicio. Un cambio de horario sin resolver también bloquea el formulario. El histórico queda conservado.

Archivos principales [politica.py](politica.py), [cuotas.py](cuotas.py), [app.js](../../../webapp/lab/app.js), [test_reglas.py](test_reglas.py) y [test_fases.py](test_fases.py). Pasaron 15 pruebas en esta fase.

## 2. Cierre de jornada

Desde la raíz del repositorio, con el entorno Python del proyecto, ejecutar un único comando.

```powershell
python -m modelo_europa.v2.paso15.jornada
```

Se descargan resultados y calendario de [Open Matchday](https://github.com/oladeeayo/open-matchday) para las diez ligas. Se comprueban liga, jornada, clubes, día y hora de inicio. Una reprogramación se conserva para revisión sin trasladar la previsión anterior ni combinar sus cuotas. Las discrepancias dejan un aviso. Una modificación de un marcador ya liquidado detiene la publicación para evitar correcciones silenciosas.

La puntuación usa exclusivamente el registro previo. La columna H corresponde al Híbrido J2. La columna V2 toma el 1X2 de V2 calibrada y el top 3 de V2 original. La confianza se clasifica con la probabilidad original del favorito. Las filas comunes exigen cuotas de mercado y ambas predicciones. El 1X2 mide ganador o empate. El RPS se divide entre dos. La calibración muestra confianza media y frecuencia de acierto por intervalos de diez puntos. El CLV es la cuota de entrada dividida por el cierre de la misma casa, menos uno. Se omite cuando falta una captura posterior.

Se publican directorios fechados en `privado/jornadas/`. Cada ejecución imprime su ruta. Las nuevas emisiones, los precios, las variables, los cierres y los informes se preparan juntos antes de publicar el lote por cambio de nombre. Si falla un paso obligatorio, sigue disponible la entrega anterior. Los datos opcionales ausentes se indican en el reporte. El registro original permanece intacto y los lectores incluyen los lotes adicionales.

Hay 1.708 encuentros en el calendario de origen. Los 120 de la muestra tienen la misma identidad y hora en la descarga. Otros 1.588 carecen de la pareja publicada de H y V2. El ciclo incorpora los siguientes cuando aparecen en los archivos del modelo. No genera una V2 nueva si el panel de paso 14 sigue congelado. Al normalizar las denominaciones quedaron 132 diferencias de calendario ajenas a la muestra, 104 de Eredivisie, 26 de Premier y 2 de Serie A.

Archivos [jornada.py](jornada.py), [datos_ciclo.py](datos_ciclo.py), [puntuacion.py](puntuacion.py), [registro.py](registro.py), [admin_lab.py](../../../tools/admin_lab.py) y [test_jornada.py](test_jornada.py). Pasaron cinco pruebas nuevas, incluidas reprogramaciones, duplicados e interrupción antes de publicar.

## 3. Variables que permanecen fuera del modelo

| Variable | Cobertura entre los 120 pendientes |
|---|---:|
| Posesión en los partidos anteriores | 120 (100 %) |
| Distancia al líder | 120 (100 %) |
| Distancia a la última posición europea identificable | 105 (87,50 %) |
| Distancia al primer puesto de descenso directo identificado | 76 (63,33 %) |
| Copa disputada de martes a jueves en los 21 días previos | 40 (33,33 %) |
| Recuento de bajas de ambos equipos | 29 (24,17 %) |
| Bajas con nombres, once anunciado, formación anunciada, árbitro, declaraciones y ataques | 0 cada una |

Se conservan los últimos diez partidos de liga con datos de posesión disponibles dentro de esa ventana. Las distancias se calculan por puntos deportivos acumulados a partir de resultados anteriores, sin aplicar sanciones administrativas. Para las plazas europeas y de descenso se exigen zonas identificadas por ESPN para esa liga y temporada. Son referencias provisionales. En copas se conserva la fecha y los días de distancia. Una ausencia de registros no confirma que el equipo estuviera libre. No se sustituyen ataques por remates ni titulares confirmados por onces probables.

El proceso de onces consulta la ficha previa de ESPN en la ventana de dos horas. La información depende de lo que publique la fuente y de que esté activo el servidor. Para capturas manuales, consultar los identificadores en el archivo `pendientes.json` del lote y guardar un arreglo JSON con una entrada por observación. Ejemplo de estructura con marcadores de posición que deben sustituirse con información real.

```json
[
  {
    "id": "<id registrado>",
    "variable": "declaracion",
    "fuente": "<medio o club>",
    "valor": {"autor": "<nombre>", "texto": "<texto público>", "enlace": "<URL pública>"}
  }
]
```

```powershell
python -m modelo_europa.v2.paso15.variables --guardar captura.json
```

La hora se asigna en el servidor. Los campos por club siguen el orden local, visitante. Para `once` y `bajas` usar dos listas de nombres, y para `formacion` dos cadenas. En `arbitro` indicar el nombre. Los datos anteriores como `ataques` requieren también `hasta` con fecha ISO anterior a la captura. No se importa información posterior al inicio.

Archivos [variables.py](variables.py), [test_variables.py](test_variables.py) e integración en jornada, puntuación y servidor. Pasaron tres pruebas específicas.

## 4. Retadores

[experimentos.md](experimentos.md) se escribió antes de probar la lógica. [protocolo.py](protocolo.py) y [test_protocolo.py](test_protocolo.py) implementan las condiciones de comparación, el orden, el límite de tres y la primera hipótesis. Se probaron con tres controles sintéticos. El primer filtro de A espera 100 resultados con al menos dos casas. La propuesta inicial es 80 % modelo y 20 % mercado. Son decisiones de diseño previas al contraste. Hoy hay cero casos liquidados. B a E quedan inscritos y pendientes de las fuentes y de su turno.

Ningún retador puede aprobarse solo con el historial. El contraste exige al menos 300 partidos nuevos, intervalo de confianza del 95 % de la diferencia en log loss completamente por debajo de cero por fechas UTC y ningún retroceso en top 3. Los rechazos quedan en el lote. Un resultado favorable exige revisión antes de desplegar.

## 5. Factor suerte

Vista independiente mediante [suerte.py](suerte.py), [admin_lab.py](../../../tools/admin_lab.py), [index.html](../../../webapp/lab/index.html), [app.css](../../../webapp/lab/app.css) y [app.js](../../../webapp/lab/app.js). Fijé una cuota mínima de 4,00, EV positivo y un signo por partido. Los aciertos esperados son la suma de las probabilidades de las entradas liquidadas, que se contrasta con los aciertos observados. No cambia las probabilidades del modelo.

Pasaron las dos pruebas de [test_suerte.py](test_suerte.py). [muestra_ui.py](muestra_ui.py) y [probar.cjs](probar.cjs) verificaron Aston Villa–Leeds y Chelsea–Aston Villa con sesión simulada en Edge a 375 y 1.100 píxeles. Las rutas de datos usaron muestras locales y los recursos publicados respondieron por HTTPS. No se inició sesión en la cuenta personal del administrador.

## 6. Transición de campaña

[temporada.py](temporada.py) cruza los ID de ESPN, las tablas y los alias locales. De 2025/26 a 2026/27 se identificaron 180 equipos vigentes, 27 incorporaciones y 25 salidas por diferencia de participantes. El control no atribuye automáticamente motivos administrativos ni deportivos a las bajas. Dos pruebas de [test_temporada.py](test_temporada.py) comprobaron el bloqueo de temporadas incompletas y de archivos duplicados.

La campaña 2026/27 sigue abierta. Cuando se conozcan los integrantes de 2027/28 se debe contrastar el manifiesto de cierre con las fuentes oficiales y ejecutar el control antes de su primera jornada. La opción `--cerrar` exige resultados completos, participantes de ambas temporadas, documentos de origen, alias, altas, descensos y ventana válida de cierre. Su salida añade un directorio de solo creación a `modelo_europa/datos/historial_cerrado`. No reescribe la copia del modelo.

## Pruebas repetibles

```powershell
python -m unittest discover -s modelo_europa/v2/paso15 -t . -p "test_*.py"
python -m unittest discover -s tests -p "test*lab*.py"
```

El primer conjunto pasó 30 pruebas, el segundo 20. Las pruebas sintéticas comprueban la lógica. No miden la exactitud futura del modelo.
