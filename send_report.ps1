# 发送分析报告到Telegram
$reportContent = Get-Content "C:\Users\Administrator\.openclaw\workspace\claude_trading_agent_analysis.md" -Raw
$message = "📊 Claude交易代理架构分析报告（完整版）`n`n" + $reportContent

# 使用OpenClaw的message工具发送
& openclaw message send --channel telegram --target 8752127459 --message $message

# 执行完成后删除定时任务
schtasks /delete /tn "OpenClaw发送分析报告" /f
