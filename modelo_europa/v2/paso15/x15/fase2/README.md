# X15 · Estudio de precios en papel

**Cerrado sin seguimiento.** Ninguna regla acredita ventaja bajo el [protocolo enmendado](../PROTOCOLO.md). R1 perdió 70,15 unidades en la confirmación. R2 quedó sin candidata y R3 es exploratoria. Una unidad por decisión liquidada. No se usó dinero ni se enviaron apuestas.

## Confirmación única, 2025/26

R1 utiliza el promedio publicado sin margen proporcional y el máximo previo de Football-Data. Se congeló 1X2 con ventaja mínima del 5 % en [94422f1](https://github.com/Aaron2040/telegram-picks-bot/commit/94422f1) antes de puntuar este curso. Estos resultados corresponden a la muestra completa de la regla principal, con 271 liquidaciones en 118 fechas.

| Prueba conjunta | Resultado | Cumple |
|---|---:|:---:|
| Al menos 300 liquidaciones | 271 | No |
| Límite inferior corregido del ROI mayor que cero | −58,73 % | No |
| CLV medio mayor que cero | +13,84 % | Sí |

25 aciertos (9,23 %), cuota media 11,51. Saldo −70,15 u y **ROI −25,89 %**. IC 95 % del ROI de −55,05 % a +6,74 %. IC 97,5 % con Bonferroni para dos reglas de −58,73 % a +11,15 %. Caída máxima 83,10 u y racha máxima de 37 pérdidas seguidas (37 u). Las 271 apuestas tienen CLV, sin pendientes. IC 95 % del CLV medio de +11,61 % a +16,20 %.

El CLV contrasta el máximo previo con la probabilidad implícita del cierre. La cuota máxima es optimista y puede no estar disponible al mismo tiempo o para el usuario. El cierre tampoco garantiza la frecuencia real. Por ejemplo, en toda la muestra con cierre, los 148 visitantes con cuota media de cierre de 10 o más acumularon una probabilidad media de 7,10 % y una frecuencia observada de 3,38 %. Es un diagnóstico descriptivo de calibración, ajeno a la selección de reglas.

### Sensibilidades del candidato fijo

| Serie y método | N 24/25 | ROI 24/25 | N 25/26 | ROI 25/26 | CLV 25/26 |
|---|---:|---:|---:|---:|---:|
| Avg proporcional | 434 | −23,00 % | 271 | −25,89 % | +13,84 % |
| Avg Shin | 49 | −43,04 % | 20 | +55,50 % | +13,89 % |
| Cesta sin Pinnacle proporcional | 366 | −18,25 % | 228 | −35,75 % | +13,83 % |
| Cesta sin Pinnacle Shin | 115 | −8,17 % | 32 | +1,88 % | +15,71 % |

Los resultados de Shin con 20 y 32 apuestas son muy inciertos. El IC 95 % del ROI de Avg Shin abarca de −31,15 % a +143,75 %. Ninguna sensibilidad puede sustituir al principal. Las tablas distinguen el universo propio del que exige ambos consensos previos. Para este candidato coincidieron sus resultados agregados. La cesta excluye a Pinnacle del promedio y conserva Max como precio de ejecución.

## Desarrollo, 2024/25

[Enmienda 1163402](https://github.com/Aaron2040/telegram-picks-bot/commit/1163402) anterior al cálculo. El mínimo de 300 se aplica independientemente a cada fila. Solo dos fueron elegibles. El mayor ROI entre ellas fue negativo y se mantuvo para la confirmación tal como exigía el criterio. Los resultados positivos con pocos casos no entraron.

| Regla | Mercado | Umbral | Liquidadas | Aciertos | Saldo u | ROI | Selección |
|---|---|---:|---:|---:|---:|---:|---|
| R1 | 1X2 | 2 % | 1.056 | 133 | −250,24 | −23,70 % | Elegible |
| R1 | 1X2 | 5 % | 434 | 35 | −99,80 | −23,00 % | Elegida |
| R1 | 1X2 | 8 % | 223 | 14 | −38,23 | −17,14 % | Insuficiente |
| R1 | Más/menos 2,5 | 2 % | 83 | 24 | −14,12 | −17,01 % | Insuficiente |
| R1 | Más/menos 2,5 | 5 % | 17 | 8 | +2,54 | +14,94 % | Insuficiente |
| R1 | Más/menos 2,5 | 8 % | 3 | 1 | +0,15 | +5,00 % | Insuficiente |
| R2 | 1X2 | 2 % | 139 | 23 | −13,97 | −10,05 % | Insuficiente |
| R2 | 1X2 | 5 % | 34 | 5 | −3,50 | −10,29 % | Insuficiente |
| R2 | 1X2 | 8 % | 7 | 0 | −7,00 | −100,00 % | Insuficiente |
| R2 | Más/menos 2,5 | 2 % | 3 | 1 | +0,40 | +13,33 % | Insuficiente |
| R2 | Más/menos 2,5 | 5 % | 0 | 0 | 0 | Sin datos | Insuficiente |
| R2 | Más/menos 2,5 | 8 % | 0 | 0 | 0 | Sin datos | Insuficiente |

**R2 (bet365) es inevaluable.** Su máximo fue 139. Al no existir mercado ni umbral congelados para ella, no se puntuó en confirmación ni se eligieron sensibilidades en su lugar. La corrección mantuvo dos pruebas.

## Descriptivo de 2026/27 hasta el 22 de diciembre

| Regla 1X2 | N | Aciertos | Cuota media | Saldo u | ROI | IC 95 % del ROI | CLV |
|---|---:|---:|---:|---:|---:|---|---:|
| R1 al 5 % | 201 | 21 | 11,55 | −8,37 | −4,16 % | −49,94 a +47,06 % | +13,37 % |
| R3 al 2 % | 938 | 320 | 4,14 | −14,23 | −1,52 % | −12,05 a +9,77 % | −4,09 % |
| R3 al 5 % | 772 | 251 | 4,44 | −7,03 | −0,91 % | −12,18 a +10,76 % | −4,06 % |
| R3 al 8 % | 624 | 186 | 4,70 | −18,43 | −2,95 % | −17,59 a +12,29 % | −3,76 % |

R3 confronta V2 calibrada con bet365. Se revisaron 1.320 pronósticos archivados de J2 en adelante, con 1.223 pares aptos, 96 daneses sin previa y un cruce español excluido por fecha incompatible. La tabla usa las 1.410 filas de la fuente como base de auditoría. Las 91 sin cruce V2 incluyen la primera jornada y el desfase español. R3 es retrospectiva, sin sello individual previo verificable y sin capacidad para aprobar. No se seleccionó ningún umbral. Shin solo altera su CLV.

**Después del 22/12** hay cero pares con cuotas para los sellos posteriores. El 28/12 se comprobó que los diez archivos de Football-Data conservaban las huellas de fase 0. El primer partido sellado era del 26/12. No se imputaron precios. En ninguno de los cortes hubo liquidaciones sin CLV. El algoritmo conserva la liquidación si falta cierre.

## Archivos de auditoría

| Corte | Global | Global y ligas | Calibración de cierre | Cestas | Huellas |
|---|---|---|---|---|---|
| [Rejilla 2024/25](desarrollo/rejilla.csv) | [Global](desarrollo/global.csv) | [Detalle](desarrollo/medidas.csv) | [Calibración](desarrollo/calibracion.csv) | [Composición](desarrollo/cestas.csv) | [Registro](desarrollo/cierre.json) |
| 2025/26 | [Global](confirmacion/global.csv) | [Detalle](confirmacion/medidas.csv) | [Calibración](confirmacion/calibracion.csv) | [Composición](confirmacion/cestas.csv) | [Registro](confirmacion/cierre.json) |
| 2026/27 | [Global](descriptivo/global.csv) | [Detalle](descriptivo/medidas.csv) | [Calibración](descriptivo/calibracion.csv) | — | [Registro](descriptivo/cierre.json) |

Intervalos con 10.000 remuestreos por fecha completa, semilla 2627. Cada réplica suma las apuestas de sus fechas. Las rachas y caídas conservan el orden interno del bloque. Celdas vacías indican métricas sin denominador o sin dos fechas válidas para intervalos. La calibración incluye cierres sin previa y omite tramos vacíos. Cada escenario se interpreta por separado.

La fuente carece de hora de captura individual. [Football-Data](https://www.football-data.co.uk/data.php) describe el cambio de composición de Avg y Max y las limitaciones de Pinnacle. No se demuestra simultaneidad ni acceso efectivo a la cuota máxima.

### Comprobación sin datos privados

Con Python 3.11 o posterior y NumPy, ejecutar desde la raíz del repositorio en la rama x15-cuotas.

```powershell
python -B -m unittest modelo_europa.v2.paso15.x15.test_inventario modelo_europa.v2.paso15.x15.test_papel modelo_europa.v2.paso15.x15.fase2.verificar
```

Las pruebas usan casos sintéticos y verifican las tablas, huellas y cortes. El evaluador original requiere las ediciones privadas exactas del inventario, FD_ROOT, la instantánea X15_SNAPSHOT y los archivos locales de V2. Las etapas desarrollo, confirmacion y descriptivo quedan cerradas. Se impide repetirlas contra el mismo directorio. No se han publicado partidos individuales, datos originales, claves ni bases de datos.
