[CmdletBinding()]
param([switch]$Comprobar)
$ErrorActionPreference = 'Stop'
$name='LuckyGuy-V2-6h'
$owner=[System.Security.Principal.WindowsIdentity]::GetCurrent()
$existing=Get-ScheduledTask -TaskName $name -TaskPath '\'
$path=(Resolve-Path -LiteralPath (Join-Path $PSScriptRoot 'Actualizar-V2.ps1')).Path
if($existing.Actions.Count -ne 1 -or !$existing.Actions[0].Arguments.Contains('"' + $path + '" -Recuperar')){throw 'La accion registrada no es la prevista.'}
if($existing.State -eq 'Running'){throw 'Espera a que termine la actualizacion.'}
[xml]$xml=Export-ScheduledTask -TaskName $name -TaskPath '\'
$principal=$xml.Task.Principals.Principal
if($principal.UserId -ne $owner.User.Value){throw 'Ejecuta el instalador desde la cuenta que usa la Mini App.'}
if($principal.LogonType -eq 'Password' -and $xml.Task.Triggers.BootTrigger){Write-Output 'El arranque ya esta configurado.';return}
if($principal.LogonType -ne 'InteractiveToken' -or $existing.Principal.RunLevel -ne 'Limited'){throw 'Principal inesperado. Se conserva la tarea actual.'}
if($xml.Task.Triggers.TimeTrigger.Repetition.Interval -ne 'PT6H'){throw 'No se reconoce la programacion de seis horas.'}
$principal.LogonType='Password'
$triggers=$xml.Task.Triggers
$old=$triggers.LogonTrigger
if ($null -eq $old) { throw 'No hay disparador de sesion para sustituir.' }
$boot=$xml.CreateElement('BootTrigger',$xml.DocumentElement.NamespaceURI)
$delay=$xml.CreateElement('Delay',$xml.DocumentElement.NamespaceURI)
$delay.InnerText='PT2M'
[void]$boot.AppendChild($delay)
[void]$triggers.ReplaceChild($boot,$old)
$xml.Task.Settings.StartWhenAvailable='true'
$xml.Task.RegistrationInfo.Description='LuckyGuy V2 y R1. Recupera turnos pendientes al arrancar y actualiza cada seis horas.'
# Valida la definicion con la API de Windows sin escribir ni leer claves.
$service=New-Object -ComObject 'Schedule.Service'
$service.Connect()
$def=$service.NewTask(0)
$def.XmlText=$xml.OuterXml
if($def.Principal.LogonType -ne 1 -or $def.Principal.RunLevel -ne 0 -or $def.Triggers.Count -ne 2){throw 'La definicion no es valida.'}
if($Comprobar){Write-Output 'XML verificado. Inicio + 2 minutos, PT6H, cuenta habitual limitada, sin guardar cambios.';return}
$dir=Join-Path $env:LOCALAPPDATA 'LuckyGuy'
[void](New-Item -Path $dir -ItemType Directory -Force)
$file=Join-Path $dir ('V2-'+[guid]::NewGuid().ToString('N')+'.xml')
$xml.Save($file)
try {
    # Solo el ejecutable de Windows recibe la elevacion y pide la clave en su consola.
    # La cuenta de ejecucion sigue siendo la del propietario, con privilegios limitados.
    $argsTask='/Create /TN "'+$name+'" /XML "'+$file+'" /RU "'+$owner.Name+'" /RP * /F'
    $change=Start-Process -FilePath "$env:WINDIR\System32\schtasks.exe" -ArgumentList $argsTask -Verb RunAs -PassThru -Wait
    if($change.ExitCode -ne 0){throw ("Windows no registro la tarea de arranque. Codigo {0}. Verifica la elevacion y la clave de cuenta de Windows." -f $change.ExitCode)}
    $after=Get-ScheduledTask -TaskName $name -TaskPath '\'
    if($after.Principal.LogonType -ne 'Password' -or $after.Principal.RunLevel -ne 'Limited' -or
       !($after.Triggers | Where-Object {$_.CimClass.CimClassName -eq 'MSFT_TaskBootTrigger'}) -or
       !($after.Triggers | Where-Object {$_.Repetition.Interval -eq 'PT6H'})){throw 'Verifica la tarea en el Programador.'}
    Write-Output 'Arranque confirmado. La actualizacion usa la cuenta habitual y conserva el intervalo de seis horas.'
} finally {
    Remove-Item -LiteralPath $file -Force -ErrorAction SilentlyContinue
}
