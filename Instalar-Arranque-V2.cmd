@echo off
setlocal
echo Configurar LuckyGuy V2 en el arranque de Windows
echo.
echo Ejecuta este archivo desde tu cuenta habitual.
echo Windows pedira autorizacion de un administrador y el Programador
echo solicitara la contrasena de tu cuenta habitual, no el PIN de Windows Hello.
echo La actualizacion seguira usando permisos limitados.
echo.
"%SystemRoot%\System32\WindowsPowerShell\v1.0\powershell.exe" -NoProfile -File "%~dp0Instalar-Arranque-V2.ps1"
if errorlevel 1 echo No se pudo confirmar el inicio sin sesion. Comprueba la tarea en el Programador.
pause
