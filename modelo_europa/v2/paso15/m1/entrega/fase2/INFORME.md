# M1 | Fase 2. Apertura de la prueba prospectiva

**Estado pendiente.** A las 18:04 UTC del 25/12/2026, M1 tenía 20 previsiones desfasadas, ninguna simultánea con V2 y ninguna dentro de los últimos 30 minutos. De los 300 pares principales con resultado necesarios hay **0**. No se puede medir ventaja aún. V2 sigue activa y la tarea programada permanece intacta.

El [protocolo previo](REGISTRO.md) se publicó antes de la primera lectura en el commit 72788af33e979fbf33bfdcc638ee77549275ebfe. La captura es manual. La modalidad observacional de M1 ocupa una plaza junto con R1. No se han cambiado los registros originales.

## Cobertura en el corte


| Liga | V2 | M1 | Principales | Desfasadas | Cercanas | Sin M1 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Premier League | 21 | 20 | 0 | 20 | 0 | 1 |
| LaLiga | 11 | 0 | 0 | 0 | 0 | 11 |
| Serie A | 20 | 0 | 0 | 0 | 0 | 20 |
| Bundesliga | 18 | 0 | 0 | 0 | 0 | 18 |
| Ligue 1 | 9 | 0 | 0 | 0 | 0 | 9 |
| Eredivisie | 9 | 0 | 0 | 0 | 0 | 9 |
| Primeira Liga | 8 | 0 | 0 | 0 | 0 | 8 |
| Bélgica | 9 | 0 | 0 | 0 | 0 | 9 |
| Süper Lig | 9 | 0 | 0 | 0 | 0 | 9 |
| Superliga | 6 | 0 | 0 | 0 | 0 | 6 |

El denominador son las 120 previsiones ya emitidas. La Premier tiene 20 partidos con M1 de 21 (95,24 %). Falta Leeds contra Everton del 1 de enero. Los 99 partidos de otras ligas esperan una fuente válida. Las filas sin M1 mantienen sus probabilidades vacías. El [CSV](partidos.csv) conserva todas las V2 con las horas originales, las nuevas previsiones y las diferencias en segundos. La revisión de [cobertura y métricas](resumen.json) separa fuentes y grupos. Los intervalos y métricas sin partidos resueltos quedan nulos.

## Premier League

Se usó [Open Matchday de oladeeayo](https://github.com/oladeeayo/open-matchday/tree/3a0f7d10f4464de0567b3166422b6f1cef472228) para investigación privada con atribución. Los dos archivos proceden de la misma revisión del 24/12 a las 14:30:06 UTC. Se leyeron el 25/12 a las 18:00:32 UTC. V2 se había emitido el 24/12 a las 07:03:51 UTC. El desfase fue de 125.800,79 segundos frente a la base y 125.524,57 frente a la calibrada. Las horas de captura, actualización de origen, cálculo de M1 y saque inicial se mantienen separadas. La antigüedad de una revisión impide llamarla cuota efectiva de cierre aunque se consulte cerca del inicio.

Cada partido contó con 18 o 20 casas por mercado. Se descartaron las líneas distintas de 2,5, los parciales, las selecciones ambiguas y las cuotas no válidas. Se normalizó cada casa por separado y se renormalizó la mediana de las probabilidades. Se usó rho de −0,07 sin volver a estimarlo. El máximo residuo fue 0,00447. No hay residuos por encima de 0,03 en esta tanda.

**Tercera referencia.** Se conservaron de forma privada las 14.770 ofertas de marcador exacto a tiempo completo con casa, índice, etiqueta y precio. Todas las etiquetas de selección estaban vacías. No se encontró una correspondencia verificable entre índice y marcador. Quedan pendientes de identificación y excluidas de puntuación. No se usaron en el ajuste de M1.

### Próximas ventanas manuales de Premier

Ejecutar el comando con `--cerca` en cada ventana que interese. El extremo inicial se incluye, el saque inicial se excluye. Ninguna captura de cierre se ha programado. Se trata de horas de la agenda del proyecto en UTC, sujetas a nuevos controles de identidad.

| Fecha UTC | Desde | Antes de | Partidos |
| --- | ---: | ---: | ---: |
| 2026-12-26 | 12:00 | 12:30 | Aston Villa – Leeds |
| 2026-12-26 | 14:30 | 15:00 | Everton – Sunderland, Fulham – Brighton, Ipswich – Brentford, Spurs – Bournemouth |
| 2026-12-26 | 17:00 | 17:30 | Hull – Liverpool |
| 2026-12-26 | 19:30 | 20:00 | Newcastle – Man City |
| 2026-12-27 | 13:30 | 14:00 | Coventry – Chelsea |
| 2026-12-27 | 16:00 | 16:30 | Man Utd – Nott'm Forest |
| 2026-12-27 | 18:30 | 19:00 | Crystal Palace – Arsenal |
| 2026-12-29 | 19:00 | 19:30 | Hull – Leeds, Spurs – Brighton |
| 2026-12-29 | 19:45 | 20:15 | Everton – Man City |
| 2026-12-30 | 19:00 | 19:30 | Coventry – Brentford, Crystal Palace – Bournemouth, Fulham – Arsenal, Man Utd – Sunderland, Newcastle – Nott'm Forest |
| 2026-12-30 | 19:45 | 20:15 | Aston Villa – Liverpool, Ipswich – Chelsea |

## Otras nueve ligas

[Football-Data anuncia próximos partidos](https://www.football-data.co.uk/matches.php) con 1X2 y totales de goles. El [diccionario](https://football-data.co.uk/notes.txt) documenta la línea de 2,5 por casa. Esto no garantiza dos casas completas en cada liga o partido. Su [política de uso](https://football-data.co.uk/contact.php) contempla herramientas privadas no comerciales para uso personal o investigación con descargas manuales o automatización ligera de hasta dos veces por semana. No se presupone licencia comercial, de redistribución ni para entrenamiento automatizado. M1 está congelado.

Los manifiestos locales documentan dos tandas de descargas el 25/12. No se realizó otra descarga automática del proveedor. No se encontró un archivo futuro manual en esta revisión. Por ello, **no se verificó la disponibilidad efectiva por liga del fichero vigente**. El importador de próximos partidos se verificó con ejemplos sintéticos. Exige tiempo británico de inicio, competición, fecha, equipos y hora coincidentes con la agenda. Ignora agregados, cierres y filas de Premier. Dinamarca carece de una serie previa comparable en el inventario histórico.

Como alternativa a revisar, [The Odds API](https://the-odds-api.com/sports-odds-data/betting-markets.html) documenta h2h y totals. Antes de usarla habría que confirmar licencias, cobertura de fútbol a 2,5 y dos casas distintas por mercado. No se contrató, consultó mediante API ni integró. En la revisión utilizada de Open Matchday solo se encontró la tabla de mercados de Premier entre las diez ligas.

## Cómo se decidirá

Las capturas previas dentro del mismo minuto UTC que la emisión base de V2 y selladas antes o en ese instante son las únicas principales. El comando manual no puede garantizar la coincidencia ni retrotraer una emisión existente. Las lecturas del resto de minutos y las posteriores se evalúan aparte. Se conserva una primera previsión por categoría y la última lectura válida de los 30 minutos anteriores al inicio en una tabla secundaria. Una misma captura puede servir para el análisis desfasado y el cercano, sin sumarse entre grupos.

El informe local usa los resultados validados del último lote de V2. Compara por fuente la pérdida del marcador, top 1, top 3, 1X2, pérdida 1X2 y RPS. La prueba principal aplica el protocolo prospectivo del proyecto con al menos 300 pares simultáneos resueltos por fuente y dos fechas. Requiere el límite superior del IC 95 % de la diferencia M1 menos V2 en pérdida 1X2 bajo cero sin perder top 3. Se remuestrean fechas completas 10.000 veces. Una recomendación favorable requeriría revisión humana.

Las [14 pruebas](pruebas.txt) pasaron. Las restricciones que quedan son la falta de etiquetas de marcador, los partidos de otras ligas sin fichero comprobado y las ventanas horarias todavía futuras. No hay evaluaciones retrospectivas añadidas a la muestra limpia.
