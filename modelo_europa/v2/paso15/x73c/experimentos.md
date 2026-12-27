# X7.3-C1 | Protocolo previo de combinación

Registro UTC 2026-12-27T02:57:53.368411+00:00. Una sola comparación descriptiva en la rama x7-retadores. Código de partida 3cfd217. La elección de los cuatro especialistas se hizo tras examinar esta misma muestra. Hay sesgo de selección. Ninguna cifra autoriza promoción ni estima por sí sola la ventaja en partidos futuros.

## Regla congelada

1. Comparar con la V2 combinada activa sobre las mismas 87 fechas y 1.320 partidos J2+ de 2026/27, diez ligas hasta el 22 de diciembre. Reutilizar las medias y dispersiones previas de X7.3, sin seleccionar de nuevo, sin reentrenar, sin tocar V2. Sin abrir 2025/26.
2. Usar directamente faltas, posesión, fueras de juego y paradas de los especialistas. Si falta una de las dos previsiones de equipo, se conservan ambos lados V2 en ese campo. El límite de paradas es la estimación de tiros al arco del rival de V2, porque ese sigue siendo el proveedor de remates. Se parte de las medias de LightGBM anteriores a aplicar esa restricción. No transportar otros campos de X7.3. No usar el resultado para decidir ninguna sustitución.
3. Mantener los restantes campos de V2, incluidos todos los marcadores, 1X2 y goles. Posesión normalizada según X7.3. Para los tres conteos, distribución marginal NB2 aprendida, con Poisson en el límite y distribución de V2 en los respaldos. Sin simulación conjunta nueva. El comparador no abre plazas del registro prospectivo.

## Medición

- Principal: acierto exacto redondeado en las nueve estadísticas comunes de X5 y X7.3 (goles, remates, al arco, córners, faltas, fueras, bloqueados, paradas, posesión), ambas partes por encuentro. Secundaria: las cuatro seleccionadas, mismas reglas. Desglosar cuántos aciertos se ganan y se pierden frente a V2, cantidad de partidos con saldo positivo, neutro o negativo y cobertura. Reportar también el subconjunto de cuatro especialistas disponibles y la referencia descriptiva de X7.3 completo.
- Por objetivo: aciertos, MAE sobre medias sin redondear y pérdida logarítmica del conteo donde sea comparable, con y sin respaldo. No promediar MAE de acciones con puntos de posesión. Control de igualdad en probabilidades, 1X2, principal y top 3. Reporte por liga.
- Diferencias emparejadas por partido y 10.000 remuestreos de fechas completas con reemplazo, percentiles 2,5 y 97,5, semilla 2627. Descartar si baja el acierto común, aumenta algún MAE de los cuatro o se altera un control. La muestra reutilizada solo permite descartar. Se necesitan autorización, plaza disponible y al menos 300 pares nuevos antes de cualquier decisión. El filtro global de mejora estricta de pérdida 1X2 o marcador es inalcanzable para una capa que los conserva. No modificar ese criterio ni activar nada.
