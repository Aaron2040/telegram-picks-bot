# X1c | X1a rodante menos núcleo rodante

Contraste exploratorio sobre 2024/25. Se usó esa campaña para elegir configuraciones. Los intervalos son condicionales a esa selección, sin corrección por comparaciones múltiples. No validan una mejora futura.

Se cruzan las [previsiones existentes](predicciones.csv) con los resultados locales. 10.000 remuestreos pareados de fechas completas con reemplazo, semilla 2612. Se pondera por encuentros y se toman los percentiles 2,5 y 97,5. Se excluyen únicamente pares sin predicción para el objetivo.

N cuenta partidos. Los aciertos exactos por estadística se calculan sobre 2 × N equipos redondeando al entero más próximo. Las tasas están en % y sus diferencias en puntos porcentuales. Para errores y pérdidas, una diferencia negativa favorece a X1a.

| Métrica | N | Fechas | Núcleo | X1a | Diferencia | IC 95 % | Aciertos extra |
|---|---:|---:|---:|---:|---:|---:|---:|
| MAE_goles | 3208 | 208 | 0.91900 | 0.91549 | -0.00351 | [-0.00838, +0.00124] |  |
| exactos_goles | 3208 | 208 | 32.79302 | 32.80860 | +0.01559 | [-0.62918, +0.66570] | 1 |
| signo | 3208 | 208 | 52.18204 | 52.89900 | +0.71696 | [-0.09488, +1.53895] | 23 |
| principal | 3208 | 208 | 11.84539 | 11.84539 | +0.00000 | [-0.80028, +0.78716] | 0 |
| top3 | 3208 | 208 | 32.91771 | 32.20075 | -0.71696 | [-1.78973, +0.33061] | -23 |
| logloss | 3208 | 208 | 0.98694 | 0.98516 | -0.00178 | [-0.00702, +0.00344] |  |
| RPS | 3208 | 208 | 0.19991 | 0.19925 | -0.00066 | [-0.00236, +0.00107] |  |
| loss_marcador | 3208 | 208 | 2.93832 | 2.93389 | -0.00443 | [-0.01160, +0.00259] |  |
| MAE_remates | 3015 | 202 | 3.57467 | 3.58036 | +0.00569 | [-0.01583, +0.02705] |  |
| exactos_remates | 3015 | 202 | 8.62355 | 8.92206 | +0.29851 | [-0.43760, +1.05333] | 18 |
| MAE_arco | 3015 | 202 | 1.75122 | 1.75376 | +0.00253 | [-0.00716, +0.01241] |  |
| exactos_arco | 3015 | 202 | 17.62852 | 18.22554 | +0.59701 | [-0.25337, +1.46411] | 36 |
| MAE_corners | 3015 | 202 | 2.10228 | 2.09645 | -0.00584 | [-0.01825, +0.00679] |  |
| exactos_corners | 3015 | 202 | 14.82587 | 14.84245 | +0.01658 | [-0.69382, +0.71999] | 1 |
| MAE_faltas | 3015 | 202 | 2.83636 | 2.84831 | +0.01195 | [+0.00003, +0.02364] |  |
| exactos_faltas | 3015 | 202 | 11.37645 | 10.82919 | -0.54726 | [-1.28884, +0.17883] | -33 |
| MAE_amarillas | 3015 | 202 | 1.11132 | 1.11204 | +0.00072 | [-0.00301, +0.00446] |  |
| exactos_amarillas | 3015 | 202 | 26.88226 | 27.14760 | +0.26534 | [-0.24753, +0.79366] | 16 |
| MAE_expulsiones | 3015 | 202 | 0.17483 | 0.17277 | -0.00206 | [-0.00313, -0.00100] |  |
| exactos_expulsiones | 3015 | 202 | 90.71310 | 90.71310 | +0.00000 | [-0.04826, +0.05010] | 0 |
| MAE_posesion | 2673 | 197 | 6.61374 | 6.64354 | +0.02980 | [-0.03985, +0.10211] |  |
| exactos_posesion | 2673 | 197 | 5.16274 | 4.48934 | -0.67340 | [-1.79970, +0.44693] | -36 |

[CSV con tasas en escala 0 a 1](rodantes.csv). Reproducir con `python -m modelo_europa.v2.paso15.x1c.contraste`.
