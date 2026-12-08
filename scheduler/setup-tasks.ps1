# Registers the Windows scheduled tasks for scheduler/tv.py (run once in PowerShell, as yourself):
#   "Framely watch"   at logon, all the time: Framely comes to the front whenever the TV comes on
#   "Framely morning" every day at the time given (default 06:45), waking the computer if needed
#
#   powershell -ExecutionPolicy Bypass -File scheduler\setup-tasks.ps1 [-Morning 06:45] [-Remove]
param([string]$Morning = '06:45', [switch]$Remove)

$here = Split-Path -Parent $MyInvocation.MyCommand.Path
$script = Join-Path $here 'tv.py'
$names = 'Framely watch', 'Framely morning'

foreach ($n in $names) {
    if (Get-ScheduledTask -TaskName $n -ErrorAction SilentlyContinue) {
        Stop-ScheduledTask -TaskName $n -ErrorAction SilentlyContinue
        Unregister-ScheduledTask -TaskName $n -Confirm:$false
    }
}
if ($Remove) { Write-Output 'Removed.'; return }

$pythonw = (Get-Command pythonw -ErrorAction Stop).Source
$settings = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -StartWhenAvailable `
    -ExecutionTimeLimit ([TimeSpan]::Zero)

$watchAction = New-ScheduledTaskAction -Execute $pythonw -Argument "`"$script`" watch" -WorkingDirectory $here
Register-ScheduledTask -TaskName 'Framely watch' -Action $watchAction -Trigger (New-ScheduledTaskTrigger -AtLogOn -User $env:USERNAME) `
    -Settings $settings -Description 'Opens Framely whenever the TV comes on' | Out-Null

$wakeSettings = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -StartWhenAvailable -WakeToRun
$dailyAction = New-ScheduledTaskAction -Execute $pythonw -Argument "`"$script`" morning" -WorkingDirectory $here
Register-ScheduledTask -TaskName 'Framely morning' -Action $dailyAction -Trigger (New-ScheduledTaskTrigger -Daily -At $Morning) `
    -Settings $wakeSettings -Description 'Turns the TV on in the morning' | Out-Null

Start-ScheduledTask -TaskName 'Framely watch'
Write-Output "Registered: Framely watch (running), Framely morning (daily at $Morning)."
