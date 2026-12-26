# X1c.1 | Evaluación de desarrollo 2024/25

Se partió de 3.249 partidos de liga en 2023/24. Se ajustó antes de cada fecha manteniendo fijas las escalas iniciales. No se usó carga europea. En las filas de X1a sin factores se recurre al núcleo de la misma configuración. Las versiones fijas provienen del archivo X1. No hay selección ni evaluación en la temporada reservada.

Los parámetros rodantes se eligieron en este mismo periodo. Las predicciones de cada configuración son anteriores al resultado, pero la elección retrospectiva de la mejor usa toda la muestra. Es una comparación exploratoria.

| Modelo | Modo | Vida | L2 | 1X2 | Principal | Top 3 | Log loss 1X2 | RPS | Log loss marcador |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| nucleo | fijo |  | 12 | 1611 | 369 | 1029 | 1.01067 | 0.20826 | 2.96815 |
| nucleo | rodante | 180 | 3 | 1674 | 380 | 1056 | 0.98694 | 0.19991 | 2.93832 |
| X1a | fijo |  | 48 | 1672 | 379 | 1039 | 0.98878 | 0.20056 | 2.93842 |
| X1a | rodante | 730 | 12 | 1697 | 380 | 1033 | 0.98516 | 0.19925 | 2.93389 |

MAE por equipo. La posesión se mide en puntos porcentuales.

| Variable | Partidos | Núcleo fijo | Núcleo rodante | X1a fijo | X1a rodante |
|---|---:|---:|---:|---:|---:|
| goles | 3208 | 0.9323 | 0.9190 | 0.9172 | 0.9155 |
| remates | 3015 | 3.8415 | 3.5747 | 3.7864 | 3.5804 |
| arco | 3015 | 1.8248 | 1.7512 | 1.7997 | 1.7538 |
| corners | 3015 | 2.1469 | 2.1023 | 2.1385 | 2.0964 |
| faltas | 3015 | 2.9774 | 2.8364 | 2.9900 | 2.8483 |
| amarillas | 3015 | 1.1243 | 1.1113 | 1.1264 | 1.1120 |
| expulsiones | 3015 | 0.1767 | 0.1748 | 0.1779 | 0.1728 |
| posesion | 2673 | 7.5726 | 6.6137 | 7.3102 | 6.6435 |

Los [intervalos descriptivos](intervalos.csv) usan 2.000 remuestreos pareados por fecha, condicionados a los parámetros elegidos, sin corregir el sesgo de selección. Cada resultado tiene el detalle en [selección](seleccion.csv) y [rejilla](rejilla.csv). Las [predicciones por partido](predicciones.csv) usan un ID derivado, con diccionario de clubes local. Los campos vacíos carecen de cobertura comparable. Football-Data por autorización declarada. Posesión derivada de [XG Mind de ddzyx](https://github.com/ddzyx/xgmind-football-xg-dataset), CC BY 4.0.

## Contraste adicional

[X1a rodante menos núcleo rodante](RODANTES.md) en todos los objetivos con 10.000 remuestreos por fecha.
