# 工作流开发指南

## 概述

本指南介绍如何设计、开发和测试 OpenClaw 工作流。

## 工作流基础

### 工作流结构

```json
{
  "name": "My Workflow",
  "description": "工作流描述",
  "version": "1.0.0",
  "author": "Your Name",
  "timeout": 300,
  "max_retries": 3,
  "priority": 5,
  "context": {
    "input_param": "默认值"
  },
  "steps": []
}
```

### 核心概念

| 概念 | 说明 |
|------|------|
| 步骤 (Step) | 工作流的基本执行单元 |
| 上下文 (Context) | 工作流状态和变量 |
| 依赖 (Dependency) | 步骤间的执行顺序关系 |
| 分支 (Branch) | 条件执行路径 |
| 并行 (Parallel) | 同时执行多个步骤 |
| 循环 (Loop) | 重复执行步骤 |

## 步骤类型

### 1. 工具调用 (Tool Call)

```json
{
  "name": "call_api",
  "type": "tool_call",
  "tool": "web_search",
  "params": {
    "query": "{{context.search_query}}",
    "limit": 10
  },
  "output_variable": "search_results"
}
```

### 2. 命令执行 (Command)

```json
{
  "name": "run_script",
  "type": "command",
  "command": "python script.py",
  "args": ["--input", "{{context.input_file}}"],
  "working_dir": "./",
  "env": {
    "API_KEY": "{{config.api_key}}"
  },
  "timeout": 60,
  "output_variable": "script_output"
}
```

### 3. 文件操作 (File)

```json
{
  "name": "read_file",
  "type": "file_read",
  "path": "{{context.file_path}}",
  "encoding": "utf-8",
  "output_variable": "file_content"
},
{
  "name": "write_file",
  "type": "file_write",
  "path": "{{context.output_path}}",
  "content": "{{context.content}}",
  "encoding": "utf-8",
  "append": false
},
{
  "name": "copy_file",
  "type": "file_copy",
  "source": "{{context.source}}",
  "destination": "{{context.dest}}"
}
```

### 4. 条件分支 (Conditional)

```json
{
  "name": "check_condition",
  "type": "condition",
  "expression": "{{context.status}} == 'success'",
  "branches": {
    "true": [
      {
        "name": "success_step",
        "type": "log",
        "message": "成功"
      }
    ],
    "false": [
      {
        "name": "failure_step",
        "type": "log",
        "message": "失败"
      }
    ]
  }
}
```

### 5. 并行执行 (Parallel)

```json
{
  "name": "parallel_tasks",
  "type": "parallel",
  "steps": [
    {
      "name": "task1",
      "type": "tool_call",
      "tool": "tool1",
      "params": {}
    },
    {
      "name": "task2",
      "type": "tool_call",
      "tool": "tool2",
      "params": {}
    }
  ],
  "wait_for_all": true,
  "output_variable": "parallel_results"
}
```

### 6. 循环 (Loop)

```json
{
  "name": "process_items",
  "type": "loop",
  "over": "{{context.items}}",
  "as": "item",
  "index": "i",
  "steps": [
    {
      "name": "process_item",
      "type": "log",
      "message": "处理项 {{i}}: {{item}}"
    }
  ],
  "max_iterations": 100,
  "output_variable": "loop_results"
}
```

### 7. 子工作流 (Subworkflow)

```json
{
  "name": "call_subworkflow",
  "type": "subworkflow",
  "workflow": "another_workflow",
  "context": {
    "input": "{{context.sub_input}}"
  },
  "output_variable": "sub_result"
}
```

### 8. 日志 (Log)

```json
{
  "name": "log_message",
  "type": "log",
  "level": "info",
  "message": "处理中... {{context.progress}}%"
}
```

### 9. 等待 (Wait)

```json
{
  "name": "wait",
  "type": "wait",
  "duration": 5,
  "until": "{{context.wait_until}}",
  "condition": "{{context.ready}} == true"
}
```

## 步骤依赖

### 隐式依赖（顺序执行）

```json
"steps": [
  {"name": "step1", ...},
  {"name": "step2", ...},
  {"name": "step3", ...}
]
```

### 显式依赖

```json
"steps": [
  {
    "name": "step1",
    "id": "step1",
    ...
  },
  {
    "name": "step2",
    "depends_on": ["step1"],
    ...
  },
  {
    "name": "step3",
    "depends_on": ["step1"],
    ...
  },
  {
    "name": "step4",
    "depends_on": ["step2", "step3"],
    ...
  }
]
```

## 上下文插值

### 基础语法

```
{{variable_name}}
{{context.variable}}
{{step_name.variable}}
{{config.setting}}
{{env.ENV_VAR}}
```

### 过滤器

```
{{variable | upper}}
{{variable | lower}}
{{variable | default('默认值')}}
{{variable | length}}
{{variable | format('%.2f')}}
{{variable | json}}
{{variable | base64_encode}}
{{variable | base64_decode}}
```

### 表达式

```
{{a + b}}
{{a - b}}
{{a * b}}
{{a / b}}
{{a == b}}
{{a != b}}
{{a > b}}
{{a < b}}
{{a and b}}
{{a or b}}
{{not a}}
```

## 完整示例

### 示例1：内容总结工作流

```json
{
  "name": "内容总结工作流",
  "description": "从URL提取内容并生成总结",
  "version": "1.0.0",
  "timeout": 600,
  "max_retries": 2,
  "context": {
    "url": "",
    "summary_length": 500
  },
  "steps": [
    {
      "name": "validate_url",
      "type": "condition",
      "expression": "{{context.url}} != ''",
      "branches": {
        "false": [
          {
            "name": "error_url",
            "type": "log",
            "level": "error",
            "message": "URL不能为空"
          },
          {
            "name": "fail",
            "type": "fail",
            "reason": "URL为空"
          }
        ]
      }
    },
    {
      "name": "fetch_content",
      "type": "tool_call",
      "tool": "web_fetch",
      "params": {
        "url": "{{context.url}}"
      },
      "output_variable": "raw_content"
    },
    {
      "name": "extract_text",
      "type": "tool_call",
      "tool": "text_extract",
      "params": {
        "html": "{{raw_content}}"
      },
      "output_variable": "plain_text"
    },
    {
      "name": "generate_summary",
      "type": "tool_call",
      "tool": "summarize",
      "params": {
        "text": "{{plain_text}}",
        "max_length": "{{context.summary_length}}"
      },
      "output_variable": "summary"
    },
    {
      "name": "save_summary",
      "type": "file_write",
      "path": "./summary_{{timestamp}}.md",
      "content": "# 总结\n\n{{summary}}"
    },
    {
      "name": "complete",
      "type": "log",
      "level": "info",
      "message": "总结完成！"
    }
  ]
}
```

### 示例2：数据处理管道

```json
{
  "name": "数据处理管道",
  "description": "完整的数据处理工作流",
  "version": "1.0.0",
  "timeout": 1800,
  "context": {
    "input_dir": "./data/input",
    "output_dir": "./data/output",
    "process_parallel": true
  },
  "steps": [
    {
      "name": "list_files",
      "type": "file_list",
      "path": "{{context.input_dir}}",
      "pattern": "*.csv",
      "output_variable": "files"
    },
    {
      "name": "process_files",
      "type": "loop",
      "over": "{{files}}",
      "as": "file",
      "steps": [
        {
          "name": "read_file",
          "type": "file_read",
          "path": "{{file.path}}",
          "output_variable": "csv_data"
        },
        {
          "name": "validate_data",
          "type": "tool_call",
          "tool": "csv_validate",
          "params": {
            "data": "{{csv_data}}",
            "schema": "data_schema.json"
          },
          "output_variable": "validation_result"
        },
        {
          "name": "check_validation",
          "type": "condition",
          "expression": "{{validation_result.valid}} == true",
          "branches": {
            "true": [
              {
                "name": "transform_data",
                "type": "tool_call",
                "tool": "data_transform",
                "params": {
                  "data": "{{csv_data}}",
                  "transformations": [
                    {"field": "timestamp", "type": "datetime"},
                    {"field": "amount", "type": "number"}
                  ]
                },
                "output_variable": "transformed"
              },
              {
                "name": "save_result",
                "type": "file_write",
                "path": "{{context.output_dir}}/processed_{{file.name}}",
                "content": "{{transformed}}"
              }
            ],
            "false": [
              {
                "name": "log_error",
                "type": "log",
                "level": "error",
                "message": "数据验证失败: {{file.name}} - {{validation_result.errors}}"
              }
            ]
          }
        }
      ]
    },
    {
      "name": "generate_report",
      "type": "tool_call",
      "tool": "report_gen",
      "params": {
        "input_dir": "{{context.output_dir}}"
      },
      "output_variable": "report"
    },
    {
      "name": "send_notification",
      "type": "tool_call",
      "tool": "notify",
      "params": {
        "message": "数据处理完成！报告: {{report.url}}",
        "channels": ["email", "slack"]
      }
    }
  ]
}
```

## 错误处理

### 重试策略

```json
{
  "name": "api_call",
  "type": "tool_call",
  "tool": "api",
  "params": {},
  "retry": {
    "max_attempts": 3,
    "backoff": "exponential",
    "initial_delay": 1,
    "max_delay": 10,
    "retry_on": ["network_error", "timeout"]
  }
}
```

### 错误分支

```json
{
  "name": "risky_step",
  "type": "tool_call",
  "tool": "risky",
  "params": {},
  "on_error": [
    {
      "name": "handle_error",
      "type": "log",
      "level": "error",
      "message": "错误: {{error.message}}"
    },
    {
      "name": "fallback",
      "type": "tool_call",
      "tool": "fallback",
      "params": {}
    }
  ]
}
```

## 调试技巧

### 1. 日志输出

```json
{
  "name": "debug_log",
  "type": "log",
  "level": "debug",
  "message": "当前上下文: {{context | json}}"
}
```

### 2. 断点

```json
{
  "name": "checkpoint",
  "type": "breakpoint",
  "condition": "{{context.debug}} == true"
}
```

### 3. 暂停检查

```json
{
  "name": "pause",
  "type": "pause",
  "message": "按任意键继续...",
  "show_context": true
}
```

## 最佳实践

### 1. 保持步骤简洁

每个步骤只做一件事，保持单一职责。

### 2. 使用有意义的名称

步骤名称应该描述它做什么，而不是它的类型。

### 3. 合理使用上下文

避免在上下文中存储大量数据，只存储必要的状态。

### 4. 添加错误处理

每个可能失败的步骤都应该有错误处理。

### 5. 文档化工作流

在 `description` 中清楚说明工作流的用途和预期输入输出。

### 6. 设置合理的超时

根据步骤的预期执行时间设置合理的超时值。

### 7. 测试工作流

在部署前，使用调试模式测试工作流。

## 测试

### 使用工作流测试框架

```python
from workflow_debugger import WorkflowTestFramework

async def test_my_workflow():
    framework = WorkflowTestFramework()
    
    # 添加测试用例
    framework.add_test_case(
        name="test_normal_case",
        workflow=my_workflow,
        expected_output={"status": "success"}
    )
    
    # 添加Mock
    framework.add_mock(
        test_name="test_normal_case",
        step_name="api_call",
        mock_data={"result": "mocked"}
    )
    
    # 运行测试
    results = await framework.run_tests()
    print(results)
```

---

**更多资源**:
- 工作流引擎 API 文档
- 工作流模板库
- 技能开发指南
- 调试工具使用说明
