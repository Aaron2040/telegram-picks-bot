# X16 · Capturas de fase 2

Esta utilidad sigue el [protocolo aprobado](PROTOCOLO_FASE1.md). Solo lee el calendario publicado de 2026/27 y la hora de los sellos V2 en el proyecto operativo. No escribe en ellos. No apuesta, no realiza operaciones de cuenta y no incorpora precios a un modelo. Su única fuente de cuotas es The Odds API, región EU.

## Estado inicial

El primer turno del 29/12/2026 UTC encontró cinco partidos dentro de la ventana previa, tres de Inglaterra y dos de Portugal. Dos consultas de precios consumieron cuatro créditos. En los cinco se obtuvo consenso de tres o más casas convencionales en ambos mercados. La recepción fue posterior a V2 en los cinco. La primera comprobación automática posterior mantuvo cinco partidos y cuatro créditos gastados. Los cierres reales seguían pendientes. Las pruebas de cierre se hicieron con datos sintéticos.

La tarea independiente **LuckyGuy-X16-Cuotas** usa la cuenta propietaria con permisos limitados y modo S4U. Se inicia 30 segundos después del arranque y vuelve a ejecutarse cada minuto sin requerir inicio de sesión. Windows lanza directamente `pythonw.exe` sin consola. El equipo debe estar encendido, despierto y conectado. Al recuperar un turno, solo se consultan ventanas aún válidas. No se recuperan precios históricos.

## Operación

El Programador de tareas invoca Python sin consola cada minuto. Este intervalo corresponde al reloj local de la tarea. No significa una petición por minuto. Se comprueban los calendarios de forma escalonada y se verifica nuevamente el evento justo antes de cada lectura de pago. El plan se recalcula a partir de las últimas horas publicadas. Cada solicitud de precios agrupa los eventos pertinentes de una liga. Pueden compartir consulta una previa y un cierre de partidos distintos.

- Previa a 24 horas, admisible entre 36 y 12 horas antes.
- Cierre observado a 5 minutos, admisible entre 10 y 2 minutos antes. No garantiza la última cuota negociable. No se conoce por esta vía la hora efectiva de un pitido inicial adelantado respecto de ambas fuentes. Revisar incidencias de horario antes de cualquier evaluación posterior.
- 1X2 primero. El plan asigna la capacidad restante a pares completos de más/menos 2,5. Los resultados de otras líneas se excluyen. Una línea o un cierre ausente se mantiene como dato faltante.
- La selección de encuentros usa horarios e identidad y prescinde de los precios. Las equivalencias de clubes están acotadas por liga. Un cambio de inicio crea otra versión. Los casos ambiguos se apartan.
- El consenso previo se almacena con su muestra propia. La comparación utiliza las mismas tres o más casas convencionales, probabilidades proporcionales sin margen y medianas normalizadas. Los intercambios se guardan fuera del consenso. Solo se considera simultánea con V2 una lectura a cinco minutos o menos de la emisión. No utilizar precios posteriores para reconstruir decisiones anteriores.

La cuota ordinaria máxima es 450 créditos por ciclo, más 30 para incidencias y 20 protegidos. Se reserva el coste máximo antes del envío y se comprueban las cabeceras. Las reservas sin confirmación cuentan completas. El saldo externo puede reducir la capacidad antes de esos topes. La herramienta controla sus propias peticiones. Evitar otros consumidores simultáneos de la clave. Un 401, 403, 429 o una inconsistencia de consumo deja la tarea en pausa lógica durante el ciclo. Revisar el registro privado antes de intervenir.

### Controles de Windows

En PowerShell con la misma cuenta, consultar la tarea, desactivarla o reactivarla según corresponda.

```powershell
Get-ScheduledTaskInfo -TaskName 'LuckyGuy-X16-Cuotas'
Disable-ScheduledTask -TaskName 'LuckyGuy-X16-Cuotas'
Enable-ScheduledTask -TaskName 'LuckyGuy-X16-Cuotas'
```

Desde la raíz del proyecto operativo, con Python 3.12 y sin acceder a la red, se puede revisar el plan o el estado agregado.

```powershell
$programa = '.\modelo_europa\v2\paso15\privado\x16\app\capturar.py'
python -I -B $programa plan --root $PWD.Path
python -I -B $programa estado --root $PWD.Path
```

La copia operativa y la base SQLite local se encuentran en el directorio privado de X16. No borrar ni reiniciar esa base. Conserva las versiones del calendario, los créditos reservados y conciliados y los precios de solo agregar. Los estados de recepción se identifican por liga, mercado y mes. Los campos de segundos acumulados se dividen entre el número correspondiente de lecturas válidas para calcular su media. Las filas anteriores al inicio del estudio se cuentan aparte.

### Comprobación y despliegue

En esta carpeta, ejecutar `python -B -m unittest test_captura`. Las pruebas usan una base en memoria y transporte simulado. No necesitan claves. Cubren calendario, cruces, ventanas, cuota compartida, protección de saldos, cambio de mes, reintentos, consenso, cierre y registros inmutables.

Para una instalación nueva, especificar la ruta absoluta de la raíz operativa con `--root` al ejecutar `capturar.py plan`. Se requiere el calendario de jornadas publicado y la variable THE_ODDS_API_KEY en la configuración privada de esa raíz. `instalar.ps1` recibe `-Root` y `-Pythonw` con rutas absolutas. Con `-Interactive` utiliza la cuenta conectada. Sin ese modificador solicita S4U y requiere los permisos correspondientes. Para migrar una instalación interactiva del mismo usuario, ejecutar `arranque.ps1 -Comprobar` y después `arranque.ps1` como administrador. El cambio mantiene el ejecutable, el intervalo y el registro privado. El instalador se niega a sustituir una tarea existente o una versión operativa diferente.

La [licencia del proveedor](https://the-odds-api.com/terms-and-conditions.html) permite conservar datos para análisis y restringe la redistribución de datos originales como producto independiente. En Git solo se incluyen implementación, pruebas y documentación agregada.
