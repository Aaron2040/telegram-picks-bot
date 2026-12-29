# Cambia solo el inicio de X16. No instala software ni lee la clave de la API.
[CmdletBinding()]
param([switch]$Comprobar)
$ErrorActionPreference = 'Stop'
$name = 'LuckyGuy-X16-Cuotas'
$task = Get-ScheduledTask -TaskName $name -TaskPath '\'
$id = [Security.Principal.WindowsIdentity]::GetCurrent()
if ($task.Principal.UserId -notin @($id.Name, $id.User.Value, $env:USERNAME)) {
    throw 'La tarea debe pertenecer a la misma cuenta de Windows.'
}
if ($task.Principal.RunLevel -ne 'Limited' -or $task.Actions.Count -ne 1 -or
    (Split-Path -Leaf $task.Actions[0].Execute) -ne 'pythonw.exe' -or
    $task.Actions[0].Arguments -notlike '*\privado\x16\app\capturar.py" turno --root "*' -or
    !(Test-Path -LiteralPath $task.Actions[0].Execute -PathType Leaf) -or
    !(Test-Path -LiteralPath (Join-Path $task.Actions[0].WorkingDirectory 'capturar.py') -PathType Leaf)) {
    throw 'No se reconoce la accion limitada de X16.'
}
$timer = @($task.Triggers | Where-Object { $_.CimClass.CimClassName -eq 'MSFT_TaskTimeTrigger' })
if ($timer.Count -ne 1 -or $timer[0].Repetition.Interval -ne 'PT1M' -or
    !$timer[0].Enabled -or !$task.Settings.StartWhenAvailable -or
    $task.Settings.MultipleInstances -ne 'IgnoreNew' -or !$task.Settings.Enabled) {
    throw 'La configuracion de X16 no coincide con el protocolo.'
}
$boot = New-ScheduledTaskTrigger -AtStartup
$boot.Delay = 'PT30S'
$principal = New-ScheduledTaskPrincipal -UserId $id.Name -LogonType S4U -RunLevel Limited
if ($Comprobar) { Write-Output 'Configuracion comprobada'; return }
if (!([Security.Principal.WindowsPrincipal]$id).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) {
    throw 'Ejecutar como administrador desde la cuenta propietaria.'
}
Set-ScheduledTask -TaskName $name -TaskPath '\' -Principal $principal -Trigger @($timer[0],$boot) | Out-Null
