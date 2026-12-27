# X7 | Protocolo previo de dos ensayos independientes

Registro UTC 2026-12-27T01:59:00Z. Rama x7-retadores. Referencia de código 7463bb6. Sin despliegue. Antes de puntuar se congela el código y el ajuste por huella. No se reentrena la V2 activa, no se modifica la aplicación, no se emiten pronósticos ni se combina X7.1 con X7.2.

## Fuentes y cortes

* Entrenamiento exclusivamente histórico en la base local de X6. Solo ligas, sin cuotas, con 2023/24 como memoria y las 3.208 observaciones de 2024/25 como objetivos. Fuentes y permisos según el inventario de X6. El motor de X6 reconstruye un sustituto nacional con ventana de tres años limitada a los datos disponibles, semivida 365 días, remates 50 %, L2 de 12 y mezcla de goles 75/25. Esta aproximación no es la V2 completa de 2026/27. Sin jornadas numeradas fiables en esos CSV se usa fecha estrictamente anterior.
* No se abre 2025/26 para estimar, seleccionar ni evaluar. Se conserva la historia ya incorporada en las salidas originales de V2. En la prueba se usa el mismo archivo congelado y validado que en R3, 1.320 partidos de diez ligas con J2 o superior hasta el 22 de diciembre de 2026. La fecha y la jornada previa de la misma liga deben ser estrictamente inferiores al objetivo. Sin pronóstico de J1 comparable, X7.2 inicia en J2 sin residuo propio. El historial previo del activo se conserva en ambos brazos.
* Ambos parten de dos ramas separadas, medias del panel para las probabilidades de marcador y medias UEFA para 1X2, con la misma calibración T=0,8 después de agregar signos. Sin cambios en otras estadísticas.

## X7.1 | Dependencia

Hipótesis: una dependencia aprendida entre los dos conteos mejora el orden del top 3 manteniendo las marginales Poisson. Cópula de Frank con un solo parámetro global theta en [−5,5]. Maximizar verosimilitud de los marcadores de entrenamiento mediante búsqueda de sección áurea, incluyendo la independencia entre los candidatos. Estimar las probabilidades por diferencias de la función conjunta. Aplicar el mismo theta a cada rama por separado. Sin Weibull ni corrección manual de empates. Inspiración en [penaltyblog](https://github.com/martineastwood/penaltyblog/blob/master/penaltyblog/models/probabilities.pyx).

## X7.2 | Fuerzas dinámicas

Hipótesis: la evolución de la fuerza residual de ataque y de la fragilidad defensiva aporta información respecto de la memoria fija. Filtro bayesiano aproximado sobre los logaritmos de las tasas del panel. Para cada equipo, dos estados normales independientes con media inicial 0 y varianza 0,01. Cada estado tiene dos regímenes de innovación semanal, habitual y rápido, con masas previas 90/10 y varianzas relativas 1 y 9. Calcular la dispersión acumulada por tiempo desde la última observación (máximo 6 semanas). Actualizar cada pareja atacante/defensor por aproximación de Laplace de la observación Poisson, ponderar los cuatro regímenes según su evidencia y conservar los dos primeros momentos marginales. La predicción puntual multiplica ambas ramas por exp(media de ataque + media de fragilidad rival). Sin dependencia de X7.1.

Ajustar solo dos desviaciones de innovación, una por línea, minimizando la pérdida Poisson secuencial de 2024/25, sin término constante, más penalización gaussiana de escala 1 para log(sigma/0,04). Búsqueda determinista por coordenadas en [0,002,0,25], tres barridos de 14 iteraciones por coordenada. Congelar escalas antes de evaluar. Durante la prueba se actualiza exclusivamente el estado con partidos anteriores. Adaptación ligera, no reproducción de [footBayes](https://github.com/LeoEgidi/footBayes/blob/master/R/stan_foot.R).

## Métricas y decisión

- Comparación pareada por partido. Top 3, 1X2, principal, pérdidas logarítmicas de resultado y marcador, RPS. Para la X informar también probabilidad media, Brier, AUC, favorita, sensibilidad, precisión si hay selecciones y marcadores acertados dentro de los empates reales. Desglosar por liga y por tipo de empate. Intervalos al 95 % por 10.000 remuestreos de fechas completas, semilla 2627. Las métricas condicionales sin denominador se omiten. Desempates por el orden estable de la referencia.
- Filtro de descarte si baja el top 3 o aumenta cualquiera de las dos pérdidas. Ninguna variante se vuelve a ajustar mirando los 1.320. Es una muestra reutilizada. La aprobación requiere 300 pares futuros como mínimo, un IC 95 % totalmente negativo en al menos una pérdida, sin empeorar la otra ni el top 3, y revisión del administrador. Respetar el máximo de tres retadores. Solo se autoriza comparación histórica en este bloque.
