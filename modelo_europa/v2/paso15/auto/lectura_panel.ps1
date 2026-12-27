# Lectura de la entrega privada desde la sesion de escritorio de la misma cuenta.
# La tarea S4U publica desde un temporal de Windows con permisos de sesion.
$ErrorActionPreference = 'Stop'
$owner = [Security.Principal.WindowsIdentity]::GetCurrent().User
$root = (Resolve-Path -LiteralPath (Join-Path $PSScriptRoot '..\..\..\..')).Path
$profile = [Environment]::GetFolderPath('UserProfile')
if (!$profile -or !$root.StartsWith($profile + '\', [StringComparison]::OrdinalIgnoreCase)) {
    throw 'El proyecto no pertenece al perfil de la tarea.'
}
$dir = Get-Item -LiteralPath $PSScriptRoot
foreach ($part in @('..','privado','jornadas')) {
    $dir = Get-Item -LiteralPath (Join-Path $dir.FullName $part)
    if ($dir.Attributes -band [IO.FileAttributes]::ReparsePoint) { throw 'Ruta indirecta.' }
}
$lot = Get-ChildItem -LiteralPath $dir.FullName -Directory |
    Where-Object { $_.Name -match '^\d{4}-\d\d-\d\dT\d{12}Z-[a-f0-9]{32}$' } |
    Sort-Object Name -Descending | Select-Object -First 1
if (!$lot) { return }
function Grant-PanelRead($target, $rights) {
    if ($target.Attributes -band [IO.FileAttributes]::ReparsePoint) { throw 'No se permiten enlaces.' }
    $access = $target.GetAccessControl([Security.AccessControl.AccessControlSections]::Access)
    $rules = $access.GetAccessRules($true, $true, [Security.Principal.SecurityIdentifier])
    foreach ($rule in $rules) {
        if ($rule.IdentityReference -eq $owner -and $rule.AccessControlType -eq 'Allow' -and
            ($rule.FileSystemRights -band $rights) -eq $rights) { return }
    }
    $allow = [Security.AccessControl.FileSystemAccessRule]::new($owner, $rights, 'Allow')
    $access.AddAccessRule($allow)
    $target.SetAccessControl($access)
}
# Sin herencia y sin cambios en propietarios, otros usuarios, contenidos o secretos.
Grant-PanelRead $lot ([Security.AccessControl.FileSystemRights]::ReadAndExecute)
foreach ($name in @('actualizacion.json','temporada_2627.json','v2.json','internacional.json',
                     'eventos.jsonl','calendario.json','finales.json','excluidos.json','reporte.json')) {
    $file = Join-Path $lot.FullName $name
    if (Test-Path -LiteralPath $file -PathType Leaf) {
        Grant-PanelRead (Get-Item -LiteralPath $file) ([Security.AccessControl.FileSystemRights]::Read)
    }
}
