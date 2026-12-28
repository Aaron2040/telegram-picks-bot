# X15 · Fase 1 · Protocolo para revisión

Registro del 28 de diciembre de 2026. Investigación retrospectiva de precios en papel. Inventario en `e349735` y código de fase 0 en `f078219`. Este documento fija las decisiones antes de puntuar. El cálculo de resultados queda pendiente de autorización. No hay dinero, órdenes, automatización de apuestas ni cambios de modelos, plazas, sellos o tareas.

## 1. Datos y separación temporal

Solo Football-Data autorizado, las diez ligas de V2 y las ediciones identificadas por SHA-256 en [fuentes.csv](fuentes.csv). Congelar el corte parcial de 2026/27. Las ampliaciones posteriores al 22/12 irán en lotes separados con procedencia, fecha UTC y huella, sin reemplazar cortes previos.

- **2024/25** elige por separado una combinación de mercado y umbral para R1 y otra para R2. Bet365 ya quedó fijada por cobertura en el inventario.
- **2025/26** confirma una sola vez las dos elecciones congeladas. Guardar antes la configuración, el código y sus huellas. Sin retoques, sustitución del ganador ni segundas pasadas.
- **2026/27** es descriptiva. Separar los partidos hasta el 22/12/2026 inclusive de los posteriores. R3 queda fuera de la confirmación.
- **Mercados**. Solo 1X2 y más/menos 2,5 goles en tiempo reglamentario con añadido. Se excluye íntegramente el hándicap asiático del estudio, incluidos selección, sensibilidades y calibración. Su presencia en el inventario se conserva por trazabilidad.

Identidad única por liga, temporada, fecha de juego y clubes local y visitante con los alias documentados del proyecto. Solo equivalencias deterministas. Apartar duplicados, fechas incompatibles, cambios de sede o identidad dudosa. No usar goles, resultado, cuota de cierre o semejanza de precios para resolver cruces. Conservar recuentos por motivo, liga y temporada. Si falta una edición completa o falla una huella, detener el proceso.

## 2. Separar decisión, liquidación y cierre

1. Crear una vista previa con identidad, mercado, precios previos y, solo en R3, la terna V2 válida. Bloquear marcadores, resultados, estado final, precios de cierre y columnas derivadas de ellos. Para cada regla y escenario escribir la decisión, incluida la abstención, con su motivo y una huella antes de unir las demás tablas. En los CSV los prefijos CL y similares son casas. Se identifican las columnas por nombre completo.
2. Decidir solo con esta vista. Una cuota decimal válida es finita y mayor que uno. Exigir completas las dos o tres opciones de cada serie previa requerida. Sin rellenos ni sustituciones. R3 solo requiere su pronóstico y la serie previa de bet365. Una ausencia de Avg previa impide R1/R2 principales, pero no bloquea R3 ni una sensibilidad con cesta propia completa.
3. Liquidar después con resultado final oficial de liga. Mantener en el registro las decisiones sin final válido, anuladas o pendientes, contadas aparte. Liquidar solo finales válidos con identidad conciliada. No dar por perdida una pendiente. Una discrepancia entre signo publicado y goles exige revisión antes de liquidar.
4. Adjuntar al final la serie de cierre sin cambiar las decisiones. **Una apuesta sin cierre sigue contando** para aciertos, cuota media, resultado, ROI, rachas y número mínimo si está liquidada. Solo faltará su CLV. Publicar total decidido, liquidado, pendiente, con CLV y sin CLV, con motivos. No imputar cero ni cambiar de serie. Si falta todo el CLV, queda indeterminado y no pasa.

Los campos de pares y la función `eligibility` del inventario describían disponibilidad conjunta. Queda expresamente prohibido reutilizarlos como filtro para decidir. La selección original de la casa usó cobertura agregada de 2024/25, incluidos cierres, sin resultados. Se conserva tal como se aprobó.

La fuente distingue previas y cierres, pero no deja la hora de cada precio. Documenta ventanas habituales los viernes y martes en [su calendario](https://www.football-data.co.uk/matches.php) y [sus notas](https://www.football-data.co.uk/notes.txt). Ni la hora del partido ni la descarga prueban simultaneidad, disponibilidad para un usuario o precio ejecutable. La comparación histórica se interpreta con esa limitación.

## 3. Consenso y margen

El consenso principal utiliza las cuotas decimales publicadas de la serie Avg, en orden H/D/A para 1X2 y >2.5/<2.5 para goles. El cierre correspondiente usa AvgCH, AvgCD, AvgCA o AvgC>2.5 y AvgC<2.5. El máximo y la cuota individual son precios de ejecución simulada. No se usan para inferir el consenso principal.

Para una serie completa de precios o, definir `q_i = 1/o_i` y `S = suma(q_i)`. Calcular sin redondeo de presentación.

- **Proporcional, principal.** `p_i = q_i/S`.
- **Shin, sensibilidad.** Resolver `(1-z) p_i² + z p_i = q_i²/S` tomando la raíz positiva, con un z común que haga que las probabilidades sumen 1. Para S mayor que 1 usar bisección en [0, 1], límite continuo en 1, tolerancia de suma 1e-10 y máximo 100 iteraciones. Para S igual a 1 dentro de 1e-12, normalizar con z igual a 0. Si S es inferior a 1 fuera de tolerancia o falla la solución válida, dejar Shin ausente y contar el motivo. No reemplazarlo por otro método. Verificar el caso binario mediante la [equivalencia aditiva](https://github.com/mberk/shin). Una incidencia en Shin no elimina la observación principal.
- Aplicar el método correspondiente tanto al consenso previo como al cierre. En R3 la probabilidad de decisión es siempre V2 y solo cambia la referencia de cierre al sensibilizar Shin. Nunca aplicar un segundo ajuste de margen a V2.

### Sensibilidad sin Pinnacle

[Football-Data](https://www.football-data.co.uk/data.php) advierte del cambio de fiabilidad de Pinnacle desde el 23/07/2025 y de su exclusión de Avg y Max. Conservar las series publicadas para el resultado principal. Para R1 y R2 informar también un promedio propio en 2024/25 y 2025/26.

En cada partido y momento, media aritmética de cuotas decimales por opción de proveedores individuales con serie completa en ese momento. Quitar el margen después de promediar. Excluir PS y P (Pinnacle), Avg, Max y cualquier derivado. Exigir dos proveedores como mínimo en cada momento, calculados independientemente. La composición del cierre nunca restringe la previa.

| Temporada | 1X2 | Más/menos 2,5 |
|---|---|---|
| 2024/25 | B365, BF, BFE, BW, WH, 1XB | B365, BFE |
| 2025/26 | B365, BFE, BW, BV, BFD, BMGM, CL, LB | B365, BFE |

BFE es Betfair Exchange, una fuente de referencia. No se simulan ejecuciones directas en el intercambio ni comisiones. La cesta incluye bet365 y por tanto no es independiente de R2. Las casas cambian entre cursos. En goles la cesta solo existe cuando B365 y BFE están completas. Informar tamaño y composición, huecos y cobertura. El cierre propio sigue la misma definición. El precio de ejecución se mantiene en Max para R1 y B365 para R2. Así se aísla el cambio de promedio, aunque Max histórico pueda incluir Pinnacle.

Mostrar R1/R2 principales, Shin sobre Avg, proporcional sobre la cesta y Shin sobre la cesta con el mismo mercado y umbral elegidos para cada regla. Presentar coberturas propias y un contraste adicional en el universo con ambos consensos **previos** disponibles, sin exigir cierres. Estas sensibilidades no vuelven a elegir candidatos ni pueden aprobar una regla.

## 4. Decisión en papel

Una unidad fija por apuesta, sin reinvertir. Para cada opción calcular `ventaja = p_i × precio_previo_i − 1`. Umbrales inclusivos de 0,02, 0,05 y 0,08, sin redondear antes de comparar. Por partido, regla, mercado, método y umbral se admite una sola opción, la de ventaja mayor que alcance el umbral. Si ninguna lo alcanza, abstención. Empates exactos resueltos en orden 1, X, 2 o más, menos. Las variantes se contabilizan por separado, sin sumar carteras o duplicar apuestas.

| Regla | Probabilidad | Precio previo | Alcance |
|---|---|---|---|
| R1 | Consenso sin margen | Max de la opción | 1X2 o goles |
| R2 | Consenso sin margen | B365 de la opción | 1X2 o goles |
| R3 | V2 calibrada | B365 de la opción | Solo 1X2 de 2026/27 |

R1 es un techo optimista. La máxima puede proceder de casas distintas o no haber estado disponible a la vez. Un resultado aislado de R1 se etiquetará como señal teórica sin corroboración de casa única. No basta para afirmar una ventaja ejecutable ni abrir seguimiento por sí solo.

### R3 retrospectiva y exploratoria

El universo inicial son los **1.320 pronósticos archivados**, desde J2 hasta el 22/12/2026. El panel de paso 14 contiene V2 combinada. Usar la terna `probabilidad` archivada en orden local, empate y visitante y aplicar una sola vez la transformación activa `p_i^1,25 / suma(p_j^1,25)`, según `capas.calibrated`. Comprobar suma, finitud, identidad y `hasta < corte ≤ fecha`. No reentrenar ni reconstruir pronósticos desde los resultados. El archivo es retrospectivo, sin prueba de emisión previa individual. Las marcas temporales del modelo tampoco demuestran que el precio estuviese disponible cuando se emitió el pronóstico.

Control de cobertura anterior a cualquier puntuación. Se localizaron 1.223 cruces con bet365 previa completa. Quedan fuera 96 partidos de Dinamarca sin previa y Rayo Vallecano ante Athletic Club de J8, fechado el 09/12 en V2 y el 10/10 en Football-Data. No se fuerza el emparejamiento. Ninguna de estas cifras es un recuento de apuestas.

Para partidos posteriores al 22/12 mantener otra tabla acumulada, usando solo sellos reales de `V2_cal` emitidos antes del inicio y la cuota previa correspondiente de bet365 cuando exista. No duplicar la calibración. Registrar por separado desfase de captura verificable, o hora desconocida si el CSV carece de ella. El primer partido sellado corresponde al 26/12 y el corte actual de cuotas termina el 22/12. No proyectar precios ausentes. Mostrar los tres umbrales en ambas tablas sin escoger el mejor ni usarlos para promoción.

Huellas SHA-256 de las referencias locales leídas para verificar el universo, sin publicar sus registros.

| Archivo del proyecto | Huella |
|---|---|
| v2/paso14/resultados/panel.json | d5d3c0c4d168cfcb0738ddfbc8d4f43678bdd5097048be2820130ff7edb37811 |
| salida/temporada_2627.json | b005e1cd445ab1ab78051fd01d5c9468f9d9f730d8821f0f399f6913dae1a34d |
| v2/paso15/historicos/alias.json | 505be0c094d13770ec2da6e5bf6dc7f0c97b3bfcb19c1ffca2bf18adc80b6369 |
| v2/paso15/mercado_2627/clubes.json | 24061f00351867eba547797380e21d5f9a6c4297c8090fea7de551a33af582c5 |

## 5. Elección y confirmación

- En 2024/25 publicar la rejilla íntegra de dos mercados por tres umbrales para cada una de R1 y R2, con Avg proporcional, incluidas las filas con cero apuestas. **Enmienda aprobada antes de puntuar. Solo son elegibles combinaciones con al menos 300 apuestas liquidadas en 2024/25 por regla, mercado y umbral.** Si ninguna combinación de una regla alcanza 300, declararla inevaluable, sin bajar el mínimo ni elegir ni confirmar ninguna configuración para esa regla. Entre las elegibles elegir por mayor ROI global de las liquidadas dentro de cada regla. Desempatar por mayor número de apuestas liquidadas, luego umbral menor y finalmente 1X2. No elegir mediante cierres, CLV, ligas, Shin o cesta propia.
- En 2025/26 una sola lectura de los candidatos congelados y sus sensibilidades. No buscar combinaciones, ligas, métodos o umbrales alternativos tras el resultado. La familia confirmatoria contiene dos pruebas globales predefinidas, R1 y R2. Mantener la corrección por dos aunque alguna quede sin datos. Los desgloses por liga son descriptivos.
- Para pasar el filtro estadístico exigir simultáneamente al menos 300 apuestas liquidadas de la regla en 2025/26, límite inferior del IC de ROI corregido estrictamente positivo y CLV medio principal estrictamente positivo sobre los cierres válidos. Publicar la fracción sin CLV junto al dictamen. La falta de CLV total impide aprobar. R3 y las sensibilidades quedan siempre fuera.
- Si ninguna regla cumple, cerrar el estudio. Si solo cumple R1, informar su carácter optimista y la falta de corroboración en R2. Si cumple R2, proponer únicamente seguimiento en papel. Antes de programar cualquier registro futuro se comprobarán la disponibilidad gratuita y el permiso para cuotas próximas. Meta eventual de 300 apuestas nuevas con fecha, hora y precio observado. No activar nada en este paso.

## 6. Medición de la fase posterior

- Por regla, corte y liga, además del agregado de ligas, publicar decisiones, anuladas, pendientes, liquidadas, aciertos y porcentaje, cuota media tomada, saldo en unidades, ROI, CLV medio y denominadores. Si no existe denominador, mostrar «sin datos». El agregado pondera cada apuesta por una unidad.
- Liquidación con cuota decimal o. Al acertar, saldo neto `o − 1`. Al fallar, `−1`. ROI = suma de saldos netos / número de liquidadas. CLV individual = `precio tomado × probabilidad sin margen del signo al cierre − 1`, promediado entre las liquidadas con cierre válido. Expresar tasas en porcentaje. No confundir expectativa de decisión, CLV y saldo observado.
- Peor caída acumulada desde un máximo anterior del saldo, incluyendo el cero inicial. Ordenar por fecha y hora de inicio de la fuente, luego código de liga y clave estable del partido. Si falta hora, ordenar esos encuentros al final del día e indicar cuántos. Informar aparte la mayor sucesión de pérdidas sin acierto y su importe.
- Calibración del cierre Avg para todos los finales válidos con cierre, incluso sin previa, separada del filtro de apuestas. Por liga, mercado y signo, agrupar por precio decimal de cierre en [1, 1,5), [1,5, 2), [2, 3), [3, 5), [5, 10) y [10, infinito). Mostrar n, probabilidad media, frecuencia observada y diferencia. 1X2 desglosado en local, empate y visita. Para 2,5 distinguir más y menos. Dinamarca solo podrá aportar al diagnóstico de cierre de 1X2. No usar esa calibración para seleccionar ni reajustar probabilidades.
- IC por remuestreo de fechas completas, 10.000 réplicas, semilla 2627. Usar todas las fechas del universo previo de la temporada en el panel analizado, incluso fechas sin apuestas. Muestrear tantas fechas con reemplazo como haya en el panel, manteniendo juntas sus ligas y decisiones. Conservar los mismos sorteos entre reglas. Para cada liga repetir el cálculo sobre sus fechas. Recalcular los cocientes con sus denominadores, sin promediar tasas diarias. En métricas de trayectoria, concatenar bloques en el orden sorteado, manteniendo el orden dentro de la fecha. Excluir réplicas sin denominador de la métrica afectada y contar cuántas. Sin dos fechas con observaciones válidas o sin intervalo calculable, no hay evidencia para aprobar.
- Publicar IC bilaterales nominales del 95 % por percentiles 2,5 y 97,5 para métricas estimadas. Para la decisión global sobre ROI usar además Bonferroni para dos reglas, IC bilateral individual del 97,5 % con percentiles 1,25 y 98,75. Sin elegir por resultados secundarios.

## 7. Pruebas exigidas antes de puntuar

1. Alterar todos los marcadores, signos finales, cierres y sus ausencias. Las decisiones y sus huellas deben permanecer idénticas. Al borrar solo cierres, conservar también liquidaciones, ROI y rachas. Solo cambian la disponibilidad de CLV y los diagnósticos de cierre.
2. Cambiar datos de 2025/26 y 2026/27 en pruebas sintéticas. La elección de 2024/25 debe permanecer idéntica. Eliminar cuotas previas y verificar que no se sustituyen por cierres.
3. Verificar signos, probabilidades sin margen, límites de Shin, umbrales inclusivos, empates deterministas y una apuesta máxima por partido y configuración. Asegurar que Pinnacle no afecta a la cesta propia y que la composición de cierre no altera la previa.
4. Validar exclusiones por falta de identidad, sellos tardíos, duplicados y doble calibración. Comprobar los 1.320 registros archivados y sus motivos de exclusión sin mezclarlos con sellos posteriores.
5. Probar agrupación de fechas, semilla, corrección por dos, ausencia de CLV, casos sin apuestas y bloqueo de una segunda evaluación confirmatoria. Los ensayos unitarios se harán con ejemplos sintéticos antes de abrir la puntuación de las temporadas.

**Punto de parada.** Solo protocolo. Pendiente de revisión antes de implementar la puntuación o calcular rendimientos.
