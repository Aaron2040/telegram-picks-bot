# X14.1 | Protocolo previo de ampliación táctica

Experimento local único, sin plazas ni activación. Partir del X14 congelado en 5876ec3. Misma receta, mismos pesos, parámetros, seis objetivos y cortes. Liga de 2021/22 a 2024/25 para entrenar junto a copas nacionales y UEFA del mismo período. Se excluyen amistosos. La muestra de 2025/26 ya fue explorada. Reutilizar para descripción los 21 partidos posteriores al 22 de diciembre de 2026 de la comparación X14 con V2, X13-C1 y X14. Conservar los valores referencia congelados. Excluir del ajuste y la evaluación los 1.320 anteriores. No hay cambios de 1X2 o marcador.

## Fuentes e indicadores

Investigar con las ediciones de 11footy, Open Matchday y Soccer Dataset de X14. Sumar la tabla fixture_lineups de la misma revisión de Soccer Dataset y los eventos, esquemas y remates localizados de 11footy. No usar cuotas, datos del día ni observaciones posteriores a la fecha límite de cada sello.

- Presencia ofensiva continuada. Fracción de remates y córners con otra acción así del mismo equipo en los dos minutos anteriores o el mismo minuto de la misma parte. Solo con recuento conciliado de remates y córners de ambos equipos.
- Intensidad defensiva global. Entradas y faltas por cien pases contrarios. Sin zonas, distinta del PPDA. Participación territorial aproximada por cuota de centros y remates en área de los dos equipos. Requiere las dos mediciones.
- Organización nominal. Tamaño de la primera y última línea de la formación y número de líneas. Solo formaciones de diez jugadores de campo. Usar el historial previo de la misma temporada o el perfil anterior, nunca el once del día.
- Distribución de los remates de juego abierto. Dispersión lateral y profundidad media según coordenadas con tres tiros válidos o más de cada equipo. Estas acciones no registran trayectorias de jugadores sin balón.
- Contraste auxiliar en los 34 partidos abiertos de Leverkusen en 2023/24 (Hudl StatsBomb). Medir presiones en campo rival, posición longitudinal del segundo jugador de campo más retrasado, largo y ancho observados ante pase rival de juego abierto. Exigir los diez jugadores de campo visibles y cinco fotogramas válidos por equipo. Resumir cobertura y correlación de Spearman con indicadores relacionados, sin seleccionar columnas por el resultado. No extrapolar medidas de un único club a diez ligas ni alimentar el ajuste con campos sin continuidad en la prueba. No hay una fuente de seguimiento continuo suficiente para entrenar movimientos sin balón.
- Media a favor y concedida, para equipo y rival, pesos liga 1, UEFA 0,5, copa 0,25. Dos antecedentes válidos de la temporada por indicador. Para formaciones se añade media de la anterior con cinco antecedentes como mínimo. Valores ausentes quedan ausentes. Sin ajustes por el rendimiento.

## Evaluación

Usar exactamente la cohorte X14. Rechazar si el corte, orden, referencias o huellas no coinciden. Diferencias de MAE y acierto con redondeo de mitades hacia arriba, sesgo e IC 95 % emparejado con 10.000 remuestreos por fecha completa, semilla 2627. Principal conjunto de faltas, fueras de juego y paradas sobre equipos completos, y desglose individual con ajuste Bonferroni. Secundarios remates, tiros al arco y córners. En el histórico comparar con X14 y LC de X13. En la muestra reciente comparar con X14, V2 sellada y X13-C1 reconstruido. Descenso del MAE con intervalo bajo cero y sin menos aciertos. Menos de 300 pares o 20 fechas se consideran descriptivos. Congelar antes de puntuar una vez, sin modificar las demás versiones.
