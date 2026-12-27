# X8. Protocolo previo, versión 1

Hipótesis. Las fuerzas relativas por sede y CatBoost reducen el RPS del 1X2 frente al núcleo Poisson rodante del proyecto. Ensayo retrospectivo sin cuotas, sin conexión a producción ni plazas. La campaña histórica ya fue utilizada en investigación, por lo que incluso un resultado favorable solo habilita observación prospectiva.

## Universo y tiempo

- Diez primeras divisiones ENG, ESP, ITA, GER, FRA, NED, POR, BEL, TUR y DEN. Solo Football-Data autorizado por el usuario mediante el lector histórico X1, sin proyectar columnas de mercado. Mantener sus dos exclusiones por conflicto y sus identidades. Jornadas iniciales según OpenFootball (CC0) y, para Bélgica, XG Mind de ddzyx (CC BY 4.0). Aplicar las fechas reales a los aplazados. No publicar registros fuente.
- Primeras seis jornadas de 2023/24 por liga, incluidos los partidos aplazados, exclusivamente para inicializar los pi-ratings a medida que se disputan. No son etiquetas de entrenamiento, filas de Poisson ni historial de variables adicionales. Los demás partidos de 2023/24 entrenan CatBoost. No hay resultados del mismo día en las entradas. Cada fecha completa se procesa antes de actualizar el estado para la siguiente. Se mantiene historia entre campañas dentro de cada liga.
- Ordenar las fechas únicas de 2024/25 de las diez ligas juntas. Las primeras floor(n/2) fechas eligen configuración y temperatura. El resto constituye una única prueba. CatBoost queda fijo desde el ajuste de 2023/24. En evaluación solo avanzan los estados históricos y el ajuste diario de la referencia. Los cortes no dependen de resultados. Identificar por las claves derivadas de X1c los partidos ya utilizados e informar el solapamiento sin publicar filas.
- Nunca usar 2025/26 en ajuste o selección. Únicamente si se supera el filtro se utilizará como puente de ratings hacia 2026/27. No usar los 1.320 para calificar, elegir ni entrenar en el ensayo. El entrenamiento final excepcional con 2026/27 solo procede tras superar el filtro. Antes de entonces las dos campañas quedan cerradas.

## Modelos y selección

- Constantinou y Fenton. Para cada equipo y liga, dos ratings, al debut o ascenso sin continuidad ambos cero como origen neutral, sin estadísticas inventadas. Función f(r) = signo(r) (10^(|r|/3) − 1). Diferencia esperada d = f(local en casa) − f(visitante fuera). Error e = diferencia observada − d. Actualización u = λ signo(e) 3 log10(1+|e|). El local suma u en casa y γu fuera, el visitante resta u fuera y γu en casa. λ=0,06 y γ=0,6 fijos.
- X8-A incluye las cuatro fuerzas por sede, d y liga codificada con indicadores binarios, sin codificar con etiquetas. X8-B añade por equipo días desde el último partido de liga, puntos medios (3/1/0) en los últimos cinco de liga y medias de remates al arco a favor y concedidos en esos cinco. Cada media exige cinco registros válidos del campo. Una ausencia queda como NaN nativo de CatBoost, sin sustitución por cero, media o dato de otra fuente. Informar cobertura completa y por campo. En Dinamarca B puede usar las otras variables, sin atribuir efecto a tiros ausentes. Los dos modelos y la referencia comparten el mismo universo de 10 ligas. Describir además la intersección completa de B sin usarla para elegir.
- Dos profundidades {3,5} por dos cantidades de árboles {100,250}. CatBoost 1.2.8 MultiClass en CPU, tasa 0,04, L2 5, sin bootstrap ni ruido de divisiones, un hilo, orden temporal y semilla 2627. Ajuste fijo, sin parada temprana. Temperaturas {0,85, 1, 1,15} sobre los logits. Orden de selección por menor RPS medio de desarrollo, luego menor log loss, profundidad, árboles, distancia de T a 1, T y orden A/B. Elegir una configuración por variante y un único candidato global antes de prueba. Sin segundas oportunidades.
- Núcleo X1c del proyecto, ataque, defensa, liga y localía, reajustado antes de cada fecha con vida media 180 días y L2 3. Excluir las seis jornadas de arranque también de su ajuste. Escala de localía fija de 2023/24. Distribución Poisson independiente de 0 a 49 por lado. No usar el CSV de predicciones como modelo.

## Medición y salida

- Orden 1/X/2. RPS = media de los dos errores cuadráticos acumulados. Log loss natural. Acierto por argmax, empate numérico a favor del primer índice. Calibración por confianza máxima en diez tramos de ancho 0,1, último cerrado, ECE ponderado y tabla de frecuencia observada. Informe general y por liga, sin excluir ligas según desempeño.
- Para cada diferencia X8 menos núcleo, intervalo percentil del 95 % con 10.000 remuestreos pareados de fechas completas con reemplazo, semilla 2627. Ponderar partidos por multiplicidad y recalcular ECE. Sin ajuste por multiplicidad, ligas y segunda variante descriptivas.
- Seguir solo si el candidato elegido de antemano tiene límite superior del IC de RPS estrictamente negativo y log loss medio no mayor al núcleo en la prueba global. Si falla, descartar X8 y detenerse. Si pasa, congelar receta, entrenar con los partidos permitidos incluyendo los ya jugados de 2026/27 y observar en papel junto a V2 sin intervención en el servicio. Sin decisiones antes de 300 partidos nuevos ni promoción automática.

Referencias metodológicas y datos

- [pi-ratings de Constantinou y Fenton, implementación de referencia](https://rdrr.io/cran/piratings/src/R/calculate_pi_ratings.R)
- [Football-Data](https://www.football-data.co.uk/) con autorización declarada para uso local.
- [OpenFootball](https://github.com/openfootball/football.json)
- [XG Mind, ddzyx](https://github.com/ddzyx/xgmind-football-xg-dataset) bajo [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Derivación de cortes de jornada sin redistribuir la base.
