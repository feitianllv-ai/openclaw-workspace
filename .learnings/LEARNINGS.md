# Learnings

自动记录的学习内容，用于持续改进。

---

## [LRN-20260319-001] 地区限制资源访问策略

**Logged**: 2026-03-19T10:36:00Z
**Priority**: high
**Status**: pending
**Area**: config

### Summary
Anthropic 和 OpenAI 官方文档有地区限制，需要配置备选方案确保学习系统可用性

### Details
在龙虾进修系统 V1 执行时发现：
- Anthropic 官方文档有地区限制，直接访问失败
- OpenAI 官方文档有 Cloudflare 防护，部分地区访问困难
- GitHub Advisory 需要认证访问，未配置权限无法获取

V2 系统已配置备选源：
- Anthropic Cookbook (GitHub) - 可替代 Anthropic 官方文档
- OpenAI Cookbook (GitHub) - 可替代 OpenAI 官方文档
- Prompt Engineering Guide - 开源替代方案
- Learn Prompting - 开源替代方案
- RSS Feed 订阅支持 - GitHub Security Blog RSS 成功获取

### Suggested Action
1. 测试所有备选源的可访问性
2. 优先使用 GitHub 开源资源（通常无地区限制）
3. 配置 RSS 订阅替代直接网页访问
4. 考虑配置 VPN 访问受限资源（如必要）

### Metadata
- Source: conversation
- Related Files: D:\self-improvement\daily-study-sources-v2.json
- Tags: 进修系统, 访问策略, 地区限制
- See Also: ERR-20260319-001

---

## [LRN-20260319-002] PowerShell 编码问题

**Logged**: 2026-03-19T11:07:00Z
**Priority**: medium
**Status**: pending
**Area**: config

### Summary
PowerShell 脚本存在编码问题，需要统一使用 UTF-8 BOM 编码

### Details
在进修系统 V2 执行中发现输出存在编码问题，可能原因：
- PowerShell 默认编码与系统区域设置不匹配
- 脚本文件保存编码与执行编码不一致
- 中文字符显示异常

### Suggested Action
1. 所有 PowerShell 脚本使用 UTF-8 with BOM 编码保存
2. 在脚本开头添加：`[Console]::OutputEncoding = [System.Text.Encoding]::UTF8`
3. 在脚本开头添加：`$OutputEncoding = [System.Text.Encoding]::UTF8`
4. 使用 `-Encoding UTF8` 参数写入文件

### Metadata
- Source: error
- Related Files: D:\self-improvement\daily-self-study-v2.ps1
- Tags: PowerShell, 编码, 进修系统

---

## [LRN-20260319-003] Cloudflare 防护网站访问策略

**Logged**: 2026-03-19T11:07:00Z
**Priority**: medium
**Status**: pending
**Area**: infra

### Summary
OpenAI 等网站使用 Cloudflare 防护，常规 web_fetch 可能失败，需要使用 browser 工具

### Details
- OpenAI 官方文档有 Cloudflare 防护
- 简单的 HTTP 请求会被拦截
- 需要模拟浏览器行为（User-Agent、Cookies 等）

### Suggested Action
1. 优先使用 browser 工具访问 Cloudflare 防护的网站
2. 测试 browser 工具访问 OpenAI 文档的可行性
3. 如仍无法访问，使用 GitHub 备选资源
4. 考虑实现 Cloudflare 绕过策略（如必要）

### Metadata
- Source: error
- Related Files: D:\self-improvement\learning-strategy.md
- Tags: Cloudflare, 访问策略, 进修系统
- See Also: LRN-20260319-001

---

## [LRN-20260319-004] VS Code 内存使用优化

**Logged**: 2026-03-19T12:40:00Z
**Priority**: low
**Status**: pending
**Area**: infra

### Summary
VS Code 运行多个实例占用大量内存（662.2 MB），需要优化使用习惯

### Details
系统健康检查发现：
- VS Code 运行 12 个实例
- 有活动窗口：3 个
- 后台进程：9 个
- 总内存占用：662.2 MB
- "Welcome - mimi" 窗口可释放 ~69 MB

### Suggested Action
1. 关闭不用的 VS Code 窗口（特别是 Welcome 页面）
2. 定期重启 VS Code 释放内存碎片
3. 使用单个 VS Code 实例管理多个项目（Workspace 功能）
4. 添加内存监控提醒（超过 500 MB 时提醒）

### Metadata
- Source: error
- Related Files: D:\openclaw-memory\2026-03-19-system-report.md
- Tags: VSCode, 内存优化, 系统健康

---

## [LRN-20260319-005] 进修系统 V3 知识图谱与语义搜索集成

**Logged**: 2026-03-19T13:12:00Z
**Priority**: high
**Status**: pending
**Area**: backend

### Summary
V3 系统成功集成知识图谱、语义搜索、学习路径推荐和主动学习引擎

### Details
完成的核心功能：
1. **知识图谱 CRUD**：4 种节点类型、6 种关系类型
2. **语义搜索引擎**：使用 allerss-MiniLM-L6-v2 模型
3. **学习路径推荐引擎**：3 个专业路径模板
4. **主动学习编排器**：三大学习模式（主题导向、问题驱动、趋势预测）
5. **系统检查工具**：6 项检查，100% 通过

关键优势：
- 智能调度：自动选择学习模式
- 多源聚合：交叉验证和评分排序
- 语义搜索：余弦相似度计算
- 学习路径：个性化推荐

### Suggested Action
1. 测试完整的主动学习流程
2. 验证语义搜索准确性
3. 集成到每日进修系统
4. 添加学习进度可视化

### Metadata
- Source: conversation
- Related Files:
  - D:\knowledge-graph\scripts\graph_crud_integrated.py
  - D:\knowledge-graph\scripts\semantic_search_fixed.py
  - D:\knowledge-graph\scripts\learning_path_recommender.py
  - D:\knowledge-graph\scripts\proactive_learning_orchestrator.py
  - D:\knowledge-graph\scripts\full_system_check.py
- Tags: 进修系统V3, 知识图谱, 语义搜索, 主动学习

---

## [LRN-20260319-006] 队长AI实录推文创作框架优化

**Logged**: 2026-03-19T18:37:00Z
**Priority**: high
**Status**: pending
**Area**: content

### Summary
建立稳定的爆文写作框架，5 篇推文验证了框架的有效性

### Details
学习的爆文框架：
- **标题公式**：强吸引力词 + 核心概念 + 终极价值承诺
- **开篇结构**：场景提问 + 微型故事 + 点破真相
- **正文结构**：三层法则，每层 = 抓人小标题 + 案例故事 + 理论背书 + 实操方法
- **结尾结构**：智慧升华 + 零门槛行动 + 高频祝福

推文创作成果：
1. 第1篇：别装了，离了公司，咱还剩啥？
2. 第2篇：不做烂大街的东西，我第一天就收了27刀
3. 第3篇：装了AI只用来聊天，你离搞钱就差这篇小白级攻略
4. 第4篇：知道那么多道理，为什么你还是做不成？
5. 第5篇：出海必学Claude Code，10分钟从0到能干活的AI助手

入队礼包迭代：
- V1.0：工具篇 + 避坑篇 + 管理篇 + 心态篇
- V2.0：新增选品篇 + 100刀测试完整SOP
- V3.0：新增AI岗前培训 + 小白必装8个技能 + 进阶黄金组合 + 4个变现路径
- V5.0：Claude Code实操技能包

### Suggested Action
1. 将爆文框架标准化为模板
2. 继续验证第 6-10 篇推文
3. 根据数据反馈优化标题公式
4. 建立推文标题库和案例库

### Metadata
- Source: conversation
- Related Files:
  - D:\微信公众号\草稿\第1篇-别装了离了公司咱还剩啥.md
  - D:\微信公众号\草稿\第2篇-不做烂大街的东西.md
  - D:\微信公众号\草稿\第3篇-装了AI只用来聊天.md
  - D:\微信公众号\草稿\第4篇-执行力与收获.md
  - D:\微信公众号\草稿\第5篇-出海必学Claude Code.md
- Tags: 队长AI实录, 推文创作, 爆文框架, 内容营销

---

## [LRN-20260319-007] 封面图自动化系统建立

**Logged**: 2026-03-19T19:18:00Z
**Priority**: medium
**Status**: pending
**Area**: infra

### Summary
建立封面图库和自动选择脚本，统一推文封面图管理

### Details
封面图库结构：
- 🤖 AI/科技主题（4张）
- 💼 商业/创业主题（4张）
- 🌍 出海/国际主题（4张）
- ✍️ 写作/内容主题（4张）

已添加封面图的推文：
- 第2篇（不做烂大街的东西）：商业主题封面图
- 第3篇（装了AI只用来聊天）：AI/科技主题封面图
- 第5篇（出海必学Claude Code）：AI/科技主题封面图

自动化规则：
- 所有推文自动添加封面图
- 不再询问用户，直接自动选择
- 根据推文主题自动匹配合适的封面图

### Suggested Action
1. 扩展封面图库（每主题到 10 张）
2. 实现智能封面图推荐（基于推文内容分析）
3. 添加封面图使用统计和优化
4. 考虑使用 AI 生成封面图

### Metadata
- Source: conversation
- Related Files: D:\scripts\cover-image-selector.ps1
- Tags: 封面图, 自动化, 推文发布

---

## [LRN-20260319-008] 微信公众号草稿创建后手动发布流程

**Logged**: 2026-03-19T18:37:00Z
**Priority**: medium
**Status**: pending
**Area**: workflow

### Summary
当前微信公众号推文发布流程：创建草稿 → 手动登录审核发布，需要优化为全自动

### Details
当前流程：
1. 使用 wechat-auto-publish 技能创建草稿
2. 获取草稿 ID 和草稿链接
3. 手动登录微信公众平台审核草稿
4. 可选：添加内嵌图片、调整排版
5. 手动发布

限制：
- wechat-auto-publish 技能当前只支持创建草稿
- 需要登录微信公众平台进行最终发布
- 无法实现完全自动化

### Suggested Action
1. 研究 wechat-auto-publish 技能是否支持直接发布
2. 如不支持，考虑扩展技能功能（直接 API 发布）
3. 或者接受半自动化流程（创建草稿 + 手动审核）
4. 建立草稿审核 checklist 确保质量

### Metadata
- Source: conversation
- Related Files: C:\Users\Administrator\.agents\skills\wechat-auto-publish\
- Tags: 微信公众号, 自动化, 推文发布

---
