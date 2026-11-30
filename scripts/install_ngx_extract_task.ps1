# Registers (or replaces) the Task Scheduler task for the hands-free NGX data extract.
# Run once on Yinka's computer, in PowerShell:
#   powershell -ExecutionPolicy Bypass -File C:\Users\odbal\second-brain\scripts\install_ngx_extract_task.ps1
# Remove it again with:  Unregister-ScheduledTask -TaskName 'MSRe NGX Data Extract'
$cmd  = Join-Path $PSScriptRoot 'run_ngx_extract.cmd'
$name = 'MSRe NGX Data Extract'
$action  = New-ScheduledTaskAction -Execute 'cmd.exe' -Argument "/c `"$cmd`""
$trigger = New-ScheduledTaskTrigger -Weekly -DaysOfWeek Monday,Tuesday,Wednesday,Thursday,Friday -At 17:00
$trigger.Repetition = (New-ScheduledTaskTrigger -Once -At 17:00 -RepetitionInterval (New-TimeSpan -Minutes 10) `
                       -RepetitionDuration (New-TimeSpan -Hours 4 -Minutes 30)).Repetition
# 16:55: wakes a sleeping computer a few minutes early (the script exits at once before 17:00),
# so Wi-Fi and the desktop are back by the 17:00 run. Every start of this task can wake the PC.
$wake = New-ScheduledTaskTrigger -Weekly -DaysOfWeek Monday,Tuesday,Wednesday,Thursday,Friday -At 16:55
$trigger = @($trigger, $wake)
$settings = New-ScheduledTaskSettingsSet -StartWhenAvailable -WakeToRun -MultipleInstances IgnoreNew `
            -ExecutionTimeLimit (New-TimeSpan -Minutes 20) -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries
# Runs in Yinka's own signed-in session: Chrome needs a desktop to draw on.
$principal = New-ScheduledTaskPrincipal -UserId "$env:USERDOMAIN\$env:USERNAME" -LogonType Interactive -RunLevel Limited
Register-ScheduledTask -TaskName $name -Action $action -Trigger $trigger -Settings $settings -Principal $principal -Force |
    Select-Object TaskName, State
(Get-ScheduledTaskInfo -TaskName $name).NextRunTime
