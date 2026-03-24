# 技能开发指南

## 概述

本指南介绍如何开发符合 OpenClaw 技能标准的技能插件。

## 技能目录结构

```
my_skill/
├── skill.json           # 技能元数据（必需）
├── SKILL.md            # 技能说明文档（必需）
├── __init__.py         # Python 包入口（可选）
├── my_skill.py         # 主实现文件
├── requirements.txt    # Python 依赖（可选）
├── package.json        # npm 依赖（可选）
└── tests/              # 测试目录（可选）
```

## skill.json 规范

### 完整示例

```json
{
  "name": "My Skill",
  "id": "my_skill",
  "version": "1.0.0",
  "description": "技能的简短描述",
  "long_description": "技能的详细描述，支持Markdown",
  "author": "Your Name",
  "homepage": "https://example.com",
  "license": "MIT",
  "category": "productivity",
  "priority": 10,
  
  "lifecycle": {
    "on_load": "initialize_skill",
    "on_unload": "cleanup_skill",
    "on_enable": "enable_skill",
    "on_disable": "disable_skill"
  },
  
  "dependencies": {
    "binaries": ["ffmpeg", "git"],
    "python_packages": ["requests>=2.0.0", "beautifulsoup4"],
    "npm_packages": ["lodash"],
    "env_vars": ["MY_API_KEY"],
    "skills": ["another_skill"]
  },
  
  "installation": {
    "method": "script",
    "script": "install.sh",
    "manual": "请手动安装以下依赖: ..."
  },
  
  "tools": [
    {
      "name": "my_tool",
      "description": "工具描述",
      "category": "utility",
      "enabled": true,
      "parameters": {
        "type": "object",
        "properties": {
          "param1": {
            "type": "string",
            "description": "参数描述"
          }
        },
        "required": ["param1"]
      },
      "handler": "my_skill.handle_my_tool"
    }
  ],
  
  "workflows": [
    {
      "name": "my_workflow",
      "description": "工作流描述",
      "template": {
        "steps": [
          {
            "name": "step1",
            "type": "tool_call",
            "tool": "my_tool",
            "params": {"param1": "value1"}
          }
        ]
      }
    }
  ],
  
  "commands": [
    {
      "name": "my_command",
      "description": "命令描述",
      "handler": "my_skill.handle_command",
      "options": [
        {
          "name": "option1",
          "type": "string",
          "description": "选项描述",
          "required": false
        }
      ]
    }
  ],
  
  "config": {
    "api_key": {
      "type": "string",
      "description": "API 密钥",
      "default": "",
      "secret": true
    },
    "timeout": {
      "type": "number",
      "description": "超时时间（秒）",
      "default": 30
    }
  }
}
```

### 关键字段说明

#### 基本信息

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| name | string | 是 | 技能显示名称 |
| id | string | 是 | 技能唯一标识符 |
| version | string | 是 | 语义化版本号 |
| description | string | 是 | 简短描述 |
| long_description | string | 否 | 详细描述（支持Markdown） |
| author | string | 否 | 作者名称 |
| category | string | 否 | 分类 |
| priority | number | 否 | 加载优先级（默认0） |

#### 生命周期

```json
"lifecycle": {
  "on_load": "initialize_skill",      // 加载时调用
  "on_unload": "cleanup_skill",        // 卸载时调用
  "on_enable": "enable_skill",         // 启用时调用
  "on_disable": "disable_skill"        // 禁用时调用
}
```

#### 依赖管理

```json
"dependencies": {
  "binaries": ["ffmpeg", "git"],                    // 二进制依赖
  "python_packages": ["requests>=2.0.0"],           // Python包
  "npm_packages": ["lodash"],                        // npm包
  "env_vars": ["MY_API_KEY"],                        // 环境变量
  "skills": ["another_skill"]                        // 其他技能依赖
}
```

#### 安装方法

```json
"installation": {
  "method": "script|pip|npm|git|manual",
  "script": "install.sh",
  "git": "https://github.com/user/repo.git",
  "manual": "手动安装说明"
}
```

#### 工具定义

```json
"tools": [
  {
    "name": "tool_name",
    "description": "工具描述",
    "category": "utility|web|file|etc",
    "enabled": true,
    "parameters": {
      "type": "object",
      "properties": {
        "param": {
          "type": "string|number|boolean|object|array",
          "description": "参数描述"
        }
      },
      "required": ["param"]
    },
    "handler": "module.function_name"
  }
]
```

## 技能实现示例

### 基础技能结构

```python
# my_skill/__init__.py
import logging
from typing import Dict, Any

logger = logging.getLogger(__name__)

# 全局状态
_skill_state = {}

def initialize_skill(config: Dict[str, Any] = None) -> bool:
    """技能初始化"""
    global _skill_state
    logger.info("初始化技能: my_skill")
    _skill_state = {
        "config": config or {},
        "initialized": True
    }
    return True

def cleanup_skill() -> bool:
    """技能清理"""
    logger.info("清理技能: my_skill")
    global _skill_state
    _skill_state = {}
    return True

def enable_skill() -> bool:
    """启用技能"""
    logger.info("启用技能: my_skill")
    return True

def disable_skill() -> bool:
    """禁用技能"""
    logger.info("禁用技能: my_skill")
    return True

def handle_my_tool(params: Dict[str, Any]) -> Dict[str, Any]:
    """处理工具调用"""
    logger.info(f"处理工具: my_tool, 参数: {params}")
    return {
        "success": True,
        "result": f"处理结果: {params}"
    }

def handle_command(args: Dict[str, Any]) -> Dict[str, Any]:
    """处理命令"""
    logger.info(f"处理命令: {args}")
    return {
        "success": True,
        "output": "命令执行结果"
    }
```

### 异步技能

```python
# my_skill/async_skill.py
import asyncio
import logging
from typing import Dict, Any

logger = logging.getLogger(__name__)

async def async_tool(params: Dict[str, Any]) -> Dict[str, Any]:
    """异步工具处理"""
    await asyncio.sleep(1)
    return {
        "success": True,
        "result": "异步处理完成"
    }
```

## 最佳实践

### 1. 错误处理

```python
def handle_tool(params: Dict[str, Any]) -> Dict[str, Any]:
    try:
        # 业务逻辑
        return {"success": True, "result": "..."}
    except Exception as e:
        logger.error(f"工具执行错误: {e}")
        return {
            "success": False,
            "error": str(e),
            "error_code": "INTERNAL_ERROR"
        }
```

### 2. 配置管理

```python
import os

def get_config(key: str, default: Any = None) -> Any:
    """获取配置，支持环境变量覆盖"""
    env_key = f"MY_SKILL_{key.upper()}"
    if env_key in os.environ:
        return os.environ[env_key]
    return _skill_state.get("config", {}).get(key, default)
```

### 3. 日志记录

```python
import logging
logger = logging.getLogger(__name__)

logger.debug("调试信息")
logger.info("一般信息")
logger.warning("警告信息")
logger.error("错误信息")
```

### 4. 依赖检查

```python
def check_dependencies() -> bool:
    """检查依赖是否满足"""
    try:
        import requests
        return True
    except ImportError:
        logger.error("缺少依赖: requests")
        return False
```

## 测试

### 单元测试

```python
# tests/test_my_skill.py
import unittest
from my_skill import handle_my_tool

class TestMySkill(unittest.TestCase):
    def test_handle_tool(self):
        result = handle_my_tool({"param1": "test"})
        self.assertTrue(result["success"])
        self.assertIn("test", result["result"])

if __name__ == "__main__":
    unittest.main()
```

## 发布

### 打包技能

```bash
# 创建发布包
tar -czf my_skill-1.0.0.tar.gz my_skill/
```

### 发布到 ClawHub

1. 确保技能符合规范
2. 提交到 GitHub 仓库
3. 在 ClawHub 上发布

## 常见问题

### Q: 技能如何访问其他技能的功能？

A: 通过依赖声明，在 `dependencies.skills` 中添加依赖技能，然后通过技能管理器访问。

### Q: 如何处理敏感配置？

A: 在 `config` 中设置 `"secret": true`，这些值会被安全存储，不会记录到日志中。

### Q: 技能可以同时支持同步和异步吗？

A: 可以，系统会自动检测并选择适当的执行方式。

---

**更多资源**:
- 工作流开发指南
- 技能元数据标准（JSON Schema）
- 示例技能仓库
