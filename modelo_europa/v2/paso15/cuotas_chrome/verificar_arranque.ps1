# Comprobacion de solo lectura de la tarea instalada en Windows.
$ErrorActionPreference = 'Stop'
$t = Get-ScheduledTask -TaskName 'LuckyGuy-CuotasChrome' -TaskPath '\'
$id = [Security.Principal.WindowsIdentity]::GetCurrent()
if ($t.Principal.LogonType -ne 'S4U' -or $t.Principal.RunLevel -ne 'Limited' -or
    $t.Principal.UserId -notin @($id.Name,$id.User.Value,$env:USERNAME)) {
    throw 'La tarea no tiene inicio no interactivo S4U con la cuenta propietaria y permisos limitados.'
}
$triggers = @($t.Triggers | Where-Object Enabled)
$types = @($triggers | ForEach-Object {$_.CimClass.CimClassName} | Sort-Object)
if (($types -join ',') -ne 'MSFT_TaskBootTrigger,MSFT_TaskDailyTrigger,MSFT_TaskWeeklyTrigger,MSFT_TaskWeeklyTrigger') {
    throw 'Falta el arranque o se modificaron los horarios.'
}
$boot = $triggers | Where-Object {$_.CimClass.CimClassName -eq 'MSFT_TaskBootTrigger'}
if (!$t.Settings.Hidden -or !$t.Settings.StartWhenAvailable -or !$t.Settings.RunOnlyIfNetworkAvailable -or
    $t.Settings.MultipleInstances -ne 'IgnoreNew' -or !$t.Settings.Enabled -or !$boot.Delay) {
    throw 'Configuracion incompleta de red, espera o segundo plano.'
}
$python = Join-Path $PSScriptRoot 'privado\arranque\Scripts\pythonw.exe'
$script = Join-Path $PSScriptRoot 'captura.py'
if ($t.Actions.Count -ne 1 -or $t.Actions[0].Execute -ne $python -or
    $t.Actions[0].Arguments -ne ('-B "' + $script + '" capturar') -or
    $t.Actions[0].WorkingDirectory -ne $PSScriptRoot -or
    !(Test-Path -LiteralPath $python -PathType Leaf) -or !(Test-Path -LiteralPath $script -PathType Leaf)) {
    throw 'La accion no corresponde al capturador sin consola.'
}
Write-Output "OK: S4U limitado, arranque $($boot.Delay), tres horarios y espera de red, pythonw sin consola."
