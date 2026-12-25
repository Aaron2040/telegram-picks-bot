# V2 | Goles esperados y remates a puerta por separado

Abrir [informe.html](resultados/informe.html). Este experimento lee los datos del paso 2, la copia de diciembre y el inventario local. El bot, la Mini App y el registro de pronósticos permanecen fuera de la escritura del experimento.

## Qué cambió

Se mantuvieron las cinco variables de la V2 base, la semivida de 300 días y la regularización L2 de 15. Ese núcleo había sido elegido con los datos previos en todos los cortes de la temporada 2026/27. Se reestimaron todos los coeficientes en cada variante. Una añade el xG generado por el equipo y el concedido por su rival. La otra incorpora los remates a puerta a favor y en contra. Cada variante tiene siete variables.

Los registros de liga se normalizan frente a la media histórica reciente de la competición. Se aplican más peso a los últimos partidos y una contracción equivalente a cinco encuentros de liga. Se comparan historiales de hasta 5, 10, 20 y 40 partidos dentro de 540 días, con y sin ajuste de localía y fuerza del oponente previo. Las ocho configuraciones por variante se comparan por pérdida logarítmica de marcador en bloques cronológicos. Los goles finales y datos posteriores quedan fuera de los predictores del propio partido. Cuando no hay observaciones anteriores se anula la contribución de la variable centrada, sin asignarle cero goles o remates al equipo.

La selección utiliza 4.297 encuentros de validación anteriores a diciembre. Ambas variantes eligieron 40 partidos con ajuste. El modelo final utiliza 10.752 partidos de las temporadas 2023/24 a 2026/27 hasta el 30 de noviembre de 2026. Los cortes anteriores se reentrenan únicamente con resultados previos. Las predicciones de diciembre se actualizan con la forma previa de cada equipo, manteniendo los coeficientes fijos. Diciembre ya fue examinado en el paso 2. Sirve para comparar las nuevas variables, aunque será importante validar en nuevas jornadas.

## Disponibilidad de las estadísticas

- [Fuentes y condiciones del inventario](../FUENTES_V2.md). Se cruzan fecha, liga y equipos en orden local y visitante. Se exige que el marcador histórico coincida. Para los remates a puerta se comprueba que las dos cifras del panel coincidan con los archivos de resultados y que no superen los tiros totales.
- De los 1.410 partidos de esta temporada, hay 1.047 con xG fechados, 705 de XG Mind y 342 de 11footy, tomando la primera entrega identificada. Solo se usan desde el día siguiente a la entrega. Se excluyen las 81 mediciones adicionales sin fecha de revisión acreditada.
- Los 1.410 encuentros tienen remates a puerta de Open Matchday. Para esos datos y las estadísticas históricas de XG Mind sin fecha de publicación se asume disponibilidad a partir del día siguiente al partido. No se pueden descartar revisiones retrospectivas.
- El filtro de cobertura requiere al menos cinco partidos previos con cada señal para los dos equipos y que la última observación de cada uno proceda de los 45 días anteriores. Es un análisis adicional sin reajuste.

## Lectura de los resultados

El Híbrido habitual aporta 92 pronósticos completos, mientras Híbrido J2 dispone de 1.320 reconstrucciones por jornada. Los 251 de diciembre se incluyen en esos 1.320. Las muestras se solapan. Los aciertos del top 3 se cuentan por partido una sola vez. El intervalo del 95 % remuestrea 10.000 veces las fechas completas, usando las mismas fechas para los modelos en cada repetición, semilla 20261223. Las diferencias frente a V2 base permiten distinguir el aporte de cada señal de las diferencias que ya existían con el Híbrido.

Los CSV detallan [cada partido](resultados/por_partido.csv), [cada liga](resultados/por_liga.csv) y la [cobertura por temporada](resultados/cobertura.csv). En [comparacion.json](resultados/comparacion.json) están las métricas emparejadas con sus intervalos. El experimento no reemplaza ningún perfil.

## Reproducción

Desde esta carpeta, con el entorno Python 3.12 del proyecto y NumPy, conservar los datos congelados del paso 2 y ejecutar en orden los siguientes comandos.

```powershell
$env:PYTHONDONTWRITEBYTECODE = "1"
$env:OPENBLAS_NUM_THREADS = "1"
python entrenar_bloques.py
python comparar.py
python test_bloques.py
python generar_informe.py
```

Los archivos de [coeficientes](resultados/modelos.json), [selección temporal](resultados/validacion.json) y [pronósticos](resultados/pronosticos.json) permiten reproducir y auditar las variantes por separado. Las 120 previsiones de partidos aún pendientes en la copia se excluyen de toda métrica de acierto.
