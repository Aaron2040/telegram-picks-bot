# LuckyGuy | Competiciones y clasificación

[Entrar en la Mini App privada](https://t.me/Sir_LuckyBot?startapp=modelo)

## Recorrido

Abre el selector de ligas y toca **Internacionales**. La primera vista corresponde a Europa. El globo distingue las asociaciones con clubes en las competiciones UEFA disponibles de las selecciones que aparecen solo por amistosos. Cambia de continente, elige Mundo o busca un país. En escritorio, al pasar por una tarjeta se resaltan los participantes de esa competición. Al elegir un país, quedan sus partidos. **Ver todos** elimina el filtro del calendario.

En cada liga nacional, pulsa **Clasificación** debajo del selector. En un torneo UEFA, utiliza **Clasificación** y **Pronóstico final**. En Conference, la segunda pestaña de tabla muestra el cierre ya conocido. Los amistosos carecen de una clasificación común.

## Datos al 24 de diciembre de 2026

| Grupo | Finalizados publicados | Programados | Clasificación |
|---|---:|---:|---|
| [Champions League](https://www.uefa.com/uefachampionsleague/standings/) | 108 | 36 | Jornada 6 de 8 |
| [Europa League](https://www.uefa.com/uefaeuropaleague/standings/) | 108 | 36 | Jornada 6 de 8 |
| [Conference League](https://www.uefa.com/uefaconferenceleague/standings/) | 108 | 0 | [Fase de liga terminada](https://www.uefa.com/uefaconferenceleague/news/02ac-2254d27af8a9-c680109a62d8-1000--uefa-conference-league-matchday-6-round-up-brighton-monac/) |
| [Amistosos de selecciones](https://www.espn.com/soccer/scoreboard/_/league/fifa.friendly) desde enero de 2026 | 374 | 7 | Sin tabla |

Las diez ligas nacionales suman 180 equipos y 1.410 encuentros cerrados. Las posiciones y los puntos actuales proceden de las tablas de ESPN. Cada tabla se comprueba contra los partidos jugados, victorias, empates, derrotas y goles de los dos lados. Se mantienen los ajustes en puntos publicados por el proveedor. Las fechas de las fichas son las del último resultado incluido. Los nombres y regiones corresponden a asociaciones deportivas. Los territorios muy pequeños se representan de forma aproximada a la resolución del atlas.

La cobertura de clubes internacionales se limita a la fase de liga, sin eliminatorias. El calendario y las tablas UEFA proceden de ESPN, con los archivos de trabajo de la fase 11 como referencia de jornadas e información de los partidos. La pestaña de clasificación sigue el [formato de la fase de liga](https://documents.uefa.com/r/Regulations-of-the-UEFA-Champions-League-2026/27/Article-17-Match-system-league-phase-Online?contentId=z80npkZwtB5MkmwVqnk6XA). Los amistosos cubren los registros disponibles del proveedor, con resultados y previsión de goles. La lista de futuros se limita al calendario descargado.

## Qué se entrena

- Clubes. Un modelo Poisson de ataque y defensa utiliza 1.734 partidos terminados, incluidos 324 europeos. Las medias de local y visitante se estiman por competición. La semivida del peso temporal es de 120 días y la regularización L2 vale 5. Los resultados UEFA actualizan la fuerza de los clubes, sin dar puntos domésticos.
- Selecciones. Otro modelo utiliza 641 amistosos, incluidos 267 de 2025 para aportar historial. La semivida es de 365 días y se neutraliza la localía. La previa reconstruida de cada día solo incluye resultados anteriores. Las selecciones sin registros usan la media. Los IDs de selecciones se mantienen separados de los de clubes.
- Las fichas europeas aprovechan las previas por jornada del experimento UEFA ya existente. Para la proyección europea se simulan los cruces oficiales pendientes con las medias de goles de las previas. Tras la séptima jornada se recalculan las medias de goles futuras con el modelo de clubes. Sin dato de una estadística, el panel usa una raya.
- Para la tabla nacional se simulan los cruces restantes a ida y vuelta, sin exigir una fecha definitiva de cada partido. Se contempla [Bélgica con 18 equipos](https://www.proleague.be/nieuws/vanaf-seizoen-26-27-met-18-clubs-in-de-jupiler-pro-league) y la [fase final de Dinamarca](https://cms.superliga.dk/media/amockaym/datoplan-efter%C3%A5r-2026.pdf) en dos grupos de seis con puntos acumulados.
- El orden previsto se calcula por posición media en 10.000 cierres de temporada. Los puntos medios pueden ordenar de manera distinta. Los desempates simulados usan diferencia de goles, goles anotados y sorteo si persiste la igualdad. Los criterios oficiales específicos de cada torneo pueden producir diferencias. Un 100 % simulado tampoco garantiza el resultado.
- El registro de pronósticos y las versiones publicadas de Híbrido y V2 permanecen intactos.

## Aporte de los partidos UEFA al modelo de proyección

Se reentrenaron dos variantes con cortes semanales a partir del 1 de octubre. Se pronosticaron los mismos 864 partidos nacionales de 49 fechas, del 9 de octubre al 22 de diciembre. Se usaron solo partidos anteriores al comienzo de cada bloque. Los intervalos se estimaron con 5.000 remuestreos pareados por fecha.

| Métrica | Solo liga | Liga y UEFA | Intervalo del 95 % para el cambio |
|---|---:|---:|---:|
| Marcador principal | 8,68 % | 8,68 % | −0,84 a +0,91 puntos |
| Marcador entre tres | 25,81 % | 26,27 % | −0,98 a +1,76 puntos |
| Ganador o empate | 53,59 % | 53,24 % | −1,38 a +0,67 puntos |
| Pérdida logarítmica 1X2 | 0,9932 | 0,9883 | −0,0102 a +0,0005 |
| Error absoluto medio en goles por equipo | 1,0220 | 1,0193 | −0,0080 a +0,0029 |

Los intervalos incluyen cero. Esta prueba mide predicciones por encuentro dentro del modelo de proyección. Aún falta evaluar las posiciones finales cuando terminen las competiciones.

[Resultados por partido](salida/validacion_semanal.csv) · [Datos de clubes](salida/entrenamiento_clubes.csv) · [Datos de selecciones](salida/entrenamiento_selecciones.csv)

## Mantenimiento

La ruta privada POST /modelo/competiciones exige el mismo control de administrador que el resto del panel. Los archivos de entrenamiento no se publican como recursos web. Tras la actualización nacional, el servidor ejecuta actualizar.py. Si la fuente falla o no cuadra, conserva el panel anterior. Queda acotado a la temporada 2026/27 y su calendario de fase de liga.

Desde la raíz, con el Python del proyecto, ejecutar en orden según lo que se necesite.

- python modelo_europa/internacional/descargar.py para descargar de nuevo todo el histórico de amistosos y las tablas nacionales.
- python modelo_europa/internacional/actualizar.py para refrescar las tablas, los meses recientes y las jornadas europeas pendientes.
- python modelo_europa/internacional/generar.py para recalcular desde la caché sin red.
- python modelo_europa/internacional/validar.py para repetir la comparación semanal.
- python -m unittest discover -s tests -p "test*lab*.py" para comprobar el panel.
- node modelo_europa/internacional/prueba_panel.cjs para probar en Edge con Playwright, el servidor local y la muestra de interfaz. La prueba intercepta solicitudes de datos en el navegador y no usa una sesión de Telegram.
