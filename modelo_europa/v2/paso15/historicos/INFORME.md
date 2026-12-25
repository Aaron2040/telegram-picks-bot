# LuckyGuy | Pruebas históricas H1 y H2

Evaluación cerrada en UTC el 2026-12-25 a las 03:21:09. El registro de experimentos conserva las reglas, los filtros y las huellas del código. La V2 activa, R1 y la Mini App se mantienen sin cambios.

## Decisión

**Mantener la V2 activa.** El mercado previo acertó 1.536 signos frente a 1.496 del núcleo reducido. La diferencia de log loss a favor del mercado fue de 0,01728, con intervalo del 95 % de 0,01157 a 0,02302. H1 y H2 eligieron el 100 % de mercado en desarrollo, así que reproducen ese referente. Ninguna mezcla aporta una ventaja sobre él. El cierre, evaluado aparte, consiguió ocho aciertos más que el consenso previo, pero la diferencia en pérdida no quedó confirmada.

Al añadir remates históricos al motor, el primer marcador pasó de 376 a 386 aciertos y el top 3 de 954 a 947. La pequeña reducción de log loss del motor incluye cero en su intervalo y el top 3 pierde siete aciertos. H2 no supera el filtro. El efecto del historial de remates en la mezcla es exactamente cero porque el peso del motor quedó en cero.

El experimento mide el núcleo nacional reducido. Faltan las previsiones históricas del Híbrido J2 y los ajustes UEFA de aquellas campañas. Las conclusiones no se trasladan directamente a la V2 combinada. El código del proyecto indica que algunos parámetros del núcleo se eligieron en 2025/26 y otros después. La evaluación es retrospectiva, aunque el peso de mercado se fijó con temporadas anteriores.

## Selección de pesos

Se usaron 2773 partidos de 2023/24 y 2931 de 2024/25. Se eligió el peso de mercado que minimizó la pérdida logarítmica media en esos partidos con una cuadrícula de 0 a 100 % en pasos de un punto. Ambos pesos se bloquearon antes de puntuar 2025/26.

| Rama | Motor | Mercado | Log loss motor | Log loss mercado | Log loss mezcla |
|---|---:|---:|---:|---:|---:|
| H1 | 0,00 % | 100,00 % | 0,98151 | 0,95260 | 0,95260 |
| H2 | 0,00 % | 100,00 % | 0,98062 | 0,95260 | 0,95260 |

## Prueba única de 2025/26

Comparación en 2895 partidos de nueve ligas y 196 fechas entre el 2025-08-01 y el 2026-05-24. Valores menores son mejores para las dos pérdidas. Entre corchetes figuran los intervalos del 95 % con 5.000 remuestreos por fechas completas. La columna de acierto cuenta el signo 1X2 con mayor probabilidad.

| Método | Aciertos 1X2 | Log loss e IC 95 % | RPS e IC 95 % |
|---|---:|---:|---:|
| V2 reducida | 1496 (51,68 %) | 0,99351 [0,97449 a 1,01290] | 0,19979 [0,19478 a 0,20487] |
| Mercado previo | 1536 (53,06 %) | 0,97623 [0,95917 a 0,99365] | 0,19561 [0,19098 a 0,20012] |
| Mezcla H1 | 1536 (53,06 %) | 0,97623 [0,95917 a 0,99365] | 0,19561 [0,19098 a 0,20012] |
| V2 reducida con remates históricos | 1494 (51,61 %) | 0,99294 [0,97467 a 1,01161] | 0,19945 [0,19473 a 0,20421] |
| Mezcla H2 | 1536 (53,06 %) | 0,97623 [0,95917 a 0,99365] | 0,19561 [0,19098 a 0,20012] |
| Referencia de cierre | 1544 (53,33 %) | 0,97461 [0,95769 a 0,99184] | 0,19521 [0,19056 a 0,19970] |

### Diferencias emparejadas

La resta es el primer método menos el segundo. Un intervalo que incluye cero no permite confirmar una ventaja al nivel fijado.

| Métodos | Δ log loss e IC 95 % | Δ RPS e IC 95 % |
|---|---:|---:|
| Mezcla H1 menos v2 reducida | -0,01728 [-0,02302 a -0,01157] | -0,00419 [-0,00593 a -0,00243] |
| Mezcla H1 menos mercado previo | 0,00000 [0,00000 a 0,00000] | 0,00000 [0,00000 a 0,00000] |
| V2 reducida con remates históricos menos v2 reducida | -0,00057 [-0,00287 a 0,00161] | -0,00034 [-0,00108 a 0,00035] |
| Mezcla H2 menos mezcla h1 | 0,00000 [0,00000 a 0,00000] | 0,00000 [0,00000 a 0,00000] |
| Mezcla H2 menos mercado previo | 0,00000 [0,00000 a 0,00000] | 0,00000 [0,00000 a 0,00000] |
| Mezcla H2 menos v2 reducida con remates históricos | -0,01671 [-0,02179 a -0,01191] | -0,00385 [-0,00531 a -0,00240] |
| Referencia de cierre menos mercado previo | -0,00162 [-0,00405 a 0,00082] | -0,00040 [-0,00115 a 0,00036] |

### Marcador exacto

La mezcla es solo para 1X2. Las cuotas de tres signos no identifican un marcador exacto. Se evalúan los motores Poisson sin asignar un top 3 artificial al mercado.

| Modelo | Top 1 | Top 3 |
|---|---:|---:|
| V2 reducida | 376 (12,99 %) | 954 (32,95 %) |
| V2 reducida con remates históricos | 386 (13,33 %) | 947 (32,71 %) |

El cambio del top 3 al añadir los remates históricos fue de -0,24 puntos porcentuales, con IC del 95 % de -0,95 a 0,47.

## Desglose del bloque de prueba

Cada celda muestra log loss y RPS, separados por una barra. [Las métricas completas por liga](evaluacion.json) incluyen intervalos y aciertos.

| Liga | Partidos | V2 reducida | Mercado previo | H1 | Motor con históricos | H2 | Cierre |
|---|---:|---:|---:|---:|---:|---:|---:|
| Bélgica | 303 | 1,0353 / 0,2188 | 1,0179 / 0,2125 | 1,0179 / 0,2125 | 1,0275 / 0,2160 | 1,0179 / 0,2125 | 1,0114 / 0,2106 |
| Bundesliga | 297 | 0,9643 / 0,1910 | 0,9475 / 0,1882 | 0,9475 / 0,1882 | 0,9669 / 0,1918 | 0,9475 / 0,1882 | 0,9468 / 0,1882 |
| Premier League | 370 | 1,0332 / 0,2098 | 1,0185 / 0,2066 | 1,0185 / 0,2066 | 1,0316 / 0,2089 | 1,0185 / 0,2066 | 1,0151 / 0,2057 |
| Ligue 1 | 297 | 1,0010 / 0,2059 | 0,9740 / 0,1988 | 0,9740 / 0,1988 | 0,9988 / 0,2053 | 0,9740 / 0,1988 | 0,9764 / 0,1996 |
| Serie A | 370 | 0,9954 / 0,2017 | 0,9784 / 0,1966 | 0,9784 / 0,1966 | 0,9939 / 0,2012 | 0,9784 / 0,1966 | 0,9761 / 0,1961 |
| Eredivisie | 297 | 0,9985 / 0,1984 | 0,9834 / 0,1964 | 0,9834 / 0,1964 | 0,9953 / 0,1974 | 0,9834 / 0,1964 | 0,9876 / 0,1981 |
| Primeira Liga | 296 | 0,9339 / 0,1776 | 0,9206 / 0,1756 | 0,9206 / 0,1756 | 0,9384 / 0,1786 | 0,9206 / 0,1756 | 0,9107 / 0,1726 |
| LaLiga | 370 | 0,9740 / 0,1983 | 0,9645 / 0,1957 | 0,9645 / 0,1957 | 0,9751 / 0,1985 | 0,9645 / 0,1957 | 0,9656 / 0,1956 |
| Süper Lig | 295 | 0,9995 / 0,1934 | 0,9721 / 0,1867 | 0,9721 / 0,1867 | 1,0027 / 0,1945 | 0,9721 / 0,1867 | 0,9728 / 0,1870 |

## Datos y equipos

Los remates requieren totales y tiros a puerta de ambos equipos. La columna previa exige las cuotas 1X2 completas de al menos dos casas. La columna cierre indica que hay una terna de cierre de una casa o del promedio publicado. Para comparar el mercado de cierre con la prueba se exigieron también dos casas.

| Liga | Partidos | Remates | Árbitro | Consenso previo | Cierre disponible | Bet365 previo | Bet365 cierre |
|---|---:|---:|---:|---:|---:|---:|---:|
| Premier League | 1140 | 1140 | 1140 | 1140 | 1140 | 1140 | 1140 |
| LaLiga | 1140 | 1140 | 0 | 1140 | 1140 | 1140 | 1140 |
| Serie A | 1140 | 1140 | 0 | 1140 | 1140 | 1140 | 1140 |
| Bundesliga | 918 | 917 | 0 | 918 | 918 | 918 | 918 |
| Ligue 1 | 918 | 918 | 0 | 918 | 918 | 918 | 918 |
| Eredivisie | 918 | 918 | 0 | 918 | 918 | 918 | 918 |
| Primeira Liga | 918 | 918 | 0 | 918 | 918 | 918 | 918 |
| Bélgica | 935 | 934 | 0 | 935 | 935 | 930 | 935 |
| Süper Lig | 1028 | 1026 | 0 | 1028 | 1028 | 1027 | 1028 |
| Superliga | 577 | 0 | 0 | 0 | 577 | 0 | 168 |
| **Total** | 9632 | 9051 | 1140 | 9055 | 9632 | 9049 | 9223 |

Las 224 combinaciones de liga y nombre de Football-Data tienen correspondencia en el proyecto, 105 directas y 119 mediante alias. Solo el historial local contiene a Lommel SK (Bélgica). Hay 46 filas sin cruce exacto de fecha y equipos y dos conflictos de marcador. Se conservaron las identidades del proveedor en el ensayo independiente. Las diferencias de cobertura no se usaron para rellenar valores.

Los cuatro partidos sin remates de las ligas evaluables se excluyeron antes de seleccionar los pesos. Entre ellos están Antwerp contra Beerschot y Union Berlin contra Bochum, los dos marcadores en conflicto. Dinamarca aporta 577 partidos con datos de cierre, sin una serie de cuotas previas comparable.

[Cobertura por temporada](cobertura.csv) | [Correspondencias](equipos.csv) | [Partidos a revisar](revision.csv)

## Cómo interpretar las fuentes

Los [archivos de Football-Data](https://www.football-data.co.uk/data.php) se descargaron para la investigación autorizada por el titular. El proveedor limita el uso gratuito a particulares y excluye productos de entrenamiento automatizado. Se deja constancia de la autorización adicional declarada por el usuario. No se incorporaron los CSV al bot ni se redistribuyeron.

Según el [diccionario del proveedor](https://www.football-data.co.uk/notes.txt), los precios sin C son anteriores al cierre. No se certifica el primer precio de apertura ni la hora efectiva por partido. Se usan como una referencia prepartido retrospectiva. El cierre solo sirve de contraste. Al quitar el margen se normalizan los inversos de las tres cuotas de cada casa. Después se obtiene la mediana por signo y se vuelve a normalizar. Se excluyen máximos, promedios, intercambios y Pinnacle.

H1 usa goles históricos y remates de la temporada en curso. H2 incorpora también los remates de las temporadas anteriores. Ambos ajustan el núcleo sobre fechas estrictamente anteriores, con semivida de 365 días, penalización 12, prior de 0,1, ventana de 1.100 días, peso de remates del 50 % y temperatura 0,8. La distribución de goles se calcula directamente. Los datos comienzan en 2023/24, sin precarga de 2022/23. Se exigen 30 partidos anteriores de la liga y una aparición previa de cada equipo esa temporada. Los CSV carecen del número de jornada. El corte cronológico puede por ello incluir partidos de días anteriores de la misma jornada.

## Reproducibilidad

La selección y la evaluación tienen cierres independientes. Los archivos del experimento se guardan fuera de los paneles activos. El programa rechaza un segundo uso del bloque reservado y valida las huellas del código y de las entradas antes de evaluar. El informe se genera desde los resultados sellados y no vuelve a puntuar partidos.

[Protocolo y resultados](../experimentos.md) | [Código de evaluación](estudio.py) | [Pruebas](comprobar.py)
