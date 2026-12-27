# X8 | Pi-ratings y CatBoost para 1X2

**Decisión de la prueba del 27/12/2026. Descartar X8.** El candidato X8-B acertó cuatro signos más que el núcleo en 1.639 partidos, pero el RPS aumentó en 0,00198 y el log loss subió en 0,00719. El extremo superior del intervalo del RPS fue positivo. Fallan los dos requisitos. No se entrena una versión final, no se emiten pronósticos y no se abre ninguna plaza.

## Prueba única del 06/01/2025 al 01/06/2025

[Protocolo](PROTOCOLO.md) en el commit 5be0d68. [Selección](seleccion.json) congelada en 0957089. Evaluador registrado en 6f6c856. Ningún ajuste posterior a la prueba. El acierto cuenta el signo más probable. Para RPS, log loss y ECE se prefiere un valor menor. El RPS valora también la distancia entre el signo observado y las probabilidades en el orden 1, X, 2.

| Modelo | Partidos | RPS | Log loss | Aciertos | Precisión | ECE |
|---|---:|---:|---:|---:|---:|---:|
| Núcleo | 1639 | 0,20230 | 0,98707 | 858 | 52,35 % | 1,81 % |
| X8-A | 1639 | 0,20353 | 0,99097 | 868 | 52,96 % | 1,79 % |
| X8-B | 1639 | 0,20428 | 0,99426 | 862 | 52,59 % | 1,21 % |

### Diferencias frente al núcleo

IC del 95 % con 10.000 remuestreos de 104 fechas completas, con reemplazo y semilla 2627. Las diferencias de precisión y ECE están en escala 0 a 1. ECE mide la desviación absoluta media entre la probabilidad del favorito y su frecuencia de acierto en diez tramos ponderados por tamaño.

| Modelo | Medida | Diferencia | IC 95 % |
|---|---|---:|---:|
| X8-A | rps | 0,00123 | [-0,00118, 0,00360] |
| X8-A | logloss | 0,00390 | [-0,00506, 0,01247] |
| X8-A | acierto | 0,00610 | [-0,00462, 0,01675] |
| X8-A | ece | -0,00016 | [-0,02248, 0,02442] |
| X8-B | rps | 0,00198 | [-0,00074, 0,00462] |
| X8-B | logloss | 0,00719 | [-0,00317, 0,01711] |
| X8-B | acierto | 0,00244 | [-0,00940, 0,01425] |
| X8-B | ece | -0,00603 | [-0,02700, 0,01542] |

X8-A obtuvo diez aciertos más que el núcleo. Su intervalo de acierto también incluye cero y su RPS es mayor. X8-B presentó menor ECE observado, con un intervalo compatible con ausencia de diferencia. Las ligas se muestran completas sin elegir subconjuntos por rendimiento. Los intervalos por liga son exploratorios, sin ajuste por comparaciones múltiples.

### RPS de las diez ligas y sensibilidad a campos incompletos

| Liga o grupo | n | Núcleo | X8-A | X8-B | IC 95 % de B menos núcleo |
|---|---:|---:|---:|---:|---:|
| ENG | 182 | 0,20476 | 0,21309 | 0,21377 | [0,00162, 0,01674] |
| ESP | 198 | 0,19609 | 0,19749 | 0,19914 | [-0,00304, 0,00941] |
| ITA | 195 | 0,18993 | 0,19333 | 0,19216 | [-0,00503, 0,00990] |
| GER | 171 | 0,22074 | 0,22316 | 0,21911 | [-0,00890, 0,00534] |
| FRA | 162 | 0,21108 | 0,21469 | 0,21821 | [0,00064, 0,01409] |
| NED | 154 | 0,20614 | 0,20705 | 0,20618 | [-0,00796, 0,00801] |
| POR | 155 | 0,18844 | 0,18881 | 0,19005 | [-0,00616, 0,00899] |
| BEL | 152 | 0,19741 | 0,19446 | 0,19578 | [-0,00991, 0,00656] |
| TUR | 180 | 0,19876 | 0,19405 | 0,19909 | [-0,00764, 0,00879] |
| DEN | 90 | 0,21958 | 0,21582 | 0,21533 | [-0,01344, 0,00596] |
| B completo | 1539 | 0,20190 | 0,20338 | 0,20414 | [-0,00051, 0,00501] |

B completo usa solo los cruces en que las dos plantillas tienen los ocho campos adicionales. El resultado global es el único criterio de decisión. Las tablas [por liga y métrica](prueba.csv) y [por tramo de calibración](calibracion.csv) incluyen todos los modelos sobre las mismas filas. Una celda vacía indica una comparación no aplicable o un tramo sin datos.

## Datos, selección y cobertura

Solo los CSV históricos autorizados para investigación del proyecto. No se proyectan columnas de cuotas. El lector de X1 excluye dos partidos de 2024/25 con marcadores contradictorios, uno en Alemania y otro en Bélgica, antes de construir las entradas. Las jornadas 1 a 6 de 2023/24 incluyen siete partidos disputados tras el inicio de la séptima jornada. Se verificaron seis encuentros por club, con actualización únicamente al finalizar su fecha real. De los 3.249 encuentros iniciales, 540 solo inicializan ratings y 2.709 entrenan los clasificadores y arrancan el núcleo.

Los 3.208 partidos elegibles de 2024/25 ya habían servido en X1c. El cruce de su identificador derivado con las cuatro filas por partido de X1c confirmó el solapamiento de toda la muestra, también de los 1.639 evaluados. Esto incluye las diez ligas y todas las fechas admitidas. La prueba es independiente del ajuste de X8, aunque reutiliza observaciones estudiadas anteriormente. Las temporadas 2025/26 y 2026/27 quedaron fuera al fallar el filtro.

Corte por fecha global. Las primeras 104 fechas de 2024/25 reúnen 1.569 encuentros. Se eligió por RPS entre cuatro ajustes de árboles y tres temperaturas por variante. Ambos eligieron 100 árboles y temperatura 1,15. X8-A eligió profundidad 3 y X8-B profundidad 5. [Rejilla de desarrollo](desarrollo.csv). CatBoost conserva coeficientes y calibración durante la prueba. El núcleo se ajusta cada fecha con datos estrictamente previos, semivida 180 y L2 3. Se regeneró con la exclusión inicial del protocolo, por lo que la muestra de entrenamiento difiere de la publicación original de X1c.

Las columnas de B completas requieren cinco partidos históricos útiles por club. CatBoost utiliza su tratamiento nativo de NaN. No hay sustitución por medias ni ceros. El cero inicial es únicamente la fuerza neutral de un club nuevo en la liga. El descanso se mide en días entre partidos de esa liga, sin documentación de otras competiciones. En Dinamarca no hay remates al arco en estos archivos. En Turquía falta el dato de un partido por temporada. [Cobertura completa por campo y fase](cobertura.csv).

| Temporada | Liga | Admitidos | Solo ratings | Usados | Con arco observado | B completo entre usados | Ya en X1c 2024/25 |
|---|---|---:|---:|---:|---:|---:|---:|
| 2023/24 | ENG | 380 | 60 | 320 | 380 | 270 (84,38 %) | — |
| 2023/24 | ESP | 380 | 60 | 320 | 380 | 270 (84,38 %) | — |
| 2023/24 | ITA | 380 | 60 | 320 | 380 | 270 (84,38 %) | — |
| 2023/24 | GER | 306 | 54 | 252 | 306 | 207 (82,14 %) | — |
| 2023/24 | FRA | 306 | 54 | 252 | 306 | 205 (81,35 %) | — |
| 2023/24 | NED | 306 | 54 | 252 | 306 | 205 (81,35 %) | — |
| 2023/24 | POR | 306 | 54 | 252 | 306 | 207 (82,14 %) | — |
| 2023/24 | BEL | 312 | 48 | 264 | 312 | 224 (84,85 %) | — |
| 2023/24 | TUR | 380 | 60 | 320 | 379 | 260 (81,25 %) | — |
| 2023/24 | DEN | 193 | 36 | 157 | 0 | 0 (0,00 %) | — |
| 2024/25 | ENG | 380 | 0 | 380 | 380 | 366 (96,32 %) | 380 |
| 2024/25 | ESP | 380 | 0 | 380 | 380 | 367 (96,58 %) | 380 |
| 2024/25 | ITA | 380 | 0 | 380 | 380 | 365 (96,05 %) | 380 |
| 2024/25 | GER | 305 | 0 | 305 | 305 | 295 (96,72 %) | 305 |
| 2024/25 | FRA | 306 | 0 | 306 | 306 | 291 (95,10 %) | 306 |
| 2024/25 | NED | 306 | 0 | 306 | 306 | 292 (95,42 %) | 306 |
| 2024/25 | POR | 306 | 0 | 306 | 306 | 293 (95,75 %) | 306 |
| 2024/25 | BEL | 311 | 0 | 311 | 311 | 301 (96,78 %) | 311 |
| 2024/25 | TUR | 342 | 0 | 342 | 341 | 319 (93,27 %) | 342 |
| 2024/25 | DEN | 192 | 0 | 192 | 0 | 0 (0,00 %) | 192 |

## Controles y trazabilidad

Siete pruebas sintéticas en Python 3.11.9. Se cambian los goles y tiros del día y de fechas posteriores, se trunca el calendario, se agrega un equipo nuevo y se verifica la invariancia de las previsiones ya calculadas. También se controla la omisión de los partidos de arranque, el orden temporal, los huecos de remates, el rechazo de campañas prohibidas, el RPS, el remuestreo, la salida por liga y los límites estrictos de decisión.

Para verificar las pruebas desde la raíz de la rama, usar un entorno aislado con las dependencias de requirements.txt de esta carpeta y ejecutar `python -B -m unittest -v modelo_europa.v2.paso15.x8.test_x8`. No se necesitan datos de proveedores para esas pruebas. Los módulos motor y evaluar exigen las copias autorizadas de Football-Data en modelo_europa/datos/footballdata y rechazan la sobrescritura de selección o prueba. X8_ROOT permite indicar otra raíz local para leer esos CSV. No se distribuyen datos individuales ni modelos binarios.
