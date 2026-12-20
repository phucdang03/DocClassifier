param([Parameter(Mandatory=$true)][string]$Pythonw)
$ErrorActionPreference = 'Stop'
$python = (Resolve-Path -LiteralPath $Pythonw).Path
$homeDir = Join-Path $env:LOCALAPPDATA 'DocClassifier'
$backup = Join-Path $homeDir 'backups'
$scriptPath = Join-Path $homeDir 'operations.py'
New-Item -ItemType Directory -Force -Path $backup | Out-Null
Copy-Item -LiteralPath (Join-Path $PSScriptRoot 'operations.py') -Destination $scriptPath
$principal = New-ScheduledTaskPrincipal -UserId ([Security.Principal.WindowsIdentity]::GetCurrent().Name) -LogonType Interactive -RunLevel Limited
$settings = New-ScheduledTaskSettingsSet -MultipleInstances IgnoreNew -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries
$triggers = @{
    backup = New-ScheduledTaskTrigger -Daily -At '02:15'
    monitor = New-ScheduledTaskTrigger -Once -At (Get-Date).Date.AddHours(2).AddMinutes(17).AddDays(-1) -RepetitionInterval (New-TimeSpan -Minutes 5)
}
foreach ($kind in 'monitor','backup') {
    $name = "DocClassifier-$kind"
    $argsString = '-I "{0}" {1} --root "{2}" --scheduled' -f $scriptPath,$kind,$backup
    $action = New-ScheduledTaskAction -Execute $python -Argument $argsString -WorkingDirectory $homeDir
    Register-ScheduledTask -TaskName $name -Action $action -Trigger $triggers[$kind] -Principal $principal -Settings $settings -Description "DocClassifier local production $kind" -Force
}
