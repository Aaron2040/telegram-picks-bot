[CmdletBinding()]
param([switch]$Instalar, [switch]$Ensayo)
$ErrorActionPreference = 'Stop'
$name = 'LuckyGuy-Sellados'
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
    $start = (Get-Date).Date.AddHours((Get-Date).Hour).AddMinutes(20)
    if ($start -le (Get-Date)) { $start = $start.AddHours(1) }
    $hourly = New-ScheduledTaskTrigger -Once -At $start -RepetitionInterval (New-TimeSpan -Hours 1)
    $login = New-ScheduledTaskTrigger -AtLogOn -User $account
    $settings = New-ScheduledTaskSettingsSet -StartWhenAvailable -MultipleInstances IgnoreNew -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -ExecutionTimeLimit (New-TimeSpan -Minutes 35) -RestartCount 1 -RestartInterval (New-TimeSpan -Minutes 10)
    $desc = 'Revisa finales cada hora y al iniciar sesion. Publica solo cambios de SELLADOS.md en x5-especialistas.'
    Register-ScheduledTask -TaskName $name -Principal $principal -Settings $settings -Trigger @($hourly, $login) -Action $action -Description $desc | Select-Object TaskName,State
    exit 0
}
Set-Location -LiteralPath $root
$python = Join-Path $env:USERPROFILE '.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe'
if (-not (Test-Path -LiteralPath $python)) { $python = Join-Path $root '.venv\Scripts\python.exe' }
$env:PYTHONPATH = Join-Path $root '.venv\Lib\site-packages'
$env:OPENBLAS_NUM_THREADS = '1'
$env:PYTHONUTF8 = '1'
$env:PATH = (Join-Path $env:ProgramFiles 'Git\cmd') + ';' + $env:PATH
$mode = @()
if ($Ensayo) { $mode += '--ensayo' }
& $python -B -m modelo_europa.v2.paso15.publicar_sellados @mode
$previous = $LASTEXITCODE
$reservation = Join-Path $root 'modelo_europa\v2\paso15\privado\x73c\reserva.json'
if (Test-Path -LiteralPath $reservation) {
    $lib = Join-Path $root 'modelo_europa\v2\paso15\privado\control-x73\lib'
    $env:PYTHONPATH = $lib + ';' + $env:PYTHONPATH
    & $python -B -m modelo_europa.v2.paso15.x73c.seguimiento @mode
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
}
if (!$Ensayo) {
    & $python -B -m modelo_europa.v2.paso15.resumen_sellados
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
}
exit $previous
