# X6.1 | Evaluación descriptiva

No se recomienda sustituir el activo. La pérdida logarítmica y el RPS aumentan en ambas réplicas. Los intervalos de los cambios en aciertos contienen cero. La muestra ya se usó en otros ensayos y hay múltiples comparaciones.

Se contrastaron 18 configuraciones por familia con 3.208 partidos de 2024/25. Las dos ventanas largas empataron por historial truncado. Ganaron dos años, sin copas, con semivida 365 para V2 y 730 para H. No hay partidos de 2025/26. De los 180 clubes actuales, 32 no tienen liga en las dos campañas anteriores disponibles. El [inventario](cobertura_equipos.csv) indica por club y año qué evidencia se encontró.

Estas versiones son réplicas reducidas. Los originales de referencia provienen del archivo del proyecto. Las diferencias incluyen la reducción de variables y no pueden atribuirse exclusivamente al historial. Véase [protocolo](experimentos.md).

## Desde la segunda jornada hasta el 22 de diciembre de 2026

Para aciertos se muestran cantidades y diferencias en puntos porcentuales. Las demás métricas usan sus unidades originales. En pérdida, RPS y MAE es mejor un valor menor.

| Familia | Indicador | n | Referencia | X6 | Diferencia | IC 95 % por fecha |
|---|---|---:|---:|---:|---:|---:|
| V2 | 1X2 | 1320 | 727 | 718 | -0.6818 | [-2.2291, +0.9339] |
| V2 | principal | 1320 | 125 | 129 | +0.3030 | [-0.5814, +1.0968] |
| V2 | top3 | 1320 | 370 | 358 | -0.9091 | [-2.5917, +0.8081] |
| V2 | logloss | 1320 | 0.9684 | 0.9845 | +0.0161 | [+0.0066, +0.0263] |
| V2 | RPS | 1320 | 0.1984 | 0.2038 | +0.0054 | [+0.0022, +0.0087] |
| V2 | MAE_goles | 1320 | 0.9944 | 1.0107 | +0.0163 | [+0.0102, +0.0229] |
| V2 | MAE_remates | 1320 | 3.9708 | 4.1486 | +0.1778 | [+0.0886, +0.2661] |
| V2 | MAE_arco | 1320 | 1.8669 | 1.9276 | +0.0608 | [+0.0253, +0.0986] |
| V2 | MAE_corners | 1320 | 2.1619 | 2.2112 | +0.0493 | [+0.0187, +0.0801] |
| V2 | MAE_faltas | 1320 | 2.9801 | 2.9942 | +0.0141 | [-0.0203, +0.0514] |
| V2 | MAE_amarillas | 1310 | 1.0358 | 1.0312 | -0.0046 | [-0.0155, +0.0064] |
| V2 | MAE_expulsiones | 1320 | 0.1607 | 0.1623 | +0.0017 | [-0.0026, +0.0058] |
| V2 | MAE_fueras | 1320 | 1.1588 | 1.1502 | -0.0086 | [-0.0188, +0.0015] |
| V2 | MAE_bloqueados | 1320 | 1.8700 | 1.9116 | +0.0416 | [+0.0156, +0.0693] |
| V2 | MAE_paradas | 1320 | 1.5817 | 1.5762 | -0.0056 | [-0.0323, +0.0220] |
| V2 | MAE_posesion | 1320 | 7.1208 | 8.1391 | +1.0183 | [+0.7570, +1.2801] |
| V2 | MAE_bandas | 82 | 4.0298 | 4.2285 | +0.1987 | [-0.0604, +0.4917] |
| H | 1X2 | 1320 | 697 | 709 | +0.9091 | [-0.7584, +2.8500] |
| H | principal | 1320 | 130 | 124 | -0.4545 | [-1.7455, +0.8469] |
| H | top3 | 1320 | 353 | 358 | +0.3788 | [-1.7897, +2.5791] |
| H | logloss | 1320 | 0.9880 | 1.0112 | +0.0232 | [+0.0065, +0.0381] |
| H | RPS | 1320 | 0.2051 | 0.2132 | +0.0081 | [+0.0027, +0.0131] |
| H | MAE_goles | 1320 | 1.0120 | 1.0296 | +0.0176 | [+0.0062, +0.0291] |
| H | MAE_remates | 1320 | 3.9685 | 4.1226 | +0.1541 | [+0.0976, +0.2086] |
| H | MAE_arco | 1320 | 1.8885 | 1.9134 | +0.0249 | [+0.0039, +0.0454] |
| H | MAE_corners | 1320 | 2.1736 | 2.1981 | +0.0245 | [+0.0062, +0.0443] |
| H | MAE_faltas | 1320 | 2.9271 | 2.9809 | +0.0538 | [+0.0194, +0.0889] |
| H | MAE_amarillas | 1310 | 1.0284 | 1.0339 | +0.0056 | [-0.0040, +0.0152] |
| H | MAE_expulsiones | 1320 | 0.1528 | 0.1626 | +0.0097 | [+0.0058, +0.0136] |
| H | MAE_fueras | 1320 | 1.1429 | 1.1421 | -0.0008 | [-0.0058, +0.0044] |
| H | MAE_bloqueados | 1320 | 1.8578 | 1.9026 | +0.0448 | [+0.0279, +0.0642] |
| H | MAE_paradas | 1320 | 1.5651 | 1.5743 | +0.0092 | [-0.0031, +0.0216] |

[Desglose por liga](comparacion.csv) y [selección](seleccion.csv). No hay predicciones adicionales de posesión ni de banda comparables para H. Las amarillas con actas dudosas se excluyeron. XG Mind de ddzyx, CC BY 4.0, se utiliza para posesión histórica.

## Lotes de observación

- 2026-12-26T19:29:13.563272Z, 111 partidos, ambas versiones, muestra insuficiente. Huella SHA-256 `6646f6c7f0e63585b9e4bc1d7803cb82b157d222af2a5189adedaefc82fb237d`.

**Estado desde 2026-12-26T19:49:34.290833Z – sin historial 2025/26.** Registro de X6.1 cerrado. Se conservan las 111 fichas ya emitidas. El comando de sellado queda inactivo.
