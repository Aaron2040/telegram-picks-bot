[CmdletBinding()]
param([switch]$Ensayo,[switch]$Comprobar,[switch]$Recuperar)
$ErrorActionPreference='Stop'
Set-Location -LiteralPath $PSScriptRoot
$python = Join-Path $env:USERPROFILE '.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe'
$env:PYTHONPATH=Join-Path $PSScriptRoot '.venv\Lib\site-packages'
$env:OPENBLAS_NUM_THREADS='1'
$env:PYTHONDONTWRITEBYTECODE='1'
$env:PYTHONUTF8='1'
$mode = @()
if ($Ensayo) { $mode += '--ensayo' }
if ($Comprobar) { $mode += '--comprobar' }
if ($Recuperar) { $mode += '--recuperar' }
if ($mode.Count -gt 1) { throw 'Elige un solo modo.' }
if (-not (Test-Path -LiteralPath $python)) {
    $python = Join-Path $PSScriptRoot '.venv\Scripts\python.exe'
}
& $python -B -m modelo_europa.v2.paso15.actualizar @mode
$code=$LASTEXITCODE
if (($code -ne 0) -and ($code -ne 5) -and !$Ensayo -and !$Comprobar) {
    & $python -B modelo_europa/v2/paso15/auto/avisos.py
}
exit $code
