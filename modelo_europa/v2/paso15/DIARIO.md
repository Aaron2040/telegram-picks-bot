# Sellado conjunto 1.0

LuckyGuy-Sellados revisa la agenda de las diez ligas cada hora. Selecciona los inicios entre ahora y 25 horas, marca como tardíos los que ya están por debajo de 23 horas y descarta encuentros ya iniciados. El primer lote reúne las previsiones ya emitidas sin cambiar sus fechas. Los partidos que ya comenzaron aparecen como anteriores, sin lote retrospectivo. Cualquier discrepancia de horario se informa para revisión.

Los lotes locales se crean en exclusivo y su nombre verifica el SHA-256 del contenido. La huella pública identifica cada ficha conjunta. Las emisiones individuales conservan su hora de origen, incluso si anteceden en días a la agrupación. Se consultan las últimas capturas M1 archivadas de dos o más casas y las emisiones compatibles de X5.1. No se reconstruyen cuotas que falten. X5.2 copia X5.1 y cambia solo los remates de cada equipo por V2. Es una comparación en papel separada, sin promoción.

SELLADOS.csv indica la causa de cada ausencia, estimaciones por equipo en JSON, terna local/empate/visitante y los tres marcadores. M1 y R1.1 solamente estiman goles entre esos conteos. El tamaño corresponde a finales verificados por modelo. Menos de 300 finales es muestra insuficiente. Las correcciones de resultados nunca cambian el pronóstico.

- Ensayo local sin escritura con `python -m modelo_europa.v2.paso15.diario --ensayo`.
- Sellar y publicar con `python -m modelo_europa.v2.paso15.publicar_sellados`. Solo publica las dos tablas en x5-especialistas.
- El control independiente de la tarea de finales ejecuta `python -m modelo_europa.v2.paso15.diario --vigilar`. Tras 24 horas sin éxito avisa por privado al administrador. Necesita el equipo encendido y sesión de Windows para estas dos tareas.
