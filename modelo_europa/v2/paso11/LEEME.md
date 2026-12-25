# LuckyGuy | Ensayo de empates y competiciones europeas

Abre LuckyGuy_Europa.html en el navegador. Funciona sin conexión. Las pestañas Comparación, Ligas y Torneos UEFA son independientes de la Mini App de Telegram. La vista no modifica datos del bot, perfiles ni pronósticos oficiales.

## Muestra y método

Se cotejaron las 1.320 filas desde la jornada 2 de las diez ligas de 2026/27. Las 120 pendientes al 22 de diciembre no puntúan. Este ensayo reentrena capas sobre las previsiones V2 guardadas en paso9, reutilizando sus medias de goles, cantidades por equipo y probabilidades 1X2. No cambia el núcleo de las ligas ni su instantánea.

Para detectar empates se probaron ocho variables de la propia previsión (total de goles previstos, diferencia absoluta y con signo, diferencia de probabilidades absoluta y con signo, probabilidad de empate, discrepancia con el híbrido y equilibrio de tasas), luego otras catorce de forma, ritmo, tiros, producción y empates previos, y diez de actividad europea. La regresión logística se ajusta con la probabilidad de empate de la V2 como referencia, regularización y estandarización del historial anterior al mes evaluado. La activación de X es una decisión aparte. El modelo elige la X según la razón entre su probabilidad y la de la victoria más probable. Un umbral de 0,70 no equivale a un 70 % de probabilidad.

El ajuste de marcadores corrige la frecuencia relativa de nueve grupos y se entrena otra vez al comienzo de cada mes. Las primeras previsiones usan los valores de partida. Para proteger el top 3 se conserva el conjunto y se permite cambiar el orden cuando lideraba el 1-1. Una prueba libre anterior sustituyó parte de ese conjunto y acertó 367, frente a los 370 de partida. La variante protegida disminuye los 1-1 principales de 913 a 841 y mejora el primer marcador de 125 a 126. Los tres marcadores de cada partido son los mismos por construcción.

En los 1.069 partidos anteriores a diciembre, el ajuste seleccionado dio 599 resultados 1X2, frente a 597. La selectiva se fijó por aciertos 1X2 y luego empates correctos en ese tramo. La regla del marcador prioriza top 1 y después menos 1-1. En diciembre ambas versiones acertaron 124 de 251 en 1X2 y 73 en top 3. La selectiva no eligió X en diciembre. Su pérdida logarítmica en todo el periodo es ligeramente peor. La mejora en aciertos no prueba superioridad estadística. El historial se había usado en fases anteriores del proyecto.

El perfil Más empates conserva las probabilidades de la V2 base y usa el cociente de 0,70. Detecta 17 de 307 empates en 47 intentos, incluidos cinco de ocho elecciones de diciembre. Su precisión al elegir empate fue 36,17 % y su sensibilidad para el empate fue 5,54 %. Ganó 17 decisiones y perdió otras 17 que acertaba el perfil original. Se eligió tras mirar todos los resultados. La evaluación futura debe ser prospectiva.

## Europa

Se verificaron 324 resultados de fase de liga de 2026/27 con la copia local de Open Matchday y los calendarios de ESPN. En la copia había 18 duplicados. Para 18 fichas con huecos se completaron estadísticas desde ESPN. Los 108 puestos siguen el orden de ESPN y se comprobaron los partidos jugados, victorias, empates, derrotas, goles y puntos. Las clasificaciones actuales se usan para consulta, sin alimentar partidos pasados. Las webs de UEFA permiten contrastar las tablas.

La adaptación internacional es independiente del ensayo nacional. Usó 396 partidos internacionales de las fases de liga de 2025/26. Aprendió fuerzas de ataque y defensa por club, localía y diferencias entre torneos mediante regresión de Poisson regularizada. Semivida de un año y penalización de 7 a los efectos de equipo. Se incorporan hasta diez partidos nacionales previos por equipo cuando existen. Hay enlaces de 61 de 108 clubes con las diez ligas en la temporada actual. Cuando faltan antecedentes se usa una referencia neutral. Las temporadas con remates combinan goles y una estimación que pondera 25 % el volumen de tiros y 75 % los tiros a puerta. Las cantidades usan los promedios europeos previos de cada torneo con ajuste por equipo. No se transfirieron las reglas nacionales de empate. Hubo 52 empates y ninguna X favorita al evaluar las tres competiciones. Es una referencia inicial.

Cada partido europeo usa información anterior al inicio de su jornada. Las J7 y J8 de Champions y Europa comparten el corte del 22 de diciembre de 2026. Se deben revisar tras J7. La fase de liga de Conference terminó y sus eliminatorias no estaban sorteadas al consultar los datos el 24 de diciembre UTC. La vista es una instantánea y no consulta fuentes en vivo.

## Archivos

- comparacion.csv contiene los 3 perfiles, agregados por liga y por periodo. Los cortes se solapan.
- pronosticos_liga.csv reproduce las elecciones individuales. Las probabilidades se guardan de 0 a 1.
- clasificaciones.csv, calendario.csv y estadisticas_uefa.csv contienen las tablas y la comparación internacional.
- ajuste_final.json guarda los parámetros de decisión mensual, métricas y los intervalos de 5.000 remuestreos por fecha. Los intervalos se ordenan como selectiva menos base en 1X2, más empates menos base en 1X2 y diferencia de top 1 en ambos perfiles.
- Los JSON de resultados conservan los parámetros y las comparaciones de los ensayos descartados. En los registros internos de decisión 0 representa local, 1 empate y 2 visitante. Los CSV lo representan en la forma habitual 1, X, 2.
- procedencia.json contiene los enlaces de datos de ESPN y las horas de consulta. El HTML incorpora enlaces a las tres tablas oficiales y al sorteo de Conference.

Para repetir el cálculo dentro del proyecto se requieren las copias de datos de las fases anteriores y el entorno Python local. El orden es fuentes_uefa.py, europa.py, completar.py, base_empates.py, selectiva.py, comparar.py, torneos.py, verificar_ensayo.py y construir.py. Las primeras descargas están fijadas a los meses de la prueba. El importador valida el tamaño de las fases y debe actualizarse cuando se hayan disputado más jornadas. No es un servicio de actualización automática.
