# X1 | Fase 1 de desarrollo

**Exploratorio.** Se entrenó en 2023/24 y se eligió la regularización con 2024/25. Estas cifras proceden del mismo ajuste. No constituyen una validación independiente. Las dos temporadas posteriores siguen reservadas. No se modificó ni se evaluó V2.

## Marcadores y 1X2 en 2024/25

Los tres modelos comparten los 3.208 partidos. El log loss y el RPS favorecen valores menores.

| Métrica | Núcleo | X1a | X1b |
|---|---:|---:|---:|
| 1X2 | 1.611 (50,22 %) | **1.672 (52,12 %)** | 1.662 (51,81 %) |
| Log loss 1X2 | 1,01067 | **0,98878** | 0,99208 |
| RPS | 0,20826 | **0,20056** | 0,20160 |
| Marcador principal | 369 (11,50 %) | **379 (11,81 %)** | 374 (11,66 %) |
| Marcador entre los tres | 1.029 (32,08 %) | **1.039 (32,39 %)** | 1.029 (32,08 %) |
| Log loss del marcador | 2,96815 | **2,93842** | 2,94284 |

X1a sumó 61 aciertos de signo y diez de top 3 frente al núcleo. La diferencia de top 3 es de 0,31 puntos porcentuales. X1b quedó diez aciertos por debajo de X1a en ambas medidas. Ambos candidatos eligieron la misma penalización para goles. Al introducir la carga europea se volvieron a estimar los coeficientes de X1b.

### Dónde se usaron los factores

| Muestra común | n | Núcleo, 1X2 / top 3 | X1a, 1X2 / top 3 | X1b, 1X2 / top 3 |
|---|---:|---:|---:|---:|
| Factores completos | 2.813 | 1.426 / 918 | 1.487 / 928 | 1.477 / 918 |
| Solo núcleo por falta de soporte | 395 | 185 / 111 | 185 / 111 | 185 / 111 |
| Subconjunto con factores y carga europea | 772 | 432 / 254 | 434 / 235 | 433 / 232 |

La última fila es un análisis descriptivo posterior a la congelación y está incluida en la primera. En esos 772 partidos el núcleo acertó más top 3, aunque su log loss de marcador fue mayor (3,00788 frente a 2,98813 y 2,99749). Esta diferencia entre criterios importa al interpretar la selección. La comparación no identifica un efecto causal de jugar entre semana.

## Otros objetivos

El error absoluto medio (MAE) se calcula por equipo con la esperanza sin redondear. La posesión está expresada en puntos porcentuales. Las dos últimas columnas muestran, en el mismo orden de modelos, los aciertos redondeados y la penalización elegida. Un error medio menor puede coexistir con menos aciertos exactos.

| Objetivo | Partidos | Núcleo MAE | X1a MAE | X1b MAE | Aciertos núcleo / A / B | L2 núcleo / A / B |
|---|---:|---:|---:|---:|---:|---:|
| Goles | 3.208 | 0,93231 | 0,91721 | 0,92054 | 2.068 / 2.126 / 2.125 | 12 / 48 / 48 |
| Remates | 3.015 | 3,84150 | 3,78635 | 3,78620 | 513 / 496 / 497 | 48 / 48 / 48 |
| Al arco | 3.015 | 1,82475 | 1,79966 | 1,80481 | 1.053 / 1.061 / 1.054 | 48 / 48 / 48 |
| Córners | 3.015 | 2,14689 | 2,13852 | 2,13727 | 876 / 860 / 865 | 48 / 48 / 48 |
| Faltas | 3.015 | 2,97741 | 2,99004 | 2,99078 | 636 / 647 / 643 | 48 / 48 / 48 |
| Amarillas | 3.015 | 1,12428 | 1,12642 | 1,12635 | 1.634 / 1.610 / 1.608 | 48 / 48 / 48 |
| Expulsiones | 3.015 | 0,17665 | 0,17795 | 0,17787 | 5.470 / 5.470 / 5.470 | 3 / 12 / 12 |
| Posesión | 2.673 | 7,57264 | 7,31025 | 7,30364 | 258 / 242 / 240 | 3 / 3 / 3 |

El núcleo tuvo menor error medio en faltas, amarillas y expulsiones. Los aciertos en expulsiones incluyen los ceros observados. Su abundancia impide interpretar ese recuento como capacidad para detectar una roja. Los tres modelos carecen de datos suficientes en desarrollo para fueras de juego, bloqueados, paradas y saques de banda. No se sustituyeron las etiquetas faltantes por ceros.

## Qué quedó congelado

- **Núcleo.** Intercepto, liga, localía, ataque propio y defensa rival. Una observación por equipo. Se entrenaron coeficientes en 3.249 partidos para goles, 3.055 para cada uno de los seis conteos de acciones y 2.673 para posesión. Solo se admitieron las ligas que pasaron ambos años.
- **X1a.** Añade descanso, goles a favor y en contra por sede e historia de seis tipos de acciones, de ambos equipos. Para goles se entrenó en 2.519 partidos con bloque completo. El núcleo cubre aparte los casos sin soporte.
- **X1b.** Añade las apariciones de cada equipo en las fases principales de tres torneos europeos durante los 14 días previos. El xG por tiro queda excluido por cobertura y fecha. Ver [fase 0b](../fase0b/INFORME.md) y su relación con los ensayos previos F y O.
- Para goles, marcador y signo se compararon por separado las tres penalizaciones de los mismos ajustes Poisson. En los tres objetivos se eligieron 12, 48 y 48 para núcleo, A y B, respectivamente. Coinciden los componentes dentro de cada modelo. El signo se obtiene sumando probabilidades de la matriz. No se efectuaron simulaciones aleatorias ni se usaron cuotas.
- Cada archivo conserva los coeficientes, la regularización, el orden de variables, medias y escalas, los identificadores de clubes y las reglas de respaldo. El vector comienza con una posición fija de referencia, seguida de ligas, ataques y defensas, intercepto y variables escaladas. La referencia para un club nuevo representa el promedio estructural de la liga. No reemplaza una estadística ausente.
- El [manifiesto de congelación](congelacion.json) contiene la fecha UTC y las huellas SHA-256. Los archivos [núcleo](nucleo.json), [X1a](X1a.json) y [X1b](X1b.json) son autónomos para las predicciones con entradas preparadas. El [protocolo](../../desarrollo/PROTOCOLO.md) recoge las reglas de evaluación. El [ajuste](ajuste.json) identifica las muestras comunes y la pérdida de cada candidato. El [detalle por liga](detalle.csv) incluye las métricas y subgrupos.

## Comprobación y reproducción

Se comprobó la igualdad exacta de los tres conjuntos de parámetros y del ajuste en dos ejecuciones. Las [12 pruebas](pruebas.txt) verifican la selección temporal, fechas límite, exclusión de datos del propio día, la matriz, el respaldo y la reproducción de las métricas desde los archivos congelados. No se ejecuta el inventario multitemporada anterior.

Desde la raíz del proyecto con Python 3.12 y NumPy 2.3.5, la verificación del manifiesto funciona sin los archivos privados.

```powershell
python -B -m modelo_europa.v2.paso15.x1.desarrollo.congelar
python -B -m unittest -v modelo_europa.v2.paso15.x1.desarrollo.pruebas
```

Para reproducir el desarrollo se necesitan las copias locales permitidas de Football-Data, XG Mind, los alias del proyecto y los seis calendarios de OpenFootball. El comando de calendario descarga solo las dos campañas de desarrollo. Si cambian las huellas hay que revisar las fuentes antes de comparar con el corte. El entrenamiento y el detalle escriben en la carpeta local excluida de Git. El manifiesto y los parámetros congelados permanecen intactos.

```powershell
python -B -m modelo_europa.v2.paso15.x1.desarrollo.calendario
python -B -m modelo_europa.v2.paso15.x1.desarrollo.entrenar
python -B -m modelo_europa.v2.paso15.x1.desarrollo.detalle
```

La comparación de desarrollo se detiene aquí. No hay selección de un ganador para producción, promoción, cambios en la Mini App ni conexión a una tarea programada.
