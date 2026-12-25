# V2 · Tres bloques evaluados por separado

[Abrir informe](resultados/informe.html) · [Validación](resultados/validacion.csv) · [Comparación de estadísticas](resultados/resumen_estadisticas.csv) · [Resultados por liga](resultados/por_liga.csv)

## Alcance

Se reutiliza la copia local con fecha de corte del 22 de diciembre de 2026, las [fuentes del inventario](../FUENTES_V2.md) y el código de los pasos anteriores en modo de lectura. No se conecta a Telegram ni se reemplaza la V2 del paso 4. Se comparan únicamente encuentros comunes a todos los perfiles de cada muestra.

El control BT es la V2 con remates a puerta, finalista del paso anterior. Su composición se mantiene fija para medir el efecto de cada señal. Se reconstruyeron sus 1.440 pronósticos y se comprobó que las medias de goles reproducen las de la variante de remates del paso 3. Este control es distinto de la selección móvil de ganadores mensuales del paso 4. Los 120 partidos pendientes permanecen fuera de las métricas.

## Datos previos por equipo

- Q mide calidad mediante xG por remate generado y permitido. Se usan hasta veinte encuentros con tiros y xG disponibles, con suavizado equivalente a 30 tiros de 0,105 xG. Se combinan por partido xG y remates, cuya definición puede variar por proveedor. Las grandes ocasiones registradas directamente solo cubren 42 partidos de la temporada.
- P mide el volumen de remates y córners a favor y en contra en hasta quince partidos. Se interpreta como insistencia ofensiva. El historial carece de recuperaciones altas y secuencias para cuantificar presión tras pérdida o pases permitidos por acción defensiva.
- T mide los contrastes de posesión, precisión de pase, remates por pase en función de la posesión rival, atacantes frente a centrales, amplitud y presencia en mediocampo. Se ponderan hasta diez partidos previos. Las posiciones son las declaradas para los titulares de partidos anteriores. Son aproximaciones a la estructura táctica, sin seguimiento espacial continuo.

Los perfiles ponderan la antigüedad y el orden de las actuaciones. Se excluyen la misma fecha, las jornadas iguales o posteriores de esa liga y registros con más de 540 días. Las ausencias de datos se neutralizan en la regresión centrada. La entrega de los xG actuales debe ser anterior al día del partido. Para las fuentes sin fecha de primera publicación acreditada se supone disponibilidad al día siguiente del partido. La reconstrucción retrospectiva puede contener revisiones.

## Selección y prueba

Se utiliza Poisson con penalización L2. La selección se hizo por pérdida logarítmica del marcador sobre 4.297 partidos previos a diciembre. Se exportó únicamente el [modelo finalista](resultados/modelo_v2.json), P, para investigación. Los archivos de auditoría conservan las predicciones de las alternativas. El ajuste final de goles incluyó 10.752 partidos hasta el 30 de noviembre. En diciembre se actualizan los historiales antes de cada partido, manteniendo fijos los coeficientes. Este mes ya se consultó en experimentos anteriores. Los 1.320 partidos incluyen datos de desarrollo. Son precisas nuevas fechas para una confirmación prospectiva.

Los nueve conteos adicionales se ajustan con la temporada actual, por mes, usando el historial de cada acción a favor y permitida al rival. Para los primeros cortes con menos de 50 observaciones de entrenamiento se usa la media de liga contraída hacia la media europea previa. Los límites de coherencia impiden predecir más tiros a puerta o bloqueados que remates disponibles y más paradas que tiros a puerta rivales.

El Híbrido habitual tiene pronósticos completos para 92 partidos. Se utiliza Híbrido J2 en las series de 251 y 1.320. Cada comparación utiliza las probabilidades y los marcadores almacenados. La pérdida del marcador del Híbrido usa la densidad reconstruida de la copia. Para los conteos se comparan las medias del panel, con redondeo al entero más próximo para los aciertos y sin redondeo para el error absoluto. El total se redondea tras sumar. Los intervalos del 95 % se calculan con 10.000 remuestreos emparejados por fecha completa. Son comparaciones exploratorias sin corrección por multiplicidad.

## Reproducción local

Con Python 3.12, NumPy, las dependencias del proyecto y las copias anteriores disponibles, ejecutar desde esta carpeta en este orden.

```powershell
$env:PYTHONDONTWRITEBYTECODE = "1"
$env:OPENBLAS_NUM_THREADS = "1"
python entrenamiento.py
python evaluacion.py
python historial.py
python test_senales.py
python informe_local.py
```

[Pronósticos](resultados/pronosticos.json) · [Comparación por equipo](resultados/estadisticas_por_equipo.csv) · [Intervalos y calibración](resultados/comparacion.json) · [Control de cobertura](resultados/historial_comparable.json) · [Pruebas](resultados/pruebas.txt)
