# LuckyGuy | Entrenamiento con torneos UEFA

**Temporada 2026/27.** El análisis cubre los 1.320 partidos nacionales terminados desde la jornada 2 hasta el 22 de diciembre de 2026. Los resultados y las identidades de los dos equipos coinciden con los del archivo de la Mini App en los 1.320 casos. La jornada 1 nacional aporta antecedentes. Los 324 partidos de la fase de liga UEFA se usan para aprender cuando su fecha es anterior al objetivo. Los amistosos de selecciones se excluyen.

## Resultado en las diez ligas

| Modelo | Tratamiento de UEFA | Marcador principal | Top 3 | Ganador o empate | Pérdida logarítmica 1X2 |
|---|---|---:|---:|---:|---:|
| Híbrido | Sin UEFA | 129 | 350 (26,52 %) | 704 (53,33 %) | 0,9876 |
| Híbrido | Publicado | 130 | 353 (26,74 %) | 697 (52,80 %) | 0,9880 |
| Híbrido | Entrenamiento directo | 129 | 354 (26,82 %) | 701 (53,11 %) | 0,9852 |
| V2 | Sin UEFA | 125 | 366 (27,73 %) | 721 (54,62 %) | 0,9739 |
| V2 | Publicado | 125 | **370 (28,03 %)** | 721 (54,62 %) | 0,9739 |
| V2 | Entrenamiento directo | 123 | 365 (27,65 %) | **727 (55,08 %)** | 0,9728 |

Para el top 3 se cuenta una vez cada partido cuyo marcador real aparece entre los tres más probables. Para 1X2 se elige la opción de mayor probabilidad. La pérdida logarítmica mide la distribución completa del 1X2 y es mejor cuanto menor sea.

**Decisión.** Conservar los modelos de la Mini App mientras se reúnen nuevos partidos. La V2 actual acertó más marcadores. La variante V2 con UEFA acertó más signos y redujo ligeramente la pérdida logarítmica. El Híbrido ganó un solo acierto en el top 3. Una comprobación mediante integración numérica de la distribución del Híbrido, sin variabilidad del muestreo, dio 355 aciertos de top 3 en ambas variantes y 701 frente a 702 de signo.

## Cuánto cambió

Diferencias frente al modelo publicado. Los intervalos del 95 % se estimaron con 10.000 remuestreos emparejados por fecha completa. Al abarcar el cero no demuestran una ventaja estable.

| Modelo | Métrica | Fallos que ahora acierta | Aciertos que pierde | Cambio en puntos porcentuales | Intervalo |
|---|---|---:|---:|---:|---:|
| Híbrido | Top 3 | 14 | 13 | +0,08 | −0,72 a +0,75 |
| Híbrido | 1X2 | 7 | 3 | +0,30 | −0,15 a +0,79 |
| V2 | Top 3 | 3 | 8 | −0,38 | −0,86 a +0,08 |
| V2 | 1X2 | 8 | 2 | +0,45 | 0,00 a +0,95 |

En los 251 partidos de diciembre, el top 3 del Híbrido pasó de 59 a 65 y el de V2 de 73 a 69. En 1X2 pasaron de 124 a 128 y de 124 a 125, respectivamente. Diciembre pertenece a la muestra global, por lo que sirve como desglose retrospectivo.

## Qué recibió cada modelo

- **Referencia.** El Híbrido J2 publicado ya consultaba 256 encuentros UEFA como antecedentes de 61 clubes de las diez ligas. La V2 incorporaba un 25 % del Híbrido en su mezcla geométrica de tasas de gol. Se reprodujeron las tasas archivadas de ambos antes de probar cambios.
- **Control sin UEFA.** Se retiró el historial europeo del ajuste de copas del Híbrido y se recalculó también su contribución a la V2. Las copas nacionales se conservaron.
- **Entrenamiento directo.** El historial UEFA anterior se sustituye por 108 encuentros de Champions, 108 de Europa League y 108 de Conference. Los clubes se enlazan por identificador de ESPN. Cada partido tiene una sola fila de entrenamiento. Las dos perspectivas de equipo permiten medir ataque y defensa. Los 68 cruces entre clubes ajenos a las diez ligas también aportan información.
- **Híbrido.** Se conserva la base nacional por jornada. Se ajusta el error de goles con variables de carga de partidos, rendimiento propio y rendimiento concedido en copa. Se añaden como ejemplos de entrenamiento los partidos europeos terminados hasta la víspera. Para estos ejemplos se descuenta la tasa histórica del torneo por localía, suavizada al inicio. Se conserva la regularización de 48 y la semivida de 80 días. Cada estimación se evalúa con las 500.000 simulaciones del panel y las mismas semillas.
- **V2.** Se vuelve a ajustar la regresión de Poisson de goles con ataque y defensa compartidos por club, niveles de gol distintos por competición y localía, remates y tiros a puerta. Se conservan semivida de 365 días, ventana de 1.100 días, penalización de 12, peso del 50 % de remates y mezcla geométrica del 75 % de V2 con el 25 % de Híbrido. Se evalúa la matriz de marcadores de 24 × 24.
- **Temporales.** Cada evaluación usa fechas anteriores al partido, con jornadas anteriores en la misma liga. Los partidos futuros, la tabla al cierre y los resultados del día evaluado quedan fuera del ajuste. Los coeficientes finales se guardan después de construir las estimaciones retrospectivas. Los ajustes originales se desarrollaron con algunos datos de esta temporada. La comprobación definitiva necesita partidos posteriores al corte.

## Archivos

[Comparación por liga y mes](resultados/comparacion.csv) | [Pronósticos por partido](resultados/partidos.csv) | [Intervalos y métricas](resultados/metricas.json) | [Muestra](resultados/muestra.json)

[Híbrido entrenado al cierre](resultados/h_cierre.json) | [V2 entrenada al cierre](resultados/v2_cierre.json) | [Cortes Híbrido](resultados/ajuste_h.json) | [Cortes V2](resultados/cortes_v2.json)

Los JSON de cierre contienen los coeficientes de la rama de goles en su contexto de proyecto. Para repetir la comparación con las instantáneas locales ejecuta uefa.py y después evaluar.py con el entorno de Python del proyecto. Los archivos de salida quedan en la carpeta resultados de este paso.

## Tarjetas de torneos

El explorador comparte la plantilla de botones, desenfoque, teclado y pulsación táctil con las ligas. Para Champions, Europa League y amistosos se usan los recursos del catálogo de ESPN. La Conference utiliza el [emblema actualizado de UEFA disponible en Wikimedia Commons](https://commons.wikimedia.org/wiki/File:UEFA_Conference_League_full_logo_(2024_version).svg). Los dos elementos del logotipo se distribuyen horizontalmente para aprovechar el ancho sin deformar la imagen.
