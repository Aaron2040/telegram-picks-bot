# X13-C1 · Comparación prospectiva de estadísticas contra V2

Objetivo previo al primer sello. ¿Reduce el error y aumenta el acierto exacto sustituir solo faltas, fueras de juego y paradas? Se conservan las demás cifras de V2, incluidos goles, 1X2 y orden de marcadores. Ninguna publicación en la Mini App ni adopción automática.

Se recupera la variante LC conjunta del ensayo de ampliación de X13 (ligas, UEFA con peso 0,50 y copas nacionales 0,25). Se reconstruyen únicamente los tres conjuntos de árboles con su entrenamiento de 2021/22 a 2024/25. Antes de registrar se exige reproducir las previsiones privadas originales de LC con tolerancia absoluta 1e-12. No se eligen variantes ni se reajusta con 2025/26. Los modelos exportados y las filas individuales son privados. Las huellas se congelan al inscribir.

## Cohorte y cierre

- Primeros 300 partidos elegibles en las diez ligas de V2, pendientes y con sello de V2 combinada y calibrada, calendario concordante e inicio en las próximas 25 horas. Orden por inicio UTC e identificador. Admitir V2 ya emitida, siempre antes del saque inicial. Sellar juntos el par, su hora y la huella de V2. Guardar los descartes operativos. Los modelos comparten el corte histórico de V2, excluyendo el mismo día, jornadas iguales o posteriores y resultados aún no disponibles en la emisión del retador.
- Un encuentro por identidad y por cruce de liga, jornada y equipos. No reemplazar ni duplicar aplazados. Comprobar horario UTC, identidad, estado final y unicidad del evento al puntuar. No dar por cero un dato ausente. Informar de pendientes y discrepancias. No seleccionar los primeros en acabar. Al alcanzar 300 sellos cesan las emisiones y se sigue actualizando la puntuación.
- Medición pareada de 1.800 cantidades (300 partidos por dos equipos y tres objetivos), tanto global como por objetivo. Acierto exacto redondeando previsión al entero más próximo, mitades hacia arriba. MAE continuo antes de redondear. Diferencia X13-C1 menos V2. IC 95 % por fechas UTC completas con 10.000 remuestreos uniformes con reemplazo, semilla 2627 y ponderación por partido. Los totales de aciertos de las demás estadísticas serían idénticos en ambos modelos.
- Criterio conservador para revisión manual tras 300 pares completos y al menos dos fechas. El intervalo de diferencia de acierto conjunto debe ser estrictamente positivo y el MAE no debe aumentar en ninguno de los tres objetivos. Un total incompleto sigue pendiente, no se promueve nada. No hay ajuste durante la prueba. Si cambia una receta o un sello de referencia, detenerse antes de mezclar versiones.

## Plaza temporal

Se autoriza exclusivamente para X13-C1 una cuarta plaza durante los 300 sellos. Las tres plazas ordinarias de R1.1, M1 y X7.3-C1 siguen intactas. El límite se cierra al registrar el partido 300 y solo se sigue puntuando. No se habilita una cuarta plaza general.
