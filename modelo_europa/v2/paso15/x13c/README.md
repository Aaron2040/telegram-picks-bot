# X13-C1 · Seguimiento de 300 partidos contra V2

Experimento prospectivo privado de faltas, fueras de juego y paradas por equipo. Se autoriza una cuarta plaza temporal independiente. No se toca la Mini App, las demás tareas ni los modelos actuales. La comparación no implica promoción automática.

[Protocolo](PROTOCOLO.md) · [Huella de inscripción](inscripcion.json) · [Estudio histórico](../x13/ampliacion/README.md)

## Estado inicial

El primer lote se cerró el 28 de diciembre de 2026 a las 20:09:59 UTC. Incluye seis encuentros, tres por cada una de dos ligas, y 36 cantidades sustituidas. Ningún encuentro había comenzado. Los resultados y la tabla acumulada se calculan en el equipo local, sin publicar predicciones ni expedientes de partidos en GitHub. Este archivo describe la inscripción y no actúa como marcador en directo.

## Funcionamiento

1. La exportación aislada de LC en `exportar.py` comprobó los tres conjuntos de árboles contra las 9.519 previsiones de la ampliación histórica. Requiere ficheros privados y las dependencias del estudio. Se usa LightGBM 4.6.0.
2. En la copia de trabajo x13-datos, con X13_ROOT apuntando al proyecto fuente original, `seguimiento.py` lee en modo de consulta los lotes publicados, el calendario, las predicciones V2 y la caché de finales. Guarda solo en `../x13/privado/x13c/`, excluido de Git. La ejecución de inscripción es única. El modo `--ensayo` no emite sellos. No se debe borrar ni mover la copia de trabajo durante la prueba.
3. La tarea independiente `LuckyGuy-X13-C1` usa Python sin ventana al iniciar sesión y cada 30 minutos. Se verificó con usuario limitado y sesión iniciada. Windows rechazó S4U. Sin sesión o con el equipo apagado no se capturan partidos. Se recuperan turnos perdidos sin firmar encuentros ya empezados. La fuente de resultados es el proceso de finales existente, sin nuevas consultas externas de X13-C1.
4. El informe local `SEGUIMIENTO.md` muestra avance, casos con incidencias, pares completos, aciertos, error medio e intervalos. `estado.json` indica la última ejecución. Si se crea un fichero `PAUSA` en el directorio privado, se detienen solo las nuevas emisiones. Al llegar a 300 sellos, el cupo temporal se cierra y se siguen procesando finales. Los partidos con datos incompletos no se sustituyen.
5. Para suspender la tarea completa se puede ejecutar `Disable-ScheduledTask -TaskName 'LuckyGuy-X13-C1'` en PowerShell. Se reanuda con `Enable-ScheduledTask -TaskName 'LuckyGuy-X13-C1'`. El instalador rechaza reemplazar tareas existentes y solo funciona con la copia aislada. El código para la prueba y las huellas están versionados. Los modelos, datos y lotes originales quedan fuera de la distribución.

Los siete controles sintéticos de `test_seguimiento.py` cubren horario, cierre de cupo, cambios restringidos a tres campos, inmutabilidad, cortes de información, validación de finales y decisión sobre datos simulados. Las pruebas reutilizan las dependencias de X7.3 y no necesitan registros reales.
