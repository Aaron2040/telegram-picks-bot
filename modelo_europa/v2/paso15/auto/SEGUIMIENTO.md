# Seguimiento automático de pronósticos

La tarea de Windows `LuckyGuy-Sellados` revisa los partidos cada hora, al minuto 20 de la hora local, y al iniciar sesión. Acumula los que ya tengan acta final, incluso si quedan otros partidos de la misma jornada por jugar. Los aplazados sin acta quedan pendientes. El equipo debe estar encendido y la sesión de Windows iniciada. Puede estar bloqueada. Se recuperan los turnos perdidos y se reintenta una vez a los diez minutos si hay un fallo.

La cuenta de Windows necesita los registros locales y acceso de escritura a GitHub mediante Git Credential Manager. La Mini App y la tarea de generación de V2 funcionan por separado. El seguimiento no emite ni reestima predicciones.

## Operación

Desde la raíz del proyecto en PowerShell, instala la tarea una sola vez en el equipo que conserva los sellos. Si ya existe, el instalador se detiene.

```powershell
.\modelo_europa\v2\paso15\auto\seguimiento.ps1 -Instalar
```

Para hacer una comprobación sin publicar, usa el modo de ensayo. Para ejecutar el turno inmediatamente, usa la segunda orden.

```powershell
.\modelo_europa\v2\paso15\auto\seguimiento.ps1 -Ensayo
Start-ScheduledTask -TaskName 'LuckyGuy-Sellados'
```

Consulta el estado, el siguiente turno y el registro privado.

```powershell
Get-ScheduledTaskInfo -TaskName 'LuckyGuy-Sellados' | Select-Object LastRunTime,LastTaskResult,NextRunTime
Get-Content .\modelo_europa\v2\paso15\privado\publicacion_sellados.log -Tail 5
```

El código 0 indica que la ejecución terminó correctamente, incluso cuando la tabla ya estaba actualizada. Para desactivar y volver a activar el seguimiento, respectivamente, usa estas órdenes.

```powershell
Disable-ScheduledTask -TaskName 'LuckyGuy-Sellados'
Enable-ScheduledTask -TaskName 'LuckyGuy-Sellados'
```

## Qué se publica

Solo [SELLADOS.md](../SELLADOS.md) en `x5-especialistas`. Una actualización de la hora del corte por sí sola se omite. El publicador compara la tabla con GitHub, verifica que no disminuya la cantidad de partidos evaluados y construye el cambio desde la última revisión remota en un índice temporal. No toma el contenido del informe local ni los archivos preparados en Git. Si otro cambio llega a esa rama simultáneamente, el envío normal de Git protege el historial y la tarea vuelve a comprobarlo en el siguiente intento.

Mantén este proyecto en la rama instalada y conserva los registros privados. Si la copia local tiene cambios preparados, una edición del informe o un historial divergente, la tarea deja esa copia sin avanzar. Consulta la rama en GitHub para ver la última publicación verificada.
