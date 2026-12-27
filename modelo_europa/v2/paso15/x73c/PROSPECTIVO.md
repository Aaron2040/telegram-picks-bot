# X7.3-C1 | Seguimiento prospectivo frente a V2

Cuarta plaza autorizada para esta prueba, junto con R1.1, M1 y X5.1. X5.2 sigue como variante en papel. La reserva local bloquea nuevas altas de otros experimentos en la misma plaza. V2 sigue siendo la referencia. Sin promoción automática.

## Protocolo previo a la primera emisión

- Primeros 300 encuentros elegibles de las diez ligas de 2026/27 por inicio UTC e identificador, en la ventana habitual de hasta 25 horas. Si el seguimiento arranca durante la ventana, se registra la hora real. Solo partidos sin empezar con sello V2 previo, calendario e identidad coincidentes y previsiones completas de los nueve objetivos. Nunca se completa un sello anterior. Se guarda aparte la posesión de la entrega V2 compatible y su huella. Las horas de ambos modelos pueden diferir.
- X7.3-C1 conserva la receta y los modelos congelados de faltas y posesión. Los ajustes progresivos de fueras y paradas solo emplean fechas y jornadas anteriores, con el mismo corte histórico de entrada que en X7.3 y finales posteriores disponibles antes de emitir. Se registra el uso de respaldo V2 y el límite de paradas. Probabilidades y marcadores de V2 son compartidos.
- Cierre de inscripciones tras 300 sellos distintos. Puntuar solo finales validados de ESPN con hora e identidad coincidentes y las nueve estadísticas disponibles por lado. Mantener visibles los pendientes e incidencias sin reemplazar encuentros ni seleccionar por resultado. Con menos de 300 pares completos la muestra es insuficiente. Se sigue revisando después del último registro.
- Principal, porcentaje de aciertos exactos sobre 18 valores por partido (goles, remates, al arco, córners, faltas, fueras, bloqueados, paradas y posesión). Secundaria, ocho valores de los cuatro especialistas. Redondear ambas partes al entero más cercano con mitades hacia arriba. Por variable calcular también MAE sin redondear. IC del 95 % para diferencias C1 menos V2 por remuestreo de fechas completas (10.000, semilla 2627) desde dos fechas. No mezclar MAE con unidades distintas.
- Revisión humana al completar 300. Un descenso en acierto global o aumento en cualquier MAE especialista impide recomendarlo. El criterio general de mejor log loss de marcador o 1X2 sigue sin poder satisfacerse con una capa que conserva ambas salidas. Separar este informe de los 1.320 partidos exploratorios.

## Operación

La tarea LuckyGuy-Sellados actualiza primero la caché de finales y después la comparación privada cada hora. El comando del módulo modelo_europa.v2.paso15.x73c.seguimiento admite --ensayo sin emisiones y --inscribir para crear la reserva única en el equipo autorizado con las dependencias de X7.3. Se requiere la carpeta privada de modelos y datos. El informe se regenera en privado/x73c/SEGUIMIENTO.md. El archivo local privado/x73c/PAUSA impide nuevas emisiones y permite seguir puntuando. No se publica ningún detalle de partido ni se modifica la aplicación.
