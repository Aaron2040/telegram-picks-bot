[CmdletBinding()]
param([switch]$Instalar)
$ErrorActionPreference = 'Stop'
$name = 'LuckyGuy-Finales-5min'
$root = (Resolve-Path -LiteralPath (Join-Path $PSScriptRoot '..\..\..\..')).Path
if ($Instalar) {
    if (Get-ScheduledTask -TaskName $name -ErrorAction SilentlyContinue) {
        throw 'La tarea ya existe. No se modifica.'
    }
    $account = [Security.Principal.WindowsIdentity]::GetCurrent().Name
    $principal = New-ScheduledTaskPrincipal -UserId $account -LogonType Interactive -RunLevel Limited
    $ps = Join-Path $env:WINDIR 'System32\WindowsPowerShell\v1.0\powershell.exe'
    $argsTask = '-NoProfile -NoLogo -NonInteractive -WindowStyle Hidden -File "' + $PSCommandPath + '"'
    $action = New-ScheduledTaskAction -Execute $ps -Argument $argsTask -WorkingDirectory $root
    $quarter = New-ScheduledTaskTrigger -Once -At (Get-Date).AddMinutes(1) -RepetitionInterval (New-TimeSpan -Minutes 5)
    $login = New-ScheduledTaskTrigger -AtLogOn -User $account
    $settings = New-ScheduledTaskSettingsSet -StartWhenAvailable -MultipleInstances IgnoreNew -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -ExecutionTimeLimit (New-TimeSpan -Minutes 13)
    $desc = 'Actualiza las actas finales de ESPN de las ligas de la Mini App cada 5 minutos.'
    Register-ScheduledTask -TaskName $name -Principal $principal -Settings $settings -Trigger @($quarter, $login) -Action $action -Description $desc | Select-Object TaskName,State
    exit 0
}
Set-Location -LiteralPath $root
$python = Join-Path $env:USERPROFILE '.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe'
if (-not (Test-Path -LiteralPath $python)) { $python = Join-Path $root '.venv\Scripts\python.exe' }
$env:PYTHONPATH = Join-Path $root '.venv\Lib\site-packages'
$env:OPENBLAS_NUM_THREADS = '1'
$env:PYTHONUTF8 = '1'
& $python -B -m modelo_europa.v2.paso15.diario --vigilar
& $python -B -m modelo_europa.v2.paso15.finales_panel
$panelStatus = $LASTEXITCODE
$eight = Join-Path $root 'modelo_europa\v2\paso15\privado\x73c'
if ((Test-Path -LiteralPath (Join-Path $eight 'control_estadistico.json')) -and
    !(Test-Path -LiteralPath (Join-Path $eight 'primeros_ocho\notificado.json'))) {
    & $python -B -m modelo_europa.v2.paso15.x73c.ocho
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
}
if ($panelStatus -eq 0) {
    & (Join-Path $PSScriptRoot 'lectura_panel.ps1')
}
exit $panelStatus
