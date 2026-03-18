$scriptPath = "C:\Users\long\.openclaw\.trae\skills\openclaw-tdx\select_and_analyze.py"
$pythonPath = (Get-Command python).Source
$taskName = "OpenClaw_StockSelection"
$description = "每个交易日14:30执行全市场选股"

# 删除已存在的任务
Unregister-ScheduledTask -TaskName $taskName -Confirm:$false -ErrorAction SilentlyContinue

# 创建任务动作
$action = New-ScheduledTaskAction -Execute $pythonPath -Argument $scriptPath

# 创建触发器：每天14:30
$trigger = New-ScheduledTaskTrigger -Daily -At "14:30"

# 创建任务设置
$settings = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -StartWhenAvailable

# 创建任务主体（当前用户）
$principal = New-ScheduledTaskPrincipal -UserId $env:USERNAME -LogonType Interactive -RunLevel Limited

# 注册任务
Register-ScheduledTask -TaskName $taskName -Action $action -Trigger $trigger -Settings $settings -Principal $principal -Description $description

Write-Host "定时任务已创建：$taskName" -ForegroundColor Green
Write-Host "执行时间：每天 14:30" -ForegroundColor Cyan
Write-Host "执行脚本：$scriptPath" -ForegroundColor Cyan
