# X6.2 | Historial añadido en 2026/27

Prueba descriptiva sobre 1.320 encuentros de 10 ligas, desde J2 al 22 de diciembre de 2026. Ningún partido de 2025/26 es objetivo. No se eligieron pesos ni se reabrieron decisiones con esa campaña. [Protocolo](experimentos.md) y [cobertura por club](cobertura_club.csv).

La evidencia no justifica cambiar la producción. Los intervalos para 1X2, marcadores, log loss y RPS incluyen cero. El cambio de H incluye la evaluación analítica de la distribución. No debe atribuirse todo cambio de ranking al historial.

No hay reentrenamiento de los componentes de contexto de 2025/26. Se conservan indirectamente los de la temporada actual. El núcleo de V2 ya tenía goles de la anterior. Las historias de primera división de 27 de los 180 clubes actuales no se pudieron enlazar. De los 153 con antecedentes, 143 tienen conteos básicos y 138 posesión.

## Comparación frente a cada referencia completa

Los aciertos se cuentan por partido y sus diferencias se expresan en puntos porcentuales. El resto muestra las unidades de la métrica. Un MAE menor significa menos error medio por equipo.

| Familia | Objetivo | n | Referencia | X6.2 | Diferencia | IC 95 % |
|---|---|---:|---:|---:|---:|---:|
| V2 | 1X2 | 1320 | 727 | 723 | -0.30303 | [-1.15558, +0.48466] |
| V2 | principal | 1320 | 125 | 129 | +0.30303 | [-0.17592, +0.81175] |
| V2 | top3 | 1320 | 370 | 371 | +0.07576 | [-0.73481, +0.88102] |
| V2 | logloss | 1320 | 0.96836 | 0.96806 | -0.00030 | [-0.00227, +0.00181] |
| V2 | RPS | 1320 | 0.19838 | 0.19825 | -0.00013 | [-0.00076, +0.00056] |
| V2 | MAE_goles | 1320 | 0.99442 | 0.99327 | -0.00115 | [-0.00273, +0.00042] |
| V2 | MAE_remates | 1320 | 3.97080 | 3.96815 | -0.00265 | [-0.02044, +0.01350] |
| V2 | MAE_arco | 1320 | 1.86689 | 1.86571 | -0.00117 | [-0.01049, +0.00725] |
| V2 | MAE_corners | 1320 | 2.16189 | 2.16234 | +0.00045 | [-0.00817, +0.00837] |
| V2 | MAE_faltas | 1320 | 2.98010 | 2.96032 | -0.01978 | [-0.03668, -0.00353] |
| V2 | MAE_amarillas | 1310 | 1.03575 | 1.03823 | +0.00248 | [-0.00132, +0.00683] |
| V2 | MAE_expulsiones | 1320 | 0.16066 | 0.16304 | +0.00239 | [+0.00151, +0.00321] |
| V2 | MAE_fueras | 1320 | 1.15877 | 1.15877 | +0.00000 | [+0.00000, +0.00000] |
| V2 | MAE_bloqueados | 1320 | 1.86995 | 1.86995 | +0.00000 | [+0.00000, +0.00000] |
| V2 | MAE_paradas | 1320 | 1.58173 | 1.58173 | +0.00000 | [+0.00000, +0.00000] |
| V2 | MAE_posesion | 1320 | 7.12076 | 6.91521 | -0.20555 | [-0.25826, -0.15159] |
| V2 | MAE_bandas | 119 | 3.99139 | 3.99139 | +0.00000 | [+0.00000, +0.00000] |
| H | 1X2 | 1320 | 697 | 702 | +0.37879 | [-0.66341, +1.45992] |
| H | principal | 1320 | 130 | 132 | +0.15152 | [-0.74126, +1.05054] |
| H | top3 | 1320 | 353 | 366 | +0.98485 | [-0.08520, +2.06262] |
| H | logloss | 1320 | 0.98803 | 0.98650 | -0.00153 | [-0.00536, +0.00232] |
| H | RPS | 1320 | 0.20513 | 0.20443 | -0.00070 | [-0.00207, +0.00055] |
| H | MAE_goles | 1320 | 1.01203 | 1.00920 | -0.00283 | [-0.00675, +0.00131] |
| H | MAE_remates | 1320 | 3.96854 | 3.95809 | -0.01045 | [-0.02854, +0.00709] |
| H | MAE_arco | 1320 | 1.88846 | 1.88044 | -0.00802 | [-0.01489, -0.00124] |
| H | MAE_corners | 1320 | 2.17360 | 2.17253 | -0.00107 | [-0.01041, +0.00820] |
| H | MAE_faltas | 1320 | 2.92711 | 2.91683 | -0.01028 | [-0.02528, +0.00481] |
| H | MAE_amarillas | 1310 | 1.02837 | 1.02640 | -0.00197 | [-0.00565, +0.00228] |
| H | MAE_expulsiones | 1320 | 0.15285 | 0.15521 | +0.00236 | [+0.00146, +0.00321] |
| H | MAE_fueras | 1320 | 1.14294 | 1.14294 | +0.00000 | [+0.00000, +0.00000] |
| H | MAE_bloqueados | 1320 | 1.85782 | 1.85782 | +0.00000 | [+0.00000, +0.00000] |
| H | MAE_paradas | 1320 | 1.56506 | 1.56506 | +0.00000 | [+0.00000, +0.00000] |

[Tabla completa por liga](comparacion.csv). H carece de posesión y bandas emparejadas. Para V2 son 119 encuentros emparejados de bandas. Las estadísticas sin historial nuevo se mantienen, salvo restricciones de coherencia. No se consideran un avance por el mero hecho de conservarse.

En la misma muestra, las [réplicas reducidas X6.1](../x6/INFORME.md) tuvieron 358 aciertos de top 3 cada una. La diferencia respecto de esas réplicas combina cambios en el historial y en las variables actuales recuperadas. Sin promoción ni nuevos sellos.
