# X15 | Inventario de cuotas de Football-Data

**Fase 0 cerrada el 28/12/2026.** Solo disponibilidad. Se han excluido del cálculo los resultados y los goles. Las tres temporadas contienen 7.793 partidos en total, con 7.307 pares completos de 1X2 y de más/menos 2,5 en alguna serie. Hay 4.343 pares de hándicap en la misma línea. Las columnas de promedio y máxima se toman de Football-Data. No se reconstruyen a partir de las casas individuales.

**R2 queda asignada a bet365 por cobertura.** Se sumaron los mercados-partido de 2024/25 con precio previo completo de cada operador, promedio previo y de cierre completos y línea comparable. Bet365 alcanzó 7.784 de 7.794 posibilidades, Pinnacle 7.766. Betfair Exchange es un intercambio. La elección no utilizó retornos ni resultados. Estos números cuentan mercados disponibles, no apuestas.

## Disponibilidad por temporada y liga

Cada celda ofrece previa / cierre / ambas del mismo proveedor o serie. AH también exige una línea válida en cada momento. La columna final exige la misma línea, indispensable para comparar el precio con el cierre. En el resto de mercados la línea es fija. Para una regla que use consenso deben existir además las columnas Avg completas en ambas capturas. No se sustituye una fuente ausente por otra.

|Temporada|Liga|Partidos|1X2 P/C/A|2,5 P/C/A|AH P/C/A|AH misma línea|
|---|---|---:|---:|---:|---:|---:|
|2024/25|Inglaterra|380|380/380/380|380/380/380|380/380/380|219|
|2024/25|España|380|380/380/380|380/380/380|380/380/380|237|
|2024/25|Italia|380|380/380/380|380/380/380|380/380/380|255|
|2024/25|Alemania|306|306/306/306|306/306/306|306/306/306|192|
|2024/25|Francia|306|306/306/306|306/306/306|306/306/306|178|
|2024/25|Países Bajos|306|306/306/306|306/306/306|306/306/306|146|
|2024/25|Portugal|306|306/306/306|306/306/306|306/306/306|187|
|2024/25|Bélgica|312|312/312/312|312/312/312|312/312/312|173|
|2024/25|Turquía|342|342/342/342|342/342/342|342/342/342|171|
|2024/25|Dinamarca|192|0/192/0|0/0/0|0/0/0|0|
|2025/26|Inglaterra|380|380/380/380|380/380/380|379/380/379|231|
|2025/26|España|380|380/380/380|380/380/380|376/380/376|252|
|2025/26|Italia|380|380/380/380|380/380/380|380/380/380|260|
|2025/26|Alemania|306|306/306/306|306/306/306|306/306/306|184|
|2025/26|Francia|306|306/306/306|306/306/306|306/306/306|175|
|2025/26|Países Bajos|306|306/306/306|306/306/306|305/306/305|164|
|2025/26|Portugal|306|306/306/306|306/306/306|306/306/306|173|
|2025/26|Bélgica|311|311/311/311|311/311/311|310/311/310|184|
|2025/26|Turquía|306|306/306/306|306/306/306|306/305/305|174|
|2025/26|Dinamarca|192|0/192/0|0/0/0|0/0/0|0|
|2026/27|Inglaterra|160|160/160/160|160/160/160|160/160/160|108|
|2026/27|España|172|172/172/172|172/172/172|172/172/172|107|
|2026/27|Italia|160|160/160/160|160/160/160|160/160/160|101|
|2026/27|Alemania|126|126/126/126|126/126/126|126/126/126|77|
|2026/27|Francia|126|126/126/126|126/126/126|126/126/126|80|
|2026/27|Países Bajos|151|151/151/151|151/151/151|150/151/150|87|
|2026/27|Portugal|134|134/134/134|134/134/134|134/134/134|67|
|2026/27|Bélgica|135|135/135/135|135/135/135|135/135/135|73|
|2026/27|Turquía|144|144/144/144|144/144/144|144/144/144|88|
|2026/27|Dinamarca|102|0/102/0|0/0/0|0/0/0|0|

## Casas y series disponibles

- En las nueve ligas con previas los CSV incluyen promedio y máxima en los tres mercados y momentos. Las casas que siguen tienen al menos una serie completa por liga. El detalle de huecos consta en [casas.csv](casas.csv).
- 1X2 en 2024/25 incluye bet365, Betfair Exchange, Betfair, Bwin, Pinnacle, William Hill y 1xBet. En 2025/26 incluye bet365, Betfair Exchange, Bwin, Pinnacle, BetVictor, Betfred, BetMGM, Coral y Ladbrokes. En 2026/27 incluye bet365, Betfair Exchange, Bwin, BetVictor, Betfred, Paddy Power y SKB. Se conserva el código SKB porque las notas identifican Sky Bet como SK y no confirman expresamente SKB.
- En más/menos 2,5 y hándicap asiático hay bet365 y Betfair Exchange en las tres temporadas y Pinnacle en las dos anteriores.
- Dinamarca solo tiene precios de cierre 1X2. Hay promedio, máxima y Betfair Exchange en los tres cursos, Pinnacle en los dos primeros y bet365 en los dos últimos. Los 486 encuentros daneses quedan fuera de las reglas. No se asigna una apertura a las columnas de cierre.
- En Países Bajos falta un promedio previo completo del mercado 2,5 en 2026/27. Quedan 150 de 151 con consenso. En AH hay 7.298 pares y 2.955 cambios de línea. Faltan ocho pares en 2025/26 y uno en 2026/27 entre las nueve ligas con previas. Los cambios de línea se separan para no equiparar contratos distintos. Esa condición solo se conoce al cierre y podría sesgar una muestra retrospectiva.
- Para elegibilidad por mercado se exigen los tres signos 1X2 o ambos lados de la línea, cuotas decimales finitas mayores que 1 y hándicaps múltiplos de 0,25. La disponibilidad de R1 y R2 comprueba precio previo completo de Max o bet365 y consenso Avg previo y final en la misma línea. La columna bet365_par verifica además la serie individual de la casa en ambos momentos, con independencia del promedio.

## Cuándo se capturaron

Según las [notas](https://www.football-data.co.uk/notes.txt) y el [calendario de publicación](https://www.football-data.co.uk/matches.php), las previas se recopilan tras abrir el mercado, los viernes por la tarde para el fin de semana, generalmente hasta las 17:00, y los martes para los partidos entre semana, hasta las 13:00, en hora británica según la fuente. Las columnas de cierre llevan una C después de la abreviatura de la casa, Avg o Max. AHh y AHCh identifican la línea local. Las horas del CSV son del partido. La descarga UTC registrada en [fuentes.csv](fuentes.csv) identifica la copia, no la captura del precio.

[Football-Data](https://www.football-data.co.uk/data.php) advierte de cuotas de Pinnacle desactualizadas desde el 23/07/2025 e indica que dejó de incluirlas en sus promedios y máximas. El máximo es optimista y no acredita que el precio fuera accesible simultáneamente. No hay hora individual de captura para verificar este extremo.

El corte actual de [Dinamarca](https://www.football-data.co.uk/denmark.php) llega al 07/12/2026. Francia llega al 13/12, las demás ligas al 20–22/12, según el archivo. No hay encuentros posteriores al 22/12 en esta entrega. Los sellos V2 disponibles empiezan el 26/12 y, por tanto, no hay intersección en esta instantánea para R3. No se reconstruyó ningún pronóstico.

## Archivos y verificación

[Informe navegable](inventario.html) · [Cobertura de los 90 mercados por liga y temporada](inventario.csv) · [Detalle por casa](casas.csv) · [Fuentes y huellas](fuentes.csv).

Las ediciones de 2024/25 y 2025/26 se verificaron por SHA-256 contra el archivo autorizado del proyecto. La instantánea de 2026/27 se guarda localmente en privado. Para reproducir la fase se define FD_ROOT con la raíz del proyecto original y se ejecutan los módulos instantanea, inventario e informe dentro de modelo_europa.v2.paso15.x15. Una nueva descarga puede tener otro corte. Las pruebas sintéticas de test_inventario cubren ausencias, distinción de momentos, líneas y casas y la independencia de la disponibilidad previa respecto al resultado y al cierre. No hay reglas de apuesta implementadas en esta fase.
