# Errors

自动记录的错误和问题，用于分析和修复。

---

## [ERR-20260319-001] 进修系统 V1 访问成功率低

**Logged**: 2026-03-19T10:21:00Z
**Priority**: high
**Status**: resolved
**Area**: infra

### Summary
进修系统 V1 访问成功率仅 44% (4/9)，主要是地区限制和访问策略问题

### Error
```
信息源访问失败统计：
- Anthropic 官方文档：地区限制，访问失败
- OpenAI 官方文档：Cloudflare 防护，访问失败
- GitHub Advisory：需要认证，未配置权限
- 其他信息源：部分访问成功
```

### Context
- Command: powershell -File "D:\self-improvement\daily-self-study.ps1"
- Total sources: 9
- Success: 4 (44%)
- Failed: 5 (56%)
- Time: 2026-03-19 10:21

### Suggested Fix
✅ 已解决 - 升级到 V2 系统：
1. 配置备选信息源（7 → 23 个）
2. 添加 RSS Feed 订阅支持
3. 实现错误重试机制（3 次）
4. 配置浏览器访问
5. 实施内容去重机制

V2 系统成功率：71% (5/7)，提升 +27%

### Metadata
- Reproducible: yes
- Related Files:
  - D:\self-improvement\daily-self-study.ps1
  - D:\self-improvement\daily-self-study-v2.ps1
  - D:\self-improvement\daily-study-sources-v2.json
- See Also: LRN-20260319-001

### Resolution
- **Resolved**: 2026-03-19T11:07:00Z
- **Notes**: 升级到 V2 系统，配置备选源和 RSS，成功率从 44% 提升到 71%

---

## [ERR-20260319-002] PowerShell 编码问题导致输出异常

**Logged**: 2026-03-19T11:07:00Z
**Priority**: medium
**Status**: pending
**Area**: config

### Summary
PowerShell 脚本执行时存在编码问题，中文字符显示异常

### Error
```
输出中存在乱码或字符编码不正确的问题
```

### Context
- Command: powershell -File "D:\self-improvement\daily-self-study-v2.ps1"
- Issue: 中文字符输出异常
- Time: 2026-03-19 11:07

### Suggested Fix
1. 统一使用 UTF-8 with BOM 编码保存脚本
2. 在脚本开头添加编码设置：
   ```powershell
   [Console]::OutputEncoding = [System.Text.Encoding]::UTF8
   $OutputEncoding = [System.Text.Encoding]::UTF8
   ```
3. 使用 `-Encoding UTF8` 参数写入文件
4. 测试所有脚本的中文字符输出

### Metadata
- Reproducible: yes
- Related Files: D:\self-improvement\daily-self-study-v2.ps1
- See Also: LRN-20260319-002

---

## [ERR-20260319-003] Docker 清理失败（Docker Desktop 未运行）

**Logged**: 2026-03-19T10:36:00Z
**Priority**: low
**Status**: pending
**Area**: infra

### Summary
尝试清理 Docker 时失败，因为 Docker Desktop 未运行

### Error
```
无法连接到 Docker 守护进程
Docker Desktop 未运行
```

### Context
- Command: docker system prune -a
- Issue: Docker daemon not running
- Expected: 清理未使用的 Docker 资源
- Time: 2026-03-19 12:40

### Suggested Fix
1. 检查 Docker Desktop 状态：`docker info`
2. 启动 Docker Desktop（如需要）
3. 添加检查逻辑：先检查 Docker 是否运行
4. 自动启动 Docker Desktop（或跳过清理）

### Metadata
- Reproducible: yes
- Related Files: D:\scripts\cleanup-disk.ps1

---

## [ERR-20260319-004] Brave Search API Key 未配置

**Logged**: 2026-03-19T11:07:00Z
**Priority**: medium
**Status**: pending
**Area**: config

### Summary
进修系统 V2 需要配置 Brave Search API Key 才能完整使用

### Error
```
Brave Search API Key 未配置，部分搜索功能受限
```

### Context
- System: 龙虾进修系统 V2
- Issue: 缺少 API Key
- Impact: 部分搜索功能无法使用
- Time: 2026-03-19 11:07

### Suggested Fix
1. 注册 Brave Search API：https://brave.com/search/api/
2. 配置环境变量：`$env:BRAVE_API_KEY = "your-api-key"`
3. 添加到进修系统配置文件
4. 测试 API 访问和搜索功能

### Metadata
- Reproducible: yes
- Related Files:
  - D:\self-improvement\daily-self-study-v2.ps1
  - D:\self-improvement\daily-study-sources-v2.json
- Tags: API配置, Brave Search, 进修系统

---

## [ERR-20260319-005] 第4篇推文未发布到公众号

**Logged**: 2026-03-19T19:28:00Z
**Priority**: low
**Status**: pending
**Area**: workflow

### Summary
第4篇推文创作完成但未发布到微信公众号草稿箱

### Error
```
第4篇推文：知道那么多道理，为什么你还是做不成？
状态：创作完成，但未调用发布脚本
```

### Context
- Article: 第4篇 - 知道那么多道理，为什么你还是做不成？
- File: D:\微信公众号\草稿\第4篇-执行力与收获.md
- Issue: 未调用 wechat-auto-publish 技能
- Time: 2026-03-19 19:28

### Suggested Fix
1. 手动调用发布脚本发布第4篇推文
2. 建立推文创作完成后自动发布流程
3. 添加发布状态检查（创作完成后确认是否发布）
4. 补充第4篇推文的入队礼包（如需要）

### Metadata
- Reproducible: no
- Related Files:
  - D:\微信公众号\草稿\第4篇-执行力与收获.md
  - C:\Users\Administrator\.agents\skills\wechat-auto-publish\
- Tags: 队长AI实录, 推文发布, 工作流

---

## [ERR-20260319-006] Node 进程 CPU 使用率异常高

**Logged**: 2026-03-19T12:40:00Z
**Priority**: low
**Status**: pending
**Area**: infra

### Summary
系统健康检查发现 Node 进程 CPU 使用率异常高（653.69%）

### Error
```
Node 进程 PID 11344 CPU 使用率：653.69%（异常高）
运行时长：约 46 小时
```

### Context
- Command: 系统健康检查
- Process: Node.js
- PID: 11344
- CPU Usage: 653.69%
- Runtime: ~46 hours
- Time: 2026-03-19 12:40

### Suggested Fix
1. 识别 Node 进程所属应用（可能是 OpenClaw 相关服务）
2. 评估是否需要重启该进程
3. 如是 OpenClaw 相关服务，谨慎处理（可能影响功能）
4. 添加进程监控告警（CPU > 300% 时告警）

### Metadata
- Reproducible: unknown
- Related Files: D:\openclaw-memory\2026-03-19-system-report.md
- Tags: 系统健康, Node.js, CPU使用率

---

## [ERR-20260319-007] Memory Compression 无法禁用

**Logged**: 2026-03-19T12:40:00Z
**Priority**: low
**Status**: pending
**Area**: infra

### Summary
系统健康检查时尝试禁用 Memory Compression 失败（系统需要）

### Error
```
Memory Compression 无法禁用（系统需要）
```

### Context
- Command: 系统健康检查和内存优化
- Issue: Memory Compression 占用 2GB 内存
- Attempt: 尝试禁用以释放内存
- Result: 失败，系统需要该功能
- Time: 2026-03-19 12:40

### Suggested Fix
1. 接受 Memory Compression 作为系统必需组件
2. 调整优化策略：不依赖禁用 Memory Compression
3. 专注于其他可优化的进程（Chrome、Node 等）
4. 如内存仍然紧张，考虑增加物理内存（32GB）

### Metadata
- Reproducible: yes
- Related Files: D:\openclaw-memory\2026-03-19-system-report.md
- Tags: 系统健康, 内存优化, Windows

---

## [ERR-20260319-008] 微信公众号 API 凭证配置不完整

**Logged**: 2026-03-19T17:25:00Z
**Priority**: medium
**Status**: pending
**Area**: config

### Summary
wechat-auto-publish 技能需要配置完整的微信公众号 API 凭证

### Error
```
微信公众号 API 凭证配置不完整：
- AppID: wxa0eaa815ddf87fb4 ✅
- AppSecret: ⚠️ 需要配置
- IP 白名单: 58.45.120.51 ✅
```

### Context
- Skill: wechat-auto-publish
- File: C:\Users\Administrator\.agents\skills\wechat-auto-publish\
- Issue: AppSecret 未配置或未验证
- Impact: 部分功能可能受限
- Time: 2026-03-19 17:25

### Suggested Fix
1. 从微信公众平台获取 AppSecret
2. 配置环境变量：`$env:WECHAT_SECRET = "your-secret"`
3. 测试 API 访问：获取 access_token
4. 验证发布功能完整性

### Metadata
- Reproducible: yes
- Related Files:
  - C:\Users\Administrator\.agents\skills\wechat-auto-publish\SKILL.md
  - C:\Users\Administrator\.agents\skills\wechat-auto-publish\scripts\publish.js
- Tags: 微信公众号, API配置, wechat-auto-publish

---
