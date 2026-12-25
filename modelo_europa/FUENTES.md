# Laboratorio europeo · Modelos históricos

[Abrir el informe interactivo](salida/informe.html) · [Prueba de 49 encuentros](salida/prueba_49.csv) · [Prueba de 10 ligas](salida/resultados_10_ligas.csv) · [Prueba de jugadores](salida/prueba_jugadores.csv)

## Lectura de los resultados

Los dos conjuntos tienen diferentes temporadas, competencias y campos. No combinar sus porcentajes. No son estimaciones en directo. Estos experimentos no modifican Telegram ni publican pronósticos.

- **Modelo detallado.** 1.826 partidos, 3.071.395 eventos y 50.587 actuaciones de 2017/18, en Inglaterra, España, Francia, Italia y Alemania. Se reserva íntegra la última jornada de cada liga (49 partidos, 98 equipos). Se excluye cualquier partido reservado de todos los ajustes. El modelo usa cinco encuentros como mínimo de cada equipo. En el primer corte se ajustó con 1.502 encuentros y en el segundo con 1.531. Los datos cargados son retrospectivos y pueden incluir correcciones de la fuente posteriores a la jornada.
- **Validación secuencial.** Entre enero y el 11 de mayo de 2018 se pronosticaron 839 partidos por bloques mensuales. Para cada bloque, la elección de configuraciones se basa solo en meses anteriores, desde noviembre de 2017. Se acertaron 453 resultados, frente a 378 al elegir siempre al local. Los 839 se usan también para el ajuste previo a la prueba final. No sumarlos a la prueba como observaciones independientes adicionales. [Errores mensuales agregados](salida/validacion_secuencial.csv).
- **Prueba final detallada.** 34/49 pronósticos 1X2 y 3/49 marcadores redondeados exactos. De los 49, 30 se resolvieron con victoria local. La ventaja observada es pequeña y la muestra insuficiente para sostener que se repetirá. El modelo no seleccionó el empate como primera opción en ninguno de los 839 ni en los 49. Mejorar la calibración de los empates exige evaluar la siguiente versión en otras temporadas, sin rescatar esta misma prueba como si fuera nueva.
- **Jugadores.** Candidatos de las últimas cinco jornadas del club. Se modelan conteos esperados incluida la posibilidad de no jugar. No se utiliza el once final como entrada. Si el jugador no figura en la alineación o sustituciones, su etiqueta se toma como cero. El modelo se evaluó en 1.938 combinaciones jugador-partido. En error absoluto medio, predecir siempre cero fue mejor en todas las variables individuales. El modelo mejora la raíz del error cuadrático, sensible a jugadores con mucha actividad. No se considera validado para uso individual. Ver [métricas](salida/metricas_jugador.csv).
- **Segundo modelo.** Sobre 6.004 resultados CC0, con ventanas de 5 y 30 partidos y regularización hacia una media inicial. Solo modela goles y 1X2. Usa el último partido disponible de cada equipo de la última campaña recogida por liga y congela el ajuste antes de cada fecha. En total 45/89, frente a 47/89 del local. Se usan los nombres de club de la fuente y los cambios de nombre pueden acortar historiales. El corte para siete ligas es septiembre de 2026, Bélgica y Turquía llegan a noviembre de 2025 y Dinamarca a marzo de 2025. Bélgica y Dinamarca se limitan a fase regular. El archivo no representa necesariamente el último partido jugado en la vida real.

## Método y definiciones

Regresiones de Poisson con penalización L2. Se prueban cuatro conjuntos de variables y cinco penalizaciones. Por cada estadística se promedian las tres opciones de menor pérdida de Poisson en validación. Se incorporan rendimiento propio y concedido, forma reciente, localía, descanso, continuidad del último técnico observado y aproximaciones de estilo mediante pases, centros, duelos y zona de finalización. No hay seguimiento de posiciones sin balón, bajas verificadas, árbitro confirmado ni un modelo que reconstruya directamente la táctica. El historial directo entre dos clubes no se emplea.

Se generan 10.000 escenarios reproducibles por partido de cierre con el identificador del partido como semilla. La simulación correlaciona acciones mediante ritmo, dominio, intensidad y severidad compartidos. Las dispersiones son supuestos exploratorios. Se simulan conteos, no cronologías espaciales. La estructura garantiza goles ≤ tiros al arco ≤ tiros. No hay un proceso separado para autogoles. Los intervalos P10–P90 describen simulaciones, no garantías de cobertura. [Escenarios](salida/escenarios.npz) guarda los identificadores y un tensor de 49 × 10.000 × 2 × 7, local antes que visitante, orden de métricas en preparar.py.

- Goles del resultado oficial. Remates de evento 10 y subtipos 33 y 35. Al arco si figura la etiqueta de precisión o gol, excluyendo bloqueos. Córners ejecutados, subtipo 30. Faltas de los subtipos 20, 21 y 27. Amarillas incluyen la segunda, expulsiones incluyen roja directa y segunda amarilla. Las reglas externas pueden contar de otra manera.
- Barridas son acciones etiquetadas 1601 y no todas las entradas. Faltas recibidas se aproximan con el duelo rival inmediatamente anterior dentro de tres segundos. Esta última variable no es una etiqueta fiable. Los minutos aproximados se derivan de las sustituciones, sin tiempo añadido ni corrección por expulsión.
- Media previa equivale a la suma de las medias de cada equipo en la misma temporada hasta el día anterior. El error absoluto usa la media estimada sin redondear. Exactos usa redondeo al entero más próximo, con medio hacia arriba. Los rangos de tolerancia de metricas.csv son descriptivos y se distinguen de aciertos exactos.

## Reproducir

Se utilizó Python 3.12 con NumPy 2.3.5. Desde este directorio, ejecutar en orden con el intérprete que tenga NumPy instalado.

```text
python preparar.py
python entrenar.py
python calendarios.py
python resultados_europa.py
python verificar.py
python informe.py
```

Los ficheros originales se almacenan en datos. No hace falta red para repetir el cálculo si la caché está completa. El informe se abre sin conexión. Los modelos guardados en salida son JSON y se verifican contra las matrices de entrada y simulaciones. La auditoría también altera deliberadamente etiquetas finales en memoria y comprueba que las variables de entrenamiento permanecen idénticas.

La auditoría opcional de API-Football lee la variable de entorno local API_FOOTBALL_KEY. El comando python api_futbol.py --temporada 2024 --limite 30 realiza hasta 30 peticiones nuevas por ejecución y utiliza caché persistente. Revisar la cuota restante antes de lanzarlo. No incluye la clave en ningún archivo. Genera un inventario de campos y no mezcla definiciones de proveedores. No se ha usado una cuenta real para este experimento. La auditoría por sí sola no entrena con datos de la API.

## Procedencia y licencias

- Luca Pappalardo y Emanuele Massucco (2019), [Soccer match event dataset, Wyscout](https://doi.org/10.6084/m9.figshare.c.4415000). [Eventos](https://figshare.com/articles/dataset/Events/7770599), [partidos](https://figshare.com/articles/dataset/Matches/7770422), [jugadores](https://figshare.com/articles/dataset/Players/7765196) y [equipos](https://figshare.com/articles/dataset/Teams/7765310). [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Referencia metodológica de Pappalardo et al., [Scientific Data](https://doi.org/10.1038/s41597-019-0247-7). Se filtraron cinco ligas y se transformaron acciones en agregados y predicciones. Los autores originales no avalan estas estimaciones.
- OpenFootball, [football.json](https://github.com/openfootball/football.json) y [europe](https://github.com/openfootball/europe), dominio público. La columna fuente del calendario conserva la ruta utilizada. Conservar la caché para reproducir la misma instantánea.
- No se usaron datos de Football-Data.co.uk, Flashscore ni Sofascore para entrenar.
