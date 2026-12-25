[CmdletBinding()]
param([switch]$AlIniciarSesion)
$ErrorActionPreference='Stop'
$taskName='LuckyGuy-V2-6h'
$folder=Resolve-Path -LiteralPath (Join-Path $PSScriptRoot '..\..\..\..')
$file=(Resolve-Path -LiteralPath (Join-Path $folder 'Actualizar-V2.ps1')).Path
$account=[Security.Principal.WindowsIdentity]::GetCurrent().Name
$ps=Join-Path $env:WINDIR 'System32\WindowsPowerShell\v1.0\powershell.exe'
$arguments='-NoLogo -NoProfile -NonInteractive -WindowStyle Hidden -File "'+$file+'"'
if ($AlIniciarSesion) { $arguments+=' -Recuperar' }
$action=New-ScheduledTaskAction -Execute $ps -Argument $arguments -WorkingDirectory $folder.Path
$settings=New-ScheduledTaskSettingsSet -StartWhenAvailable -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -MultipleInstances IgnoreNew -ExecutionTimeLimit (New-TimeSpan -Hours 2)
$time=(Get-Date).Date.AddHours(6*([math]::Floor((Get-Date).Hour/6)+1))
$daily=New-ScheduledTaskTrigger -Once -At $time -RepetitionInterval (New-TimeSpan -Hours 6)
$kind=if($AlIniciarSesion){'Interactive'}else{'S4U'}
$principal=New-ScheduledTaskPrincipal -UserId $account -LogonType $kind -RunLevel Limited
$triggers=@($daily)
if ($AlIniciarSesion) {
    $triggers+=New-ScheduledTaskTrigger -AtLogOn -User $account
}
$desc='LuckyGuy. V2 y R1 cada seis horas. Recupera inicios omitidos. Solo datos prepartido.'
if (Get-ScheduledTask -TaskName $taskName -ErrorAction SilentlyContinue) { throw 'La tarea ya existe. No se modifica.' }
Register-ScheduledTask -TaskName $taskName -Trigger $triggers -Principal $principal -Settings $settings -Action $action -Description $desc | Select-Object TaskName,State
