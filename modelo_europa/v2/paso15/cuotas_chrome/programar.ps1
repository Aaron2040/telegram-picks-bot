# Ejecutar solo en la cuenta que debe tener acceso al archivo privado.
[CmdletBinding()]
param([ValidateSet('instalar','arranque','comprobar','estado','pausar','reanudar','quitar')][string]$Accion='estado')
$ErrorActionPreference = 'Stop'
$name = 'LuckyGuy-CuotasChrome'
$python = Join-Path $PSScriptRoot 'privado\arranque\Scripts\pythonw.exe'
$script = Join-Path $PSScriptRoot 'captura.py'
$id = [Security.Principal.WindowsIdentity]::GetCurrent()
$user = $id.Name

if ($Accion -in @('instalar','arranque','comprobar')) {
    if (!(Test-Path -LiteralPath $python -PathType Leaf) -or !(Test-Path -LiteralPath $script -PathType Leaf)) {
        throw 'Falta el entorno privado de arranque o el capturador.'
    }
    $arguments = '-B "' + $script + '" capturar'
    $action = New-ScheduledTaskAction -Execute $python -Argument $arguments -WorkingDirectory $PSScriptRoot
    $principal = New-ScheduledTaskPrincipal -UserId $user -LogonType S4U -RunLevel Limited
    $boot = New-ScheduledTaskTrigger -AtStartup
    $boot.Delay = 'PT1M'
    $settings = New-ScheduledTaskSettingsSet -StartWhenAvailable -RunOnlyIfNetworkAvailable -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -MultipleInstances IgnoreNew -ExecutionTimeLimit (New-TimeSpan -Minutes 12) -Hidden
}

switch ($Accion) {
    'instalar' {
        if (Get-ScheduledTask -TaskName $name -ErrorAction SilentlyContinue) {
            throw 'Ya existe la tarea. No se ha sustituido.'
        }
        # Horarios UTC. El comando verifica la ventana real y la frecuencia en cada arranque.
        $utc = [DateTime]::UtcNow.Date
        $triggers = @(
            New-ScheduledTaskTrigger -Daily -At ($utc.AddHours(3).AddMinutes(15).ToLocalTime())
            New-ScheduledTaskTrigger -Weekly -DaysOfWeek Tuesday -At ($utc.AddHours(14).AddMinutes(15).ToLocalTime())
            New-ScheduledTaskTrigger -Weekly -DaysOfWeek Friday -At ($utc.AddHours(18).AddMinutes(15).ToLocalTime())
            $boot
        )
        Register-ScheduledTask -TaskName $name -Action $action -Principal $principal -Trigger $triggers -Settings $settings -Description 'Cuotas publicas de investigacion en Chrome. Registro independiente.' | Out-Null
    }
    {$_ -in @('arranque','comprobar')} {
        $task = Get-ScheduledTask -TaskName $name -TaskPath '\'
        $oldPython = Join-Path $PSScriptRoot 'privado\venv\Scripts\pythonw.exe'
        if ($task.Principal.UserId -notin @($user,$id.User.Value,$env:USERNAME) -or
            $task.Principal.RunLevel -ne 'Limited' -or $task.Actions.Count -ne 1 -or
            $task.Actions[0].Execute -notin @($oldPython,$python) -or
            $task.Actions[0].Arguments -ne $arguments -or $task.Actions[0].WorkingDirectory -ne $PSScriptRoot) {
            throw 'La tarea existente no corresponde a este capturador o a esta cuenta.'
        }
        $timers = @($task.Triggers | Where-Object {
            $_.Enabled -and $_.CimClass.CimClassName -in @('MSFT_TaskDailyTrigger','MSFT_TaskWeeklyTrigger')
        })
        if ($timers.Count -ne 3 -or $task.Triggers.Count -ne 4 -or !$task.Settings.Enabled) {
            throw 'Los disparadores o el estado de la tarea cambiaron.'
        }
        if ($Accion -eq 'comprobar') { Write-Output 'Configuracion de origen comprobada'; return }
        Set-ScheduledTask -TaskName $name -TaskPath '\' -Principal $principal -Trigger ($timers + @($boot)) -Settings $settings -Action $action | Out-Null
    }
    'pausar' { Disable-ScheduledTask -TaskName $name | Out-Null }
    'reanudar' { Enable-ScheduledTask -TaskName $name | Out-Null }
    'quitar' { Unregister-ScheduledTask -TaskName $name -Confirm:$false; return }
}
Get-ScheduledTask -TaskName $name | Select-Object TaskName,State
Get-ScheduledTaskInfo -TaskName $name | Select-Object LastRunTime,LastTaskResult,NextRunTime | Format-List
