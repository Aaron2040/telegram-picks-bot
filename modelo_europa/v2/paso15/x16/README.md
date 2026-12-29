# X16 · Cobertura gratuita, fase 0

29 de diciembre de 2026, desde las 02:40 UTC. Verificación puntual. Ambas claves funcionaron. Sin planes nuevos, tareas ni captura periódica. Solo se conservaron recuentos y el control local de consumo.

## The Odds API

**29 de 30 créditos en 27 solicitudes.** Las diez ligas están en el catálogo. La región europea devolvió 126 partidos próximos con 1X2 y 114 con ambos lados de la línea exacta de 2,5. En cada mercado se exigieron todas las opciones en la misma casa, con precio decimal mayor que 1. Las casas de ambos mercados pueden diferir. La muestra abarca la oferta devuelta, sin garantía de incluir todo el calendario.

| Liga | Próximos EU | 1X2 | Más/menos 2,5 | Región de prueba adicional¹ | Córners / tarjetas¹ | Créditos EU + prueba |
|---|---:|---:|---:|---|---|---:|
| Premier League | 20 | 20 | 20 | UK | Sí / Sí | 2 + 1 |
| LaLiga | 20 | 20 | 20 | US | Sí / — | 2 + 1 |
| Serie A | 20 | 20 | 20 | AU | Sí / — | 2 + 1 |
| Bundesliga | 18 | 18 | 12 | FR | — / — | 2 + 1 |
| Ligue 1 | 18 | 18 | 16 | DE | — / — | 2 + 1 |
| Eredivisie | 9 | 9 | 9 | SE | — / — | 2 + 1 |
| Primeira Liga | 7 | 7 | 7 | CA | — / — | 2 + 1 |
| Pro League belga | 5 | 5 | 1 | FI | — / — | 2 + 0 |
| Süper Lig | 9 | 9 | 9 | US2 | — / — | 2 + 0 |
| Superliga danesa | 0 | — | — | UK | Sin partido | 0 + 0 |

¹ Una consulta de mercados recientes del primer encuentro disponible por liga. El guion indica que no se observó en esa muestra. Para Dinamarca también se pidieron precios UK y calendario sin ofertas ni eventos. No implica que la liga carezca de cobertura durante la temporada.

**Comprobación de precios.** En un encuentro de Premier, UK devolvió ambas caras de una misma línea de córners en Betfair Exchange, Betway, LeoVegas, LiveScore Bet y Paddy Power. En tarjetas las devolvieron Betfair Exchange, Betway, LiveScore Bet y Unibet. Para las demás ligas solo se verificó el catálogo de esos dos mercados. Las 9.999 opciones de precio de la consulta EU tenían `last_update` en la casa y el mercado, ninguna en la selección individual. Esa hora indica actualización del proveedor, no garantiza la hora de cambio de cada precio.

**Casas observadas por región** (identificadores del proveedor). EU incluye precios de las nueve ligas. El resto corresponde a catálogos de un partido, por lo que las diferencias reflejan también el encuentro elegido. Las regiones identifican grupos del proveedor, sin acreditar acceso local del usuario.

- **EU** · betanysports, betclic_fr, **betfair_ex_eu**, betonlineag, betsson, codere_it, coolbet, everygame, gtbets, leovegas_se, marathonbet, **matchbook**, mybookieag, nordicbet, onexbet, **pinnacle**, pmu_fr, sport888, tipico_de, unibet_fr, unibet_nl, unibet_se, williamhill, winamax_de, winamax_fr.
- **UK** · betano_uk, betfair_ex_uk, betfair_sb_uk, betfred_uk, betvictor, betway, boylesports, casumo, coral, grosvenor, ladbrokes_uk, leovegas, livescorebet, matchbook, paddypower, skybet, smarkets, sport888, unibet_uk, virginbet, williamhill.
- **US** · betmgm, betonlineag, betrivers, betus, bovada, draftkings, fanatics, fanduel, lowvig. **US_EX** (Premier) · kalshi, limitless, polymarket, polymarket_us.
- **AU** · betfair_ex_au, betr_au, betright, ladbrokes_au, neds, picklebet_au, playup, pointsbetau, sportsbet, swiftbet, tab, tabtouch, unibet.
- **FR** · betclic_fr, netbet_fr, pmu_fr, unibet_fr, winamax_fr. **DE** · betano_de, bwin_de, interwetten_de, merkurbets_de, tipico_de, winamax_de.
- **SE** · atg_se, betinia_se, betsson, campobet_se, expekt_se, hajper_se, leovegas_se, mrgreen_se, nordicbet, pinnacle, sport888_se, svenskaspel_se, unibet_se.
- **CA** · bet99_ca_on, betano_ca_on, betmgm_ca_on, betrivers_ca_on, miseojeu_ca_qc, playalberta, playnow_ca, proline_ca_on, sportsinteraction_ca_on.
- **FI, US2 y US_DFS** sin casas en sus muestras. US_DFS se comprobó en Premier. No apareció bet365.

**Consumo.** La tabla recoge 20 solicitudes y 25 créditos. Además, catálogo y calendarios de Inglaterra y Dinamarca costaron 0 cada uno. En Premier, precios UK de córners y tarjetas costaron 2 en conjunto, y los catálogos US_EX, US_DFS y EU costaron 1, 0 y 1. Se verificó `x-requests-last` por consulta y el saldo bajó de 500 a 471. [Documentación de costes y mercados](https://the-odds-api.com/liveapi/guides/v4/) y [regiones](https://the-odds-api.com/sports-odds-data/bookmaker-apis.html).

## API-Football

**19 de 20 consultas**, contando también estado y rechazos. Cuenta Free activa. La respuesta del plan delimitó las temporadas accesibles por año de inicio a 2022–2024. El catálogo para 2026 anuncia las cuatro coberturas en las diez ligas de la tabla anterior. No hubo ninguna de ellas en juego para comprobar su entrega efectiva.

| Consulta | Solicitudes | Resultado |
|---|---:|---|
| Estado y ligas | 1 + 1 | 10/10 con eventos, alineaciones, estadísticas de partido y de jugador declaradas |
| Temporada 2026, Inglaterra y España | 2 | Ambas restringidas por el plan |
| En juego, todas las ligas | 3 | Una competición ajena a V2 en cada consulta |
| Detalle en directo por ID | 3 | Reloj avanzó, dos goles y estadísticas vacías |
| Estadísticas y eventos en vivo por separado | 2 | Sin estadísticas. Dos eventos con minuto, equipo y detalle, sin ID de jugador o asistente |
| Controles por fecha y por lista de IDs | 2 | Error en la fecha sin causa verificada y restricción del plan en la lista |
| Temporada 2024, España e Inglaterra | 2 | Ambas accesibles |
| Estadísticas, eventos y detalle de un finalizado inglés de 2024/25 | 3 | 34 de 36 valores y 16 eventos. Coincidieron los recuentos del detalle y de las consultas separadas |

**Frecuencia sin verificar en las diez ligas.** En el control externo, a las 02:41:04, 02:41:35 y 02:42:07 UTC el reloj indicó 80, 81 y 81 minutos. Los eventos permanecieron iguales y no llegaron estadísticas. Esto no permite medir el intervalo de refresco. La [guía oficial](https://www.api-football.com/news/post/how-to-get-started-with-api-football-the-complete-beginners-guide) indica 15 segundos para partidos y eventos y un minuto para estadísticas.

**Control histórico.** En ambos equipos llegaron remates totales, a puerta, fuera, bloqueados, dentro y fuera del área, faltas, córners, fueras de juego, posesión, amarillas, paradas, pases totales, acertados y porcentaje, xG y goles evitados. Ambas rojas eran nulas y se conservaron como desconocidas. No apareció el campo de saques de banda. En 16 eventos hubo minuto, equipo, jugador y detalle. Faltaron el añadido en 14, el comentario en 11 y el ID de asistencia en 5. La ausencia de esos campos opcionales puede corresponder al tipo de acción.

**Conservación personal.** La [guía del proveedor](https://www.api-football.com/news/post/how-to-get-all-data-from-a-league-with-api-football) contempla caché local y guardar informes de partidos terminados. Las [condiciones](https://www.api-football.com/terms) no confirman un permiso general para archivar indefinidamente respuestas brutas ni conceden derechos de publicación. Conservar solo agregados hasta aclarar esa parte con el proveedor. [Límites del plan](https://www.api-football.com/pricing).

### Código de verificación

`cobertura.py` requiere Python 3.11+, requests y python-dotenv. Usa las dos variables locales de la raíz, THE_ODDS_API_KEY y API_FOOTBALL_KEY. Solo funciona mediante invocación manual. `python cobertura.py --help` describe las comprobaciones y `python cobertura.py consumo` consulta el registro privado local sin solicitudes. El registro reserva el coste antes del envío, bloquea repeticiones y computa cada intento de API-Football, incluso si no consume cuota del proveedor. Los datos de cobertura cambian con la fecha.
