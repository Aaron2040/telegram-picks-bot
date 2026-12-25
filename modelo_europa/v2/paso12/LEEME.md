# LuckyGuy | Entrenamiento conjunto de Híbrido J2, V2 y ensayo UEFA

Abre Comparacion.html en un navegador. Funciona sin conexión. La prueba es independiente de la Mini App y no cambia el registro oficial de pronósticos ni publica datos en Telegram.

## Lectura

Base es la versión anterior. Candidato es el ajuste elegido tras comparar toda la muestra de la temporada. Aunque sus coeficientes se reentrenan por fechas anteriores, la elección de la configuración sí conoce el periodo evaluado. No debe tomarse como validación futura.

Progresiva vuelve a elegir la configuración antes de cada mes de ligas o jornada europea con los datos entonces disponibles. Al inicio se retiene la referencia mientras haya menos de 350 partidos nacionales o 95 internacionales de validación previa. Al comparar el último corte se prueban los ajustes seleccionados antes de diciembre en ligas y antes de la primera fecha de J6 en UEFA. La prueba completa sigue siendo retrospectiva porque algunos hiperparámetros de origen y decisiones de investigación ya conocían esta temporada.

El Híbrido J2 representa la reconstrucción desde la segunda jornada. V2 corresponde al núcleo del archivo de goles del paso 9. Ambos comparten 1.320 finalizados y 120 pendientes de la copia del 22 de diciembre de 2026. El ensayo UEFA está separado, con 270 finalizados desde la segunda jornada y 72 pendientes. Las fechas y estados pertenecen al corte, no a una consulta en directo.

## Procedimiento

Se recalibran las distribuciones completas de los modelos de partida con una inclinación exponencial mediante máxima verosimilitud penalizada. Se compara el orden de todos los marcadores sobre una matriz de 24 por 24, con control de la masa de cola. La referencia conserva las elecciones originales del panel. La simulación del Híbrido se aproxima por integración de la mezcla de ritmo y dominio para ajustar el modelo. La V2 utiliza la matriz Poisson. Cada variante puede sustituir los tres marcadores.

Hay tres grupos anidados de variables y cuatro penalizaciones. Los antecedentes históricos, la ventaja local, el rendimiento reciente, el ritmo, tiros, presión, córners y el descanso se prueban en grupos. La clasificación de marcador da prioridad al top 3 y después al primer resultado, con límite de pérdida logarítmica. La rama independiente de 1X2 estima el empate y la dirección de la victoria. Al elegir X se compara su probabilidad con la más alta de las dos victorias, multiplicada por el umbral de la regla. La etiqueta xbase conserva la probabilidad original de empate. En los dos candidatos de liga, la mejora en la cantidad de empates detectados se debe a esa decisión junto al reparto local y visitante. No mejora el error Brier del empate. Los porcentajes 1X2 proceden de este clasificador separado y pueden diferir de sumar la matriz de marcadores.

El ajuste de conteos se entrenó con una pérdida robusta y penalización hacia la previsión previa. Los conteos de goles y rojas se mantienen en sus propias estimaciones originales. Se limitan los tiros a puerta y bloqueados de manera coherente con los remates y se recalculan las paradas. Las cifras de posesión y saques de banda compartidas no intervienen en los diez conteos.

## Archivos

- resultados/comparativa.csv recoge los tamaños, aciertos, errores y cambios del top 3 por modelo, perfil y periodo. Las filas por liga, mes y temporada se solapan.
- resultados/control.json contiene las políticas de cada corte, métricas, remuestreo emparejado de 5.000 muestras por fecha e intervalos en orden top 1, top 3 y 1X2. Son descriptivos y no compensan la selección de variantes.
- H, V2 y EU identifican los tres experimentos. Los archivos terminados y pendientes separan los pronósticos reconstruidos y los de encuentros sin marcador al corte. 1 significa local, X empate y 2 visitante. Los archivos de evaluación inicial, rejillas, coeficientes y matrices permiten revisar ensayos intermedios, que no sustituyen la comparación final de control.json.
- estadisticas.csv contiene cifras exactas y MAE por equipo y categoría. estimaciones_pendientes.csv conserva los nuevos conteos sin redondear.
- Los CSV utilizan punto y coma y codificación UTF-8. Los decimales utilizan punto.

Para reproducir dentro del proyecto local, con las instantáneas de las etapas anteriores y las dependencias de Python disponibles, ejecutar desde modelo_europa/v2/paso12 en este orden
1. reentrenar.py
2. medir_ajuste.py
3. signo_separado.py
4. control_previo.py
5. cantidades.py
6. informe_local.py

El paquete no incluye las fuentes originales de terceros. Los cálculos no requieren una clave de API.
