#!/usr/bin/env python3
"""
Integrated Subagent Workflow - 副手系统与自我优化方案整合
将subagent系统与workflow引擎、触发器系统完整整合
"""

import asyncio
import logging
import json
import time
from pathlib import Path
from typing import Dict, List, Optional, Any
from dataclasses import dataclass, field
from enum import Enum

# 导入现有模块
from workflow_engine import (
    WorkflowEngine,
    WorkflowDefinition,
    WorkflowStep,
    VariableContext,
    create_engine
)
from workflow_triggers import (
    TriggerManager,
    TriggerDefinition,
    TriggerType,
    EventType,
    TriggerEvent,
    create_trigger_manager
)
from workflow_manager import WorkflowManager, create_manager


# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger('integrated-subagent')


class SubagentTaskStatus(Enum):
    """子代理任务状态"""
    PENDING = "pending"
    ASSIGNED = "assigned"
    IN_PROGRESS = "in_progress"
    REVIEWING = "reviewing"
    COMPLETED = "completed"
    FAILED = "failed"
    REJECTED = "rejected"


@dataclass
class SubagentTask:
    """子代理任务"""
    task_id: str
    description: str
    acceptance_criteria: List[str]
    status: SubagentTaskStatus = SubagentTaskStatus.PENDING
    assigned_to: Optional[str] = None
    created_at: float = field(default_factory=time.time)
    started_at: Optional[float] = None
    completed_at: Optional[float] = None
    result: Optional[str] = None
    error: Optional[str] = None
    retry_count: int = 0
    max_retries: int = 3
    priority: int = 50  # 0-100, higher is more important


class SubagentManager:
    """子代理管理器"""
    
    def __init__(self, workflow_engine: WorkflowEngine, trigger_manager: TriggerManager):
        self.engine = workflow_engine
        self.trigger_manager = trigger_manager
        self._tasks: Dict[str, SubagentTask] = {}
        self._task_queue: List[SubagentTask] = []
        self._subagents: Dict[str, Dict] = {}
        self._work_dir = Path(__file__).parent / "subagents"
        self._work_dir.mkdir(exist_ok=True)
    
    def register_subagent(self, agent_id: str, config: Dict[str, Any]):
        """注册子代理"""
        self._subagents[agent_id] = {
            'id': agent_id,
            'config': config,
            'status': 'idle',
            'current_task': None,
            'registered_at': time.time()
        }
        logger.info(f"Registered subagent: {agent_id}")
    
    def create_task(
        self,
        description: str,
        acceptance_criteria: List[str],
        priority: int = 50,
        max_retries: int = 3
    ) -> SubagentTask:
        """创建子代理任务"""
        import uuid
        task_id = f"task-{int(time.time())}-{uuid.uuid4().hex[:8]}"
        
        task = SubagentTask(
            task_id=task_id,
            description=description,
            acceptance_criteria=acceptance_criteria,
            priority=priority,
            max_retries=max_retries
        )
        
        self._tasks[task_id] = task
        self._task_queue.append(task)
        
        # 创建任务目录
        task_dir = self._work_dir / task_id
        task_dir.mkdir(exist_ok=True)
        
        # 保存任务描述
        task_info = {
            'task_id': task_id,
            'description': description,
            'acceptance_criteria': acceptance_criteria,
            'priority': priority,
            'created_at': task.created_at
        }
        
        with open(task_dir / "task.json", 'w', encoding='utf-8') as f:
            json.dump(task_info, f, ensure_ascii=False, indent=2)
        
        # 发射任务创建事件
        event = TriggerEvent(
            event_type=EventType.CUSTOM,
            source='subagent-manager',
            data={'task_id': task_id, 'task': description}
        )
        asyncio.create_task(self.trigger_manager.event_bus.emit(event))
        
        logger.info(f"Created subagent task: {task_id}")
        return task
    
    async def assign_task(self, task: SubagentTask, agent_id: str) -> bool:
        """分配任务给子代理"""
        if agent_id not in self._subagents:
            logger.error(f"Subagent not found: {agent_id}")
            return False
        
        subagent = self._subagents[agent_id]
        if subagent['status'] != 'idle':
            logger.warning(f"Subagent {agent_id} is busy")
            return False
        
        task.assigned_to = agent_id
        task.status = SubagentTaskStatus.ASSIGNED
        subagent['status'] = 'busy'
        subagent['current_task'] = task.task_id
        
        logger.info(f"Assigned task {task.task_id} to {agent_id}")
        return True
    
    async def execute_task(self, task: SubagentTask) -> bool:
        """执行子代理任务"""
        if task.status != SubagentTaskStatus.ASSIGNED:
            logger.error(f"Task {task.task_id} is not in ASSIGNED state")
            return False
        
        task.status = SubagentTaskStatus.IN_PROGRESS
        task.started_at = time.time()
        
        try:
            # 导入并使用subagent.py
            import sys
            sys.path.insert(0, str(Path(__file__).parent))
            
            from subagent import run_subagent
            
            logger.info(f"Executing task {task.task_id}...")
            result = run_subagent(task.description, task.acceptance_criteria)
            
            # 检查验收标记
            if "验收完成" in result:
                task.status = SubagentTaskStatus.REVIEWING
                task.result = result
                
                # 保存结果
                task_dir = self._work_dir / task.task_id
                with open(task_dir / "result.txt", 'w', encoding='utf-8') as f:
                    f.write(result)
                
                # 触发审核工作流
                await self._trigger_review_workflow(task)
            else:
                # 验收失败，准备重试
                task.retry_count += 1
                if task.retry_count < task.max_retries:
                    logger.warning(f"Task {task.task_id} failed验收, retrying ({task.retry_count}/{task.max_retries})")
                    task.status = SubagentTaskStatus.PENDING
                    self._task_queue.append(task)
                else:
                    task.status = SubagentTaskStatus.FAILED
                    task.error = "Maximum retries exceeded"
            
        except Exception as e:
            logger.error(f"Error executing task {task.task_id}: {e}")
            task.status = SubagentTaskStatus.FAILED
            task.error = str(e)
        
        task.completed_at = time.time()
        
        # 释放子代理
        if task.assigned_to and task.assigned_to in self._subagents:
            subagent = self._subagents[task.assigned_to]
            subagent['status'] = 'idle'
            subagent['current_task'] = None
        
        return task.status in [SubagentTaskStatus.REVIEWING, SubagentTaskStatus.COMPLETED]
    
    async def _trigger_review_workflow(self, task: SubagentTask):
        """触发审核工作流"""
        # 这里可以创建一个审核工作流
        logger.info(f"Task {task.task_id} ready for review")
        
        # 暂时直接标记为完成
        task.status = SubagentTaskStatus.COMPLETED
        
        # 发射任务完成事件
        event = TriggerEvent(
            event_type=EventType.CUSTOM,
            source='subagent-manager',
            data={
                'task_id': task.task_id,
                'status': 'completed',
                'result': task.result
            }
        )
        await self.trigger_manager.event_bus.emit(event)
    
    def get_task(self, task_id: str) -> Optional[SubagentTask]:
        """获取任务"""
        return self._tasks.get(task_id)
    
    def list_tasks(self, status: Optional[SubagentTaskStatus] = None) -> List[Dict]:
        """列出任务"""
        tasks = list(self._tasks.values())
        if status:
            tasks = [t for t in tasks if t.status == status]
        
        # 按优先级和创建时间排序
        tasks.sort(key=lambda t: (-t.priority, t.created_at))
        
        return [
            {
                'task_id': t.task_id,
                'description': t.description[:50] + '...' if len(t.description) > 50 else t.description,
                'status': t.status.value,
                'assigned_to': t.assigned_to,
                'priority': t.priority,
                'created_at': t.created_at
            }
            for t in tasks
        ]
    
    def get_queue_stats(self) -> Dict[str, int]:
        """获取队列统计"""
        stats = {}
        for status in SubagentTaskStatus:
            count = sum(1 for t in self._tasks.values() if t.status == status)
            stats[status.value] = count
        return stats
    
    def print_summary(self):
        """打印摘要"""
        stats = self.get_queue_stats()
        
        print("\n" + "=" * 80)
        print("🤖 Subagent Manager Summary")
        print("=" * 80)
        
        print(f"\nRegistered subagents: {len(self._subagents)}")
        for agent_id, agent in self._subagents.items():
            status_emoji = "🟢" if agent['status'] == 'idle' else "🔴"
            print(f"  {status_emoji} {agent_id} - {agent['status']}")
        
        print(f"\nTask stats:")
        for status, count in stats.items():
            print(f"  {status}: {count}")
        
        pending_tasks = self.list_tasks(SubagentTaskStatus.PENDING)
        if pending_tasks:
            print(f"\nPending tasks (top 5):")
            for i, task in enumerate(pending_tasks[:5], 1):
                print(f"  {i}. [{task['priority']}] {task['description']}")
        
        print("\n" + "=" * 80)


# 创建整合工作流
def create_integrated_workflows(
    engine: WorkflowEngine,
    subagent_manager: SubagentManager
):
    """创建整合的工作流"""
    
    # 工作流1：子代理任务创建和执行
    subagent_workflow = WorkflowDefinition(
        id="subagent-task-workflow",
        name="子代理任务工作流",
        description="创建子代理任务、分配、执行、审核的完整流程",
        version="1.0.0",
        trigger="When you need to delegate a task to a subagent with acceptance criteria",
        variables={
            "task_description": "",
            "acceptance_criteria": [],
            "priority": 50
        },
        on_failure="stop",
        steps=[
            WorkflowStep(
                id="create-task",
                name="创建任务",
                description="创建子代理任务",
                action="Create subagent task",
                tool="subagent_manager",
                inputs={
                    "action": "create_task",
                    "description": "${task_description}",
                    "acceptance_criteria": "${acceptance_criteria}",
                    "priority": "${priority}"
                }
            ),
            WorkflowStep(
                id="assign-task",
                name="分配任务",
                description="将任务分配给可用的子代理",
                action="Assign task to available subagent",
                tool="subagent_manager",
                inputs={
                    "action": "assign_task",
                    "task_id": "${step_create-task_output.task_id}"
                },
                depends_on=["create-task"]
            ),
            WorkflowStep(
                id="execute-task",
                name="执行任务",
                description="执行子代理任务",
                action="Execute subagent task",
                tool="subagent_manager",
                inputs={
                    "action": "execute_task",
                    "task_id": "${step_create-task_output.task_id}"
                },
                depends_on=["assign-task"]
            ),
            WorkflowStep(
                id="review-result",
                name="审核结果",
                description="审核任务执行结果",
                action="Review task result",
                tool="self-review",
                inputs={
                    "task_id": "${step_create-task_output.task_id}",
                    "result": "${step_execute-task_output.result}"
                },
                depends_on=["execute-task"]
            )
        ]
    )
    
    engine.register_workflow(subagent_workflow)
    logger.info("Registered integrated subagent workflow")
    
    return subagent_workflow


# 主整合系统
class IntegratedSystem:
    """整合系统：工作流 + 触发器 + 子代理"""
    
    def __init__(self):
        self.engine = create_engine()
        self.manager = create_manager()
        self.trigger_manager = create_trigger_manager(self.engine)
        self.subagent_manager = SubagentManager(self.engine, self.trigger_manager)
        
        # 创建整合工作流
        create_integrated_workflows(self.engine, self.subagent_manager)
        
        # 注册默认子代理
        self.subagent_manager.register_subagent("codex-agent", {
            'type': 'code',
            'capabilities': ['coding', 'testing', 'debugging']
        })
        
        self.subagent_manager.register_subagent("content-agent", {
            'type': 'content',
            'capabilities': ['writing', 'editing', 'summarizing']
        })
    
    async def start(self):
        """启动整合系统"""
        logger.info("Starting Integrated System...")
        await self.trigger_manager.start()
        logger.info("Integrated System started successfully!")
    
    async def stop(self):
        """停止整合系统"""
        logger.info("Stopping Integrated System...")
        await self.trigger_manager.stop()
        logger.info("Integrated System stopped!")
    
    def print_status(self):
        """打印系统状态"""
        print("\n" + "=" * 80)
        print("🚀 Integrated System Status")
        print("=" * 80)
        
        self.manager.print_workflow_summary()
        self.subagent_manager.print_summary()
        self.trigger_manager.print_trigger_summary()


# 便捷函数
def create_integrated_system() -> IntegratedSystem:
    """创建整合系统"""
    return IntegratedSystem()


# 主函数
if __name__ == "__main__":
    async def main():
        print("🤖 OpenClaw Integrated System")
        print("=" * 80)
        
        # 创建整合系统
        system = create_integrated_system()
        
        # 打印状态
        system.print_status()
        
        # 创建一个测试任务
        print("\nCreating test task...")
        task = system.subagent_manager.create_task(
            description="写一个Python计算器脚本，支持加减乘除",
            acceptance_criteria=[
                "支持加减乘除四种运算",
                "处理除数为0的异常",
                "支持整数和浮点数运算"
            ],
            priority=80
        )
        
        print(f"Created task: {task.task_id}")
        
        # 再次打印状态
        system.print_status()
        
        print("\n" + "=" * 80)
        print("Integrated System is ready!")
        print("=" * 80)
    
    asyncio.run(main())
