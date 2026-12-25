# Actualización de V2 en Windows

El ciclo cubre 2026/27 para diez ligas. Usa fuentes de resultados de Open Matchday y el calendario internacional del proyecto. Conserva el panel del 22/12/2026 como referencia independiente de las entregas posteriores.

## Operar desde PowerShell

Desde la raíz del proyecto, ejecuta una sola orden para publicar.

```powershell
.\Actualizar-V2.ps1
```

| Opción | Acción |
|---|---|
| `-Comprobar` | Reproduce el corte del 22 de diciembre en local, sin descargar, publicar ni avisar. Una diferencia devuelve código de error. |
| `-Ensayo` | Descarga datos y valida los paneles y las emisiones en una carpeta temporal. Descarta la entrega y omite los avisos. |
| `-Recuperar` | Es el modo programado. Omite el trabajo si ya hay una entrega correcta en el turno actual. |

El lanzador usa el entorno Python local y las dependencias del proyecto. La publicación funciona aunque la Mini App esté cerrada.

## Programador de tareas

La tarea **LuckyGuy-V2-6h** está programada cada seis horas a partir de medianoche, hora local. Usa [StartWhenAvailable](https://learn.microsoft.com/en-us/windows/win32/taskschd/tasksettings-startwhenavailable) y un disparador adicional al iniciar sesión. Si se pierde más de un turno, se hace una sola actualización con los datos disponibles. Windows denegó crearla para ejecutarse sin una sesión abierta. En este equipo se necesita iniciar sesión para recuperar el turno tras el arranque.

Desactivar futuras ejecuciones conserva el último panel y deja disponible la ejecución manual.

```powershell
Disable-ScheduledTask -TaskName 'LuckyGuy-V2-6h'
```

Para volver a activarla y consultar el estado, usa estas órdenes.

```powershell
Enable-ScheduledTask -TaskName 'LuckyGuy-V2-6h'
Get-ScheduledTaskInfo -TaskName 'LuckyGuy-V2-6h' | Select-Object LastRunTime,LastTaskResult,NextRunTime
```

Un resultado 0 indica que el comando terminó correctamente o que el turno ya estaba cubierto. La fecha del pie de la Mini App identifica la última publicación efectiva. La fecha de resultados indica hasta qué día hay marcadores nacionales en los datos.

## Qué se vuelve a calcular

| Paso | Entradas y salida | Qué permanece fijo |
|---|---|---|
| 9 | Las fuerzas de ataque, defensa y localía se estiman con partidos anteriores. Generan goles y los cinco marcadores con la mezcla geométrica de V2 e Híbrido J2. | Semivida de 365 días, penalización 12, prior de ascendidos de 0,1, ventana de 1.100 días, remates al 50 % y mezcla de goles 75/25. Las estadísticas auxiliares usan los coeficientes guardados y el peso original de 30 % del paso 8 y 70 % de la rama de presión. |
| 13 | Recalcula el 1X2 con ligas, contexto de copas y resultados previos de Champions, Europa League y Conference League. | Mismas reglas de ajuste y pesos. El calendario UEFA se actualiza en una copia aislada. |
| 14 | Reúne el marcador y estadísticas del paso 9 con las probabilidades del 13. | La capa de presentación y registro aplica la temperatura original de 0,8. R1 sigue separado como retador. |

El ciclo no selecciona variantes nuevas. Al reproducir el corte, los 1.320 partidos históricos usan las salidas auxiliares archivadas de sus respectivos cortes. Las 120 previas reconstruyen esas estadísticas con los coeficientes guardados. Se comprueban por igualdad exacta las estimaciones, los marcadores, las probabilidades nacionales, las UEFA y las calibradas en los 1.440 partidos. Se verifica también la salida histórica del paso 13 frente a la matriz guardada. Esta prueba comprueba reproducibilidad, no mide una mejora de precisión.

## Publicación y diagnóstico

1. Descarga resultados, calendario y jugadores, reconcilia nombres, jornada, equipos, fecha y hora. Un cambio de horario o una ambigüedad deja la emisión en revisión. Si desaparece o cambia un resultado ya adjudicado, se interrumpe la publicación.
2. Puntúa los pronósticos emitidos. Para las nuevas previsiones solo usa información de fechas anteriores al partido. No reconstruye predicciones omitidas una vez comenzado el día de juego en UTC.
3. Prepara el panel nacional, las competiciones UEFA y las nuevas entradas de V2 y R1. Conserva las emisiones previas y revisa que el panel cargue con los mismos valores. Publica con un único cambio de nombre de directorio. Intenta comprimir los archivos grandes en NTFS.
4. La entrega queda en `modelo_europa/v2/paso15/privado/jornadas/`. Los lotes con `actualizacion.json` son entregas del ciclo completo. Cada lote forma parte del registro histórico y debe conservarse. Los informes de cada ejecución incluyen `reporte.md`, `evaluacion_r1.json`, `cambios.json` y `pendientes_emision.json`.
5. Si falla el ciclo, conserva el último lote válido. El aviso privado usa la cuenta administradora verificada y omite credenciales y contenido de los partidos. Los avisos que no puedan enviarse se reintentan al ejecutar el ciclo. Consulta `privado/fallos_actualizacion.log` para ver la etapa y la hora UTC. Si Windows no llega a iniciar el proceso, revisa el historial del Programador de tareas.

La ausencia de cuotas opcionales se indica en el informe. Las simulaciones y R1 mantienen sus reglas de evaluación. Ningún resultado del ciclo promueve a un retador automáticamente.
