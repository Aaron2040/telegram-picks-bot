# Registro independiente. Ejecutar con la cuenta propietaria del proyecto.
[CmdletBinding()]
param(
    [Parameter(Mandatory=$true)][string]$Root,
    [Parameter(Mandatory=$true)][string]$Pythonw,
    [switch]$Interactive
)
$ErrorActionPreference = 'Stop'
$name = 'LuckyGuy-X16-Cuotas'
if (Get-ScheduledTask -TaskName $name -ErrorAction SilentlyContinue) {
    throw 'Ya existe la tarea X16. No se ha sobrescrito.'
}
$Root = (Resolve-Path -LiteralPath $Root).Path
$Pythonw = (Resolve-Path -LiteralPath $Pythonw).Path
if ((Split-Path $Pythonw -Leaf) -ne 'pythonw.exe') { throw 'Se necesita pythonw.exe' }
if (!(Test-Path -LiteralPath (Join-Path $Root '.env') -PathType Leaf)) { throw 'Falta la configuracion local' }
$base = Join-Path $Root 'modelo_europa\v2\paso15\privado\x16'
if (!(Test-Path -LiteralPath $base -PathType Container)) { throw 'Inicializa y verifica primero el registro local' }
$app = Join-Path $base 'app'
if (!(Test-Path -LiteralPath $app)) {
    New-Item -ItemType Directory -Path $app -ErrorAction Stop | Out-Null
}
foreach ($file in @('capturar.py','plan.py','proveedor.py')) {
    $src = Join-Path $PSScriptRoot $file
    $dst = Join-Path $app $file
    if (Test-Path -LiteralPath $dst) {
        if ((Get-FileHash -LiteralPath $src).Hash -ne (Get-FileHash -LiteralPath $dst).Hash) {
            throw 'Ya existe otra version de X16'
        }
    } else { Copy-Item -LiteralPath $src -Destination $dst -ErrorAction Stop }
}
$scriptPath = Join-Path $app 'capturar.py'
$arguments = '-I -B "' + $scriptPath + '" turno --root "' + $Root + '"'
$action = New-ScheduledTaskAction -Execute $Pythonw -Argument $arguments -WorkingDirectory $app
$trigger = New-ScheduledTaskTrigger -Once -At (Get-Date).AddMinutes(1) -RepetitionInterval (New-TimeSpan -Minutes 1)
$triggers = @($trigger)
if (!$Interactive) {
    $boot = New-ScheduledTaskTrigger -AtStartup
    $boot.Delay = 'PT30S'
    $triggers += $boot
}
$mode = if ($Interactive) { 'Interactive' } else { 'S4U' }
$principal = New-ScheduledTaskPrincipal -UserId ([Security.Principal.WindowsIdentity]::GetCurrent().Name) -LogonType $mode -RunLevel Limited
$settings = New-ScheduledTaskSettingsSet -MultipleInstances IgnoreNew -StartWhenAvailable -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -ExecutionTimeLimit (New-TimeSpan -Minutes 3)
Register-ScheduledTask -TaskName $name -Action $action -Trigger $triggers -Principal $principal -Settings $settings -Description 'X16. Cuotas previas y cierre observado. Sin apuestas. Presupuesto gratuito.' | Select-Object TaskName,State
