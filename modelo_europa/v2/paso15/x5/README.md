# X5.1 | Especialistas para pronósticos de fútbol

**Estado de investigación. Se mantiene V2 activa y R1 en paralelo.** La versión integrada acertó 23 marcadores más entre las tres opciones. El log loss del 1X2 subió de 0,96836 a 0,96875, por lo que X5 no cumple el [filtro registrado antes de la evaluación](experimentos.md). No se inició una prueba prospectiva ni se cambiaron servicios.

## Comparación por partido

Diez ligas de 2026/27 desde la segunda jornada hasta el 22 de diciembre de 2026. Muestra histórica reutilizada de 87 fechas. Los 1.222 partidos con M1 corresponden a nueve ligas y 80 fechas. La tabla total incluye esos encuentros y 98 de respaldo. Las dos muestras no se suman.

| Muestra | Medida | V2 activa | X5 | Diferencia | IC 95 % de la diferencia |
|---|---|---:|---:|---:|---:|
| Con M1 | 1X2 | 674 | 673 | −0,08 pp | −0,37 a +0,18 |
| Con M1 | Marcador principal | 117 | 125 | +0,65 pp | −0,47 a +1,77 |
| Con M1 | Top 3 | 342 (27,99 %) | 366 (29,95 %) | +1,96 pp | +0,24 a +3,77 |
| Con M1 | Top 5 | 538 | 552 | +1,15 pp | −0,93 a +3,33 |
| Con M1 | Log loss 1X2 ↓ | 0,96417 | 0,96462 | +0,00045 | −0,00065 a +0,00160 |
| Con M1 | Log loss del marcador ↓ | 3,08354 | 3,05340 | −0,03015 | −0,04185 a −0,01832 |
| Todos | 1X2 | 727 (55,08 %) | 728 (55,15 %) | +0,08 pp | −0,25 a +0,42 |
| Todos | Marcador principal | 125 (9,47 %) | 132 (10,00 %) | +0,53 pp | −0,51 a +1,52 |
| Todos | Top 3 | 370 (28,03 %) | 393 (29,77 %) | +1,74 pp | +0,09 a +3,46 |
| Todos | Top 5 | 582 (44,09 %) | 597 (45,23 %) | +1,14 pp | −0,81 a +3,14 |
| Todos | Log loss 1X2 ↓ | 0,96836 | 0,96875 | +0,00038 | −0,00070 a +0,00155 |
| Todos | RPS ↓ | 0,19838 | 0,19835 | −0,00003 | −0,00025 a +0,00021 |
| Todos | Log loss del marcador ↓ | 3,08610 | 3,05850 | −0,02760 | −0,03819 a −0,01691 |

El 1X2 se decide con R4. El marcador proviene de M1 con rho −0,07 y las medias iniciales 1X2 y más/menos 2,5 de Football-Data eliminando el margen. No se usaron cuotas de cierre. Se reimplementó el ajuste vectorizado de la rama m1-mercado y se reprodujeron los 366 aciertos top 3 de la muestra original de M1. Las cuotas archivadas carecen de hora de captura verificable. Se trata de una reconstrucción. Para una confirmación nueva se necesitan capturas fechadas antes del inicio.

En el resto se usa la matriz de goles de X4.1 E, que ya incluye el respaldo de V2. Son 96 partidos daneses, uno neerlandés con una cuota inválida y uno español sin cruce válido. El top 3 de esos 98 pasó de 28 a 27 aciertos. El resultado agregado de +23 se descompone en +24 de M1 y −1 del respaldo. Las probabilidades de signo, la distribución de marcadores y los promedios estadísticos son salidas independientes. Sus favoritos pueden diferir.

## Estadísticas por equipo

Cada columna cuenta coincidencias exactas por equipo tras redondear. El control vuelve a elegir por fecha usando al menos 100 partidos pasados disponibles, excluida la misma fecha y cualquier jornada igual o posterior de la misma liga. Su referencia inicial es V2. El MAE mide la distancia media sin redondear para la versión fija.

| Objetivo | Especialista fijo | V2 | X5 fijo | Control progresivo | MAE V2 | MAE X5 |
|---|---|---:|---:|---:|---:|---:|
| Goles | FC.1 diferencia histórica con mercado | 823 | 833 | 823 | 0,9944 | 0,9924 |
| Remates | HU histórico V2 | 214 | 230 | 211 | 3,9708 | 4,1435 |
| Al arco | FC.3 | 448 | 461 | 441 | 1,8669 | 1,8650 |
| Córners | FC.1 bloqueos defensivos | 382 | 391 | 380 | 2,1619 | 2,1625 |
| Faltas | HU liga actual Híbrido | 281 | 303 | 281 | 2,9801 | 2,9625 |
| Amarillas | HU liga actual Híbrido | 739 | 777 | 768 | 1,0358 | 1,0285 |
| Expulsiones | Híbrido J2 | 2.407 | 2.407 | 2.407 | 0,1607 | 0,1528 |
| Fueras de juego | HU histórico X2 | 656 | 708 | 694 | 1,1588 | 1,1444 |
| Bloqueados | Híbrido J2 | 434 | 458 | 435 | 1,8700 | 1,8578 |
| Paradas | HU liga actual Híbrido | 492 | 529 | 512 | 1,5817 | 1,5748 |
| Posesión | X4.2 circulación | 96 | 116 | 83 | 7,1208 | 7,0720 |
| Saques de banda | HU con copas Híbrido | 21 | 27 | 21 | 3,9914 | 4,1743 |

Para amarillas se validaron 1.310 pares y para bandas 119. Los demás campos tienen 1.320 pares. El agregado histórico comparable excluye ambas clases de tarjetas y los saques de banda.

| Criterio de selección | Exactos en 23.760 cantidades | Tasa | Diferencia contra V2 | IC 95 % |
|---|---:|---:|---:|---:|
| V2 | 3.826 | 16,10 % | — | — |
| X5 fijo, descriptivo | 4.029 | 16,96 % | +0,85 pp | +0,57 a +1,14 |
| Control con fechas anteriores | 3.860 | 16,25 % | +0,14 pp | −0,16 a +0,43 |

La ventaja de 203 cantidades se obtuvo seleccionando especialistas al conocer todo el periodo. Con selección progresiva quedaron 34 adicionales, compatibles con ausencia de mejora. La elección previa de R4 y M1 también se basó en informes de este mismo periodo. Los intervalos de 10.000 remuestreos emparejados por fecha, semilla 2627, no corrigen la selección ni las múltiples comparaciones. No constituyen confirmación independiente.

## Catálogo reducido y uso

El [catálogo de X5](catalogo.json) conserva nueve fuentes de cantidades y V2 de respaldo. Excluye otras 27 para la inferencia de cantidades. R4 y M1 tienen labores distintas. X4.1 E se conserva solo como respaldo de marcador. El archivo de investigación sigue disponible para reproducir el estudio. Se conservaron los modelos congelados, los registros y las dependencias de la Mini App.

El módulo de [inferencia](modelo.py) acepta estimaciones previamente generadas para el mismo encuentro. El llamante debe validar identidad, fecha y disponibilidad de cada entrada antes del inicio. El proveedor de especialistas se consulta solo para las nueve fuentes seleccionadas. Se puede ejecutar la inferencia sin la base histórica. Si falta un valor retorna al respaldo por objetivo.

```python
from modelo_europa.v2.paso15.x5.modelo import predecir

# v2 contiene probabilidad y estimacion. Las estimaciones son matrices 2 x 12
# en el orden de la tabla anterior. disponibles es un diccionario por código.
resultado = predecir(v2, disponibles.get, r4=terna_r4,
                     desgaste=medias_x41_e, cuotas=cuotas_1x2_y_total)
```

Desde la raíz con Python y NumPy se pueden ejecutar las pruebas sin datos privados. El ensayo completo requiere los artefactos locales de 2026/27 de [entradas.py](entradas.py), incluyendo los informes de R4, las predicciones de FC, X2, X3 y X4, el histórico unificado y los CSV autorizados. No se publican datos originales, identificadores de partidos ni bases privadas.

```powershell
python -m unittest modelo_europa.v2.paso15.x5.test_x5
# Solo con el archivo local del estudio
python -m modelo_europa.v2.paso15.x5.evaluar
$env:X5_LOCAL = '1'
python -m unittest modelo_europa.v2.paso15.x5.test_x5
```

El evaluador reconstruye la selección histórica y el catálogo local. La predicción habitual solo lee el catálogo. Las pruebas incluyen equivalencia individual frente al cálculo por lotes en los 1.320 partidos. [Comparación y MAE](comparacion.csv) · [Detalle por liga](ligas.csv) · [Uso de cada especialista](uso.csv).
