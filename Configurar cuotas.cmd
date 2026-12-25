@echo off
setlocal
cd /d "%~dp0"
set "PYTHONUTF8=1"
set "PYTHONDONTWRITEBYTECODE=1"
set "RUNTIME=%USERPROFILE%\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe"
if not exist "%RUNTIME%" set "RUNTIME=%~dp0.venv\Scripts\python.exe"
"%RUNTIME%" -m tools.cuotas
pause
