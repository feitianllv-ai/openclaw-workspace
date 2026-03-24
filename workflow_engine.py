#!/usr/bin/env python3
"""
OpenClaw Workflow Engine - 工作流引擎核心模块
支持多步骤任务组合、条件分支、并行执行等功能
"""

import json
import time
import asyncio
import logging
from typing import Dict, List, Any, Optional, Callable, Union
from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path


# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger('workflow-engine')


class WorkflowStatus(Enum):
    """工作流状态枚举"""
    PENDING = "pending"
    RUNNING = "running"
    PAUSED = "paused"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class StepStatus(Enum):
    """步骤状态枚举"""
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    SKIPPED = "skipped"
    FAILED = "failed"


@dataclass
class StepResult:
    """步骤执行结果"""
    step_id: str
    status: StepStatus
    output: Any = None
    error: Optional[str] = None
    started_at: Optional[float] = None
    completed_at: Optional[float] = None
    duration: Optional[float] = None


@dataclass
class WorkflowResult:
    """工作流执行结果"""
    workflow_id: str
    status: WorkflowStatus
    steps: Dict[str, StepResult] = field(default_factory=dict)
    output: Any = None
    error: Optional[str] = None
    started_at: Optional[float] = None
    completed_at: Optional[float] = None
    duration: Optional[float] = None


@dataclass
class WorkflowStep:
    """工作流步骤定义"""
    id: str
    name: str
    description: str
    action: str
    tool: Optional[str] = None
    inputs: Dict[str, Any] = field(default_factory=dict)
    condition: Optional[str] = None
    depends_on: List[str] = field(default_factory=list)
    timeout: Optional[int] = None
    retry_on_failure: int = 0
    retry_delay: int = 1


@dataclass
class WorkflowDefinition:
    """工作流定义"""
    id: str
    name: str
    description: str
    version: str = "1.0.0"
    steps: List[WorkflowStep] = field(default_factory=list)
    trigger: Optional[str] = None
    variables: Dict[str, Any] = field(default_factory=dict)
    on_failure: Optional[str] = None  # continue, stop, rollback
    on_completion: Optional[str] = None


class ToolRegistry:
    """工具注册表"""
    
    def __init__(self):
        self._tools: Dict[str, Callable] = {}
    
    def register(self, name: str, func: Callable):
        """注册工具"""
        self._tools[name] = func
        logger.info(f"Registered tool: {name}")
    
    def unregister(self, name: str):
        """注销工具"""
        if name in self._tools:
            del self._tools[name]
            logger.info(f"Unregistered tool: {name}")
    
    def get(self, name: str) -> Optional[Callable]:
        """获取工具"""
        return self._tools.get(name)
    
    def list_tools(self) -> List[str]:
        """列出所有已注册的工具"""
        return list(self._tools.keys())


class VariableContext:
    """变量上下文"""
    
    def __init__(self):
        self._variables: Dict[str, Any] = {}
    
    def set(self, key: str, value: Any):
        """设置变量"""
        self._variables[key] = value
    
    def get(self, key: str, default: Any = None) -> Any:
        """获取变量"""
        return self._variables.get(key, default)
    
    def update(self, variables: Dict[str, Any]):
        """批量更新变量"""
        self._variables.update(variables)
    
    def interpolate(self, template: str) -> str:
        """插值替换字符串中的变量"""
        result = template
        for key, value in self._variables.items():
            placeholder = f"${{{key}}}"
            if placeholder in result:
                result = result.replace(placeholder, str(value))
        return result
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        return self._variables.copy()


class WorkflowEngine:
    """工作流引擎"""
    
    def __init__(self):
        self.tool_registry = ToolRegistry()
        self._workflows: Dict[str, WorkflowDefinition] = {}
        self._running_workflows: Dict[str, WorkflowResult] = {}
        self._is_running = False
    
    def register_workflow(self, workflow: WorkflowDefinition):
        """注册工作流"""
        self._workflows[workflow.id] = workflow
        logger.info(f"Registered workflow: {workflow.name} ({workflow.id})")
    
    def unregister_workflow(self, workflow_id: str):
        """注销工作流"""
        if workflow_id in self._workflows:
            del self._workflows[workflow_id]
            logger.info(f"Unregistered workflow: {workflow_id}")
    
    def get_workflow(self, workflow_id: str) -> Optional[WorkflowDefinition]:
        """获取工作流定义"""
        return self._workflows.get(workflow_id)
    
    def list_workflows(self) -> List[WorkflowDefinition]:
        """列出所有已注册的工作流"""
        return list(self._workflows.values())
    
    async def execute_step(
        self,
        step: WorkflowStep,
        context: VariableContext
    ) -> StepResult:
        """执行单个步骤"""
        result = StepResult(
            step_id=step.id,
            status=StepStatus.RUNNING,
            started_at=time.time()
        )
        
        try:
            # 检查条件
            if step.condition:
                # 这里可以实现更复杂的条件判断逻辑
                condition_result = context.interpolate(step.condition)
                if condition_result.lower() in ("false", "0", "no", "skip"):
                    result.status = StepStatus.SKIPPED
                    result.completed_at = time.time()
                    result.duration = result.completed_at - result.started_at
                    logger.info(f"Step {step.id} skipped due to condition")
                    return result
            
            # 插值替换输入参数
            interpolated_inputs = {}
            for key, value in step.inputs.items():
                if isinstance(value, str):
                    interpolated_inputs[key] = context.interpolate(value)
                else:
                    interpolated_inputs[key] = value
            
            # 执行工具
            if step.tool:
                tool_func = self.tool_registry.get(step.tool)
                if tool_func:
                    logger.info(f"Executing step {step.id} with tool {step.tool}")
                    result.output = await self._execute_with_retry(
                        tool_func,
                        step,
                        interpolated_inputs,
                        context
                    )
                else:
                    raise ValueError(f"Tool not found: {step.tool}")
            else:
                # 没有指定工具，直接使用action作为输出
                result.output = context.interpolate(step.action)
            
            result.status = StepStatus.COMPLETED
            logger.info(f"Step {step.id} completed successfully")
            
        except Exception as e:
            result.status = StepStatus.FAILED
            result.error = str(e)
            logger.error(f"Step {step.id} failed: {e}")
        
        result.completed_at = time.time()
        result.duration = result.completed_at - result.started_at
        return result
    
    async def _execute_with_retry(
        self,
        func: Callable,
        step: WorkflowStep,
        inputs: Dict[str, Any],
        context: VariableContext
    ) -> Any:
        """带重试的执行"""
        retry_count = 0
        max_retries = step.retry_on_failure
        
        while retry_count <= max_retries:
            try:
                if asyncio.iscoroutinefunction(func):
                    return await func(inputs, context)
                else:
                    return func(inputs, context)
            except Exception as e:
                retry_count += 1
                if retry_count > max_retries:
                    raise
                logger.warning(f"Step {step.id} failed, retrying ({retry_count}/{max_retries})...")
                await asyncio.sleep(step.retry_delay)
    
    async def execute_workflow(
        self,
        workflow_id: str,
        inputs: Optional[Dict[str, Any]] = None
    ) -> WorkflowResult:
        """执行工作流"""
        workflow = self.get_workflow(workflow_id)
        if not workflow:
            raise ValueError(f"Workflow not found: {workflow_id}")
        
        # 初始化结果
        result = WorkflowResult(
            workflow_id=workflow_id,
            status=WorkflowStatus.RUNNING,
            started_at=time.time()
        )
        
        # 初始化变量上下文
        context = VariableContext()
        context.update(workflow.variables)
        if inputs:
            context.update(inputs)
        
        # 跟踪已完成的步骤
        completed_steps: set = set()
        step_results: Dict[str, StepResult] = {}
        
        try:
            # 按依赖关系执行步骤
            while len(completed_steps) < len(workflow.steps):
                # 找到可以执行的步骤（所有依赖都已完成）
                ready_steps = []
                for step in workflow.steps:
                    if step.id in completed_steps:
                        continue
                    # 检查所有依赖是否都已完成
                    dependencies_met = all(
                        dep_id in completed_steps and
                        step_results[dep_id].status == StepStatus.COMPLETED
                        for dep_id in step.depends_on
                    )
                    if dependencies_met:
                        ready_steps.append(step)
                
                if not ready_steps:
                    # 没有可以执行的步骤了，可能是死锁或所有步骤都已完成
                    remaining = [s.id for s in workflow.steps if s.id not in completed_steps]
                    if remaining:
                        raise RuntimeError(f"Workflow deadlock, remaining steps: {remaining}")
                    break
                
                # 并行执行所有就绪的步骤
                tasks = []
                for step in ready_steps:
                    task = self.execute_step(step, context)
                    tasks.append((step.id, task))
                
                # 等待所有步骤完成
                for step_id, task in tasks:
                    step_result = await task
                    step_results[step_id] = step_result
                    
                    if step_result.status == StepStatus.COMPLETED:
                        completed_steps.add(step_id)
                        # 将步骤输出添加到上下文
                        if step_result.output is not None:
                            context.set(f"step_{step_id}_output", step_result.output)
                    elif step_result.status == StepStatus.FAILED:
                        if workflow.on_failure == "continue":
                            logger.warning(f"Step {step_id} failed, continuing...")
                            completed_steps.add(step_id)
                        elif workflow.on_failure == "rollback":
                            # 这里可以实现回滚逻辑
                            raise RuntimeError(f"Step {step_id} failed, rolling back...")
                        else:
                            # 默认停止
                            raise RuntimeError(f"Step {step_id} failed: {step_result.error}")
            
            # 工作流完成
            result.status = WorkflowStatus.COMPLETED
            result.steps = step_results
            
            # 设置输出（使用最后一个步骤的输出，或者自定义输出）
            if workflow.steps:
                last_step = workflow.steps[-1]
                if last_step.id in step_results:
                    result.output = step_results[last_step.id].output
            
            logger.info(f"Workflow {workflow_id} completed successfully")
            
        except Exception as e:
            result.status = WorkflowStatus.FAILED
            result.error = str(e)
            result.steps = step_results
            logger.error(f"Workflow {workflow_id} failed: {e}")
        
        result.completed_at = time.time()
        result.duration = result.completed_at - result.started_at
        return result
    
    def load_workflow_from_json(self, json_path: str) -> WorkflowDefinition:
        """从JSON文件加载工作流定义"""
        with open(json_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        # 解析步骤
        steps = []
        for step_data in data.get('steps', []):
            step = WorkflowStep(
                id=step_data['id'],
                name=step_data['name'],
                description=step_data.get('description', ''),
                action=step_data['action'],
                tool=step_data.get('tool'),
                inputs=step_data.get('inputs', {}),
                condition=step_data.get('condition'),
                depends_on=step_data.get('depends_on', []),
                timeout=step_data.get('timeout'),
                retry_on_failure=step_data.get('retry_on_failure', 0),
                retry_delay=step_data.get('retry_delay', 1)
            )
            steps.append(step)
        
        workflow = WorkflowDefinition(
            id=data['id'],
            name=data['name'],
            description=data.get('description', ''),
            version=data.get('version', '1.0.0'),
            steps=steps,
            trigger=data.get('trigger'),
            variables=data.get('variables', {}),
            on_failure=data.get('on_failure'),
            on_completion=data.get('on_completion')
        )
        
        self.register_workflow(workflow)
        return workflow
    
    def save_workflow_to_json(self, workflow_id: str, json_path: str):
        """保存工作流定义到JSON文件"""
        workflow = self.get_workflow(workflow_id)
        if not workflow:
            raise ValueError(f"Workflow not found: {workflow_id}")
        
        data = {
            'id': workflow.id,
            'name': workflow.name,
            'description': workflow.description,
            'version': workflow.version,
            'trigger': workflow.trigger,
            'variables': workflow.variables,
            'on_failure': workflow.on_failure,
            'on_completion': workflow.on_completion,
            'steps': [
                {
                    'id': step.id,
                    'name': step.name,
                    'description': step.description,
                    'action': step.action,
                    'tool': step.tool,
                    'inputs': step.inputs,
                    'condition': step.condition,
                    'depends_on': step.depends_on,
                    'timeout': step.timeout,
                    'retry_on_failure': step.retry_on_failure,
                    'retry_delay': step.retry_delay
                }
                for step in workflow.steps
            ]
        }
        
        with open(json_path, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        
        logger.info(f"Saved workflow {workflow_id} to {json_path}")


# 示例工具
def example_tool(inputs: Dict[str, Any], context: VariableContext) -> Any:
    """示例工具函数"""
    message = inputs.get('message', 'Hello')
    return f"Tool executed: {message}"


async def async_example_tool(inputs: Dict[str, Any], context: VariableContext) -> Any:
    """异步示例工具函数"""
    await asyncio.sleep(0.5)
    message = inputs.get('message', 'Hello')
    return f"Async tool executed: {message}"


# 便捷函数
def create_engine() -> WorkflowEngine:
    """创建并初始化工作流引擎"""
    engine = WorkflowEngine()
    
    # 注册示例工具
    engine.tool_registry.register('example', example_tool)
    engine.tool_registry.register('async_example', async_example_tool)
    
    return engine


# 主函数（用于测试）
if __name__ == "__main__":
    async def main():
        print("OpenClaw Workflow Engine - Demo")
        print("=" * 50)
        
        # 创建引擎
        engine = create_engine()
        
        # 创建示例工作流
        workflow = WorkflowDefinition(
            id="demo-workflow",
            name="Demo Workflow",
            description="A simple demo workflow",
            version="1.0.0",
            variables={
                "greeting": "Hello",
                "name": "World"
            },
            on_failure="stop",
            steps=[
                WorkflowStep(
                    id="step1",
                    name="First Step",
                    description="First step of the workflow",
                    action="Say hello",
                    tool="example",
                    inputs={
                        "message": "${greeting}, ${name}!"
                    }
                ),
                WorkflowStep(
                    id="step2",
                    name="Second Step",
                    description="Second step of the workflow",
                    action="Process data",
                    tool="async_example",
                    inputs={
                        "message": "Processing: ${step_step1_output}"
                    },
                    depends_on=["step1"]
                )
            ]
        )
        
        engine.register_workflow(workflow)
        print(f"Registered workflow: {workflow.name}")
        
        # 执行工作流
        print("\nExecuting workflow...")
        result = await engine.execute_workflow("demo-workflow")
        
        print("\n" + "=" * 50)
        print(f"Workflow Status: {result.status.value}")
        print(f"Duration: {result.duration:.2f}s")
        print(f"Output: {result.output}")
        
        if result.error:
            print(f"Error: {result.error}")
        
        print("\nStep Results:")
        for step_id, step_result in result.steps.items():
            print(f"  {step_id}: {step_result.status.value} ({step_result.duration:.2f}s)")
            if step_result.output:
                print(f"    Output: {step_result.output}")
            if step_result.error:
                print(f"    Error: {step_result.error}")
    
    # 运行示例
    asyncio.run(main())
