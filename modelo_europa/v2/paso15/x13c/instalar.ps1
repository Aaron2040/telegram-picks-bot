[CmdletBinding()]
param([Parameter(Mandatory=$true)][string]$Origen,[Parameter(Mandatory=$true)][string]$Pythonw)
$ErrorActionPreference = 'Stop'
$nombre = 'LuckyGuy-X13-C1'
$raiz = (Resolve-Path -LiteralPath (Join-Path $PSScriptRoot '..\..\..\..')).Path
$datos = (Resolve-Path -LiteralPath $Origen).Path
$exe = (Resolve-Path -LiteralPath $Pythonw).Path
if ((Split-Path $exe -Leaf) -ne 'pythonw.exe' -or $raiz -eq $datos) { throw 'Entorno incorrecto' }
if ((git -C $raiz branch --show-current) -ne 'x13-datos') { throw 'Usar la copia aislada de x13-datos' }
if (!(Test-Path -LiteralPath (Join-Path $raiz 'modelo_europa\v2\paso15\x13\privado\x13c\reserva.json'))) { throw 'Sin reserva' }
if (Get-ScheduledTask -TaskName $nombre -ErrorAction SilentlyContinue) { throw 'La tarea ya existe' }
$cuenta = [Security.Principal.WindowsIdentity]::GetCurrent().Name
$principal = New-ScheduledTaskPrincipal -UserId $cuenta -LogonType Interactive -RunLevel Limited
$argumentos = '-I -B "' + (Join-Path $PSScriptRoot 'tarea.py') + '" "' + $datos + '"'
$accion = New-ScheduledTaskAction -Execute $exe -Argument $argumentos -WorkingDirectory $raiz
$turno = New-ScheduledTaskTrigger -Once -At (Get-Date).AddMinutes(2) -RepetitionInterval (New-TimeSpan -Minutes 30)
$sesion = New-ScheduledTaskTrigger -AtLogOn -User $cuenta
$opciones = New-ScheduledTaskSettingsSet -StartWhenAvailable -MultipleInstances IgnoreNew -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -ExecutionTimeLimit (New-TimeSpan -Minutes 12) -RestartCount 1 -RestartInterval (New-TimeSpan -Minutes 5)
Register-ScheduledTask -TaskName $nombre -Principal $principal -Settings $opciones -Action $accion -Trigger @($turno,$sesion) -Description 'X13-C1 en papel. Cerrar nuevas emisiones tras 300 pares con V2. Solo registros locales.' | Select-Object TaskName,State
