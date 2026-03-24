# HEARTBEAT.md - 定期任务配置

# 龙虾每日学习+优化任务 V4（智能版）
# 每天早上 10:00 自动执行学习并发现优化机会
- 任务：每日学习+优化 V4
- 时间：每天 10:00
- 命令：powershell -File "D:\self-improvement\daily-study-with-optimization.ps1" -Module all
- 状态：已启用
- 版本：V4（学习+自动优化发现版）

# 任务说明：
# - 学习新知识：从配置的源获取最新内容
# - 智能分析：使用模式匹配发现可优化点
# - 优化发现：按优先级分类（高/中/低）
# - 自动建议：为每个优化机会生成具体建议
# - 核心特性：
#   - 内容去重（SHA256 哈希）
#   - 智能模式识别
#   - 优先级分类
#   - 可执行建议生成
#   - 优化日志追踪
# - 输出：
#   - daily-study-log.md（学习日志）
#   - optimization-opportunities.md（优化机会）
#   - optimization-log.md（优化历史）

---

# 系统健康检查（每天 12:00）
- 任务：系统健康检查
- 时间：每天 12:00
- 命令：powershell -File "D:\self-improvement\system-health-check.ps1"
- 状态：已配置

# 任务说明：
# - 内存使用率检查
# - 磁盘空间检查
# - 进程分析
# - CPU 使用率检查

---

# 其他定期任务

## 每周任务

### 系统清理（每周日 3:00）
- 任务：C盘清理
- 时间：每周日 凌晨 3:00
- 命令：D:\scripts\cleanup-disk.ps1
- 状态：已配置

### 性能分析（每周日 4:00）
- 任务：性能分析
- 时间：每周日 凌晨 4:00
- 命令：powershell -File "D:\self-improvement\performance-analysis.ps1"
- 状态：已配置

---

## 每月任务

### 安全审计（每月 1 号）
- 任务：安全审计
- 时间：每月 1 号 00:00
- 命令：powershell -File "D:\self-improvement\security-audit.ps1"
- 状态：已配置

### 知识整理（每月 15 号）
- 任务：知识整理
- 时间：每月 15 号 00:00
- 命令：powershell -File "D:\self-improvement\knowledge-organize.ps1"
- 状态：已配置
