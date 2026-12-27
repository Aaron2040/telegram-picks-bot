# LuckyGuy | V2 frente a X7.1 y X7.2

**Se conserva V2.** Ninguno de los dos retadores aumentó los aciertos del top 3 en ninguna de las diez ligas. Las dos variantes quedan descartadas en el primer filtro. Sin cambios en producción, sin pronósticos futuros ni ajuste posterior a los resultados.

[Protocolo previo](experimentos.md) · [Parámetros congelados](ajuste.json) · [Comparación por liga e intervalos](comparacion.csv) · [Empates](empates.csv) · [Huellas](huellas.json)

## Comparación histórica

1.320 partidos desde J2 al 22 de diciembre de 2026, emparejados en 87 fechas. La muestra ya se usó para otros estudios. Las diferencias sirven para descartar y no demuestran una mejora futura.

| Métrica | V2 | X7.1 | X7.2 |
|---|---:|---:|---:|
| Top 3 | 370 (28,03 %) | 366 (27,73 %) | 357 (27,05 %) |
| Principal | 125 (9,47 %) | 126 (9,55 %) | 118 (8,94 %) |
| 1X2 | 727 (55,08 %) | 727 (55,08 %) | 719 (54,47 %) |
| Log loss 1X2 | 0,968361 | 0,967464 | 0,970298 |
| Log loss de marcador | 3,086100 | 3,085999 | 3,081659 |
| RPS | 0,198377 | 0,198281 | 0,199057 |
| Empates esperados por 1X2 | 273,8 | 279,3 | 267,8 |
| X como favorita | 0 | 0 | 0 |
| Brier de empate | 0,177078 | 0,176850 | 0,177252 |
| AUC de empate | 0,573406 | 0,573448 | 0,573968 |
| Top 3 con empate real | 115/307 | 115/307 | 115/307 |
| Top 3 sin empate real | 255/1.013 | 251/1.013 | 242/1.013 |
| 1-1 como principal | 913 | 886 | 817 |

Para pérdidas, Brier y RPS, menos es mejor. AUC mide la capacidad de asignar a un empate real mayor probabilidad de X que a un encuentro con ganador. Ninguno eligió empate como favorito. La sensibilidad fue cero y la precisión entre selecciones X queda sin denominador. El 1-1 puede ser el marcador individual más probable aunque la suma de las victorias de un lado sea mayor que la suma de todos los empates.

### Diferencias respecto a V2

IC 95 % por percentiles con 10.000 remuestreos pareados de 87 fechas, con reemplazo. La unidad de los dos primeros indicadores es puntos porcentuales. Las demás filas usan la escala propia de la métrica. Sin corrección por multiplicidad.

| Métrica | X7.1 menos V2 [IC 95 %] | X7.2 menos V2 [IC 95 %] |
|---|---:|---:|
| Top 3 | −0,303 [−0,869 a +0,250] | −0,985 [−2,059 a +0,074] |
| 1X2 | 0 [0 a 0] | −0,606 [−1,483 a +0,236] |
| Log loss 1X2 | −0,000898 [−0,001488 a −0,000292] | +0,001937 [−0,001905 a +0,006024] |
| Log loss marcador | −0,000101 [−0,001465 a +0,001137] | −0,004441 [−0,009597 a +0,000601] |
| Brier de empate | −0,000228 [−0,000459 a +0,000002] | +0,000174 [−0,000269 a +0,000647] |

El umbral de descarte exige conservar el top 3 incluso si el intervalo incluye cero. El log loss 1X2 de X7.1 bajó en esta muestra sin que cambiara ningún favorito. X7.2 cambió el signo favorito en 39 partidos. Las diferencias netas del top 3 provienen de partidos con ganador. El seguimiento prospectivo exigiría 300 pares nuevos y revisión por separado. Ninguno pasa a esa fase.

## Qué cambió en los empates

Apariciones entre los tres primeros y, entre paréntesis, aciertos de ese marcador.

| Empate | Real | V2 | X7.1 | X7.2 |
|---|---:|---:|---:|---:|
| 0-0 | 70 | 14 (1) | 31 (1) | 20 (1) |
| 1-1 | 121 | 1.180 (113) | 1.165 (113) | 1.139 (112) |
| 2-2 | 92 | 15 (1) | 16 (1) | 30 (2) |
| 3-3 o superior | 24 | 0 (0) | 0 (0) | 0 (0) |

X7.2 duplicó las apariciones del 2-2. Acertó un 2-2 más y perdió un 1-1. X7.1 cambió la composición del top 3 en 129 partidos y X7.2 en 315.

## Por liga

Los aciertos se muestran en orden V2 / X7.1 / X7.2.

| Liga | N | Top 3 | 1X2 | Empates reales |
|---|---:|---:|---:|---:|
| Bundesliga | 117 | 30 / 30 / 29 | 66 / 66 / 65 | 25 |
| Bélgica | 126 | 25 / 25 / 25 | 73 / 73 / 70 | 28 |
| Eredivisie | 142 | 27 / 27 / 24 | 76 / 76 / 76 | 38 |
| LaLiga | 162 | 55 / 55 / 55 | 89 / 89 / 87 | 41 |
| Ligue 1 | 117 | 40 / 38 / 36 | 62 / 62 / 59 | 22 |
| Premier League | 150 | 45 / 44 / 44 | 71 / 71 / 72 | 46 |
| Primeira Liga | 125 | 44 / 43 / 43 | 72 / 72 / 72 | 27 |
| Serie A | 150 | 43 / 43 / 42 | 85 / 85 / 88 | 30 |
| Superliga | 96 | 28 / 28 / 27 | 53 / 53 / 52 | 27 |
| Süper Lig | 135 | 33 / 33 / 32 | 80 / 80 / 78 | 23 |

## Entrenamiento y límites

- Se emplearon 2023/24 como antecedente y 3.208 partidos de 2024/25 en 208 fechas para estimar los parámetros. En desarrollo se reconstruyeron medias de liga con el motor nacional de X6. No disponíamos de la V2 completa de UEFA para ese entrenamiento. La comparación sí utiliza ambas ramas originales de V2. No se abrió 2025/26 como conjunto de entrenamiento ni de evaluación.
- X7.1 estimó θ = 0,159735 en una cópula de Frank. Los goles marginales de cada equipo conservan su distribución de Poisson. La dependencia ajustada resultó débil.
- X7.2 estimó escalas semanales de 0,008230 en ataque y 0,008510 en defensa sobre los logaritmos de las tasas. Las escalas se mantienen fijas. Los estados por club sí evolucionan con errores de fechas y jornadas anteriores. En J2 se parte de V2, sin una corrección de J1. Es una aproximación por momentos, no un ajuste completo con Stan.
- Código y parámetros registrados en el commit 3d63acc antes de puntuar. Las huellas del detalle privado permiten auditarlo sin redistribuir observaciones originales. Las pruebas se ejecutan con `python -m unittest modelo_europa.v2.paso15.x7.test_x7 modelo_europa.v2.paso15.x7.test_resultados`. Los comandos de entrenamiento y evaluación rechazan la sobrescritura de archivos congelados.
