#!/usr/bin/env python3
"""
工作流调度引擎
支持工作流优先级队列、并发执行、超时处理、错误恢复
"""

import json
import asyncio
import uuid
from pathlib import Path
from typing import Dict, List, Optional, Any
from datetime import datetime, timedelta
import logging
from enum import Enum

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class WorkflowStatus(Enum):
    """工作流状态"""
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"
    TIMEOUT = "timeout"


class TaskPriorityQueue:
    """任务优先级队列"""
    
    def __init__(self):
        self.queue: List[tuple] = []
        
    def put(self, task: Dict, priority: int = 0):
        """添加任务到队列"""
        self.queue.append((priority, task))
        self.queue.sort(key=lambda x: x[0], reverse=True)
        
    def get(self) -> Optional[Dict]:
        """从队列获取任务"""
        if not self.queue:
            return None
        return self.queue.pop()[1]
        
    def size(self) -> int:
        """队列大小"""
        return len(self.queue)


class WorkflowScheduler:
    """工作流调度器"""
    
    def __init__(self, max_concurrent: int = 5):
        self.max_concurrent = max_concurrent
        self.queue = TaskPriorityQueuequisition()
        self.running_tasks: Dict[str, Dict] = {}

        self.completed_tasks: List[Dict] = []
        self.workflow_history: Dict[str, Dict] = {}
        
    async def submit_workflow(self, workflow: Dict, priority: int = 0) -> str:
        """提交工作流"""
        workflow_id = str(uuid.uuid4())
        
        workflow_task = {
            "id": workflow_id,
            "workflow": workflow,
            "status": WorkflowStatus.PENDING.value,
            "priority": priority,
            "created_at": datetime.now().isoformat(),
            "timeout": workflow.get("timeout", 300),  # 默认5分钟超时
            "max_retries": workflow.get("max_retries", 3),
            "retry_count": 0,
            "result": None,
            "error": None
        }
        
        self.queue.put(workflow_task, priority)
        logger.info(f"提交工作流: {workflow_id} (优先级: {priority})")
        
        # 保存到历史
        self.workflow_history[workflow_id] = workflow_task
        
        return workflow_id
        
    async def run_once(self) -> bool:
        """运行一次调度"""
        # 检查是否可以启动新任务
        if len(self.running_tasks) >= self.max_concurrent:
            return False
            
        # 获取下一个任务
        task = self.queue.get()
        if task is None:
            return False
            
        # 启动任务
        await self._execute_workflow(task)
        return True
        
    async def _execute_workflow(self, task: Dict):
        """执行工作流"""
        workflow_id = task["id"]
        task["status"] = WorkflowStatus.RUNNING.value
        task["started_at"] = datetime.now().isoformat()
        self.running_tasks[workflow_id] = task
        
        try:
            # 设置超时
            timeout = task["timeout"]
            
            # 执行工作流
            result = await asyncio.wait_for(
                self._run_workflow_steps(task["workflow"]),
                timeout=timeout
            )
            
            task["result"] = result
            task["status"] = WorkflowStatus.COMPLETED.value
            task["completed_at"] = datetime.now().isoformat()
            logger.info(f"工作流完成: {workflow_id}")
            
        except asyncio.TimeoutError:
            task["status"] = WorkflowStatus.TIMEOUT.value
            task["error"] = "Execution timeout"
            logger.error(f"工作流超时: {workflow_id}")
            
            # 重试
            if task["retry_count"] < task["max_retries"]:
                await self._retry_workflow(task)
                
        except Exception as e:
            task["status"] = WorkflowStatus.FAILED.value
            task["error"] = str(e)
            logger.error(f"工作流失败: {workflow_id} - {e}")
            
            # 重试
            if task["retry_count"] < task["max_retries"]:
                await self._retry_workflow(task)
                
        finally:
            # 从运行中移除
            if workflow_id in self.running_tasks:
                del self.running_tasks[workflow_id]
                
            self.completed_tasks.append(task)
            
    async def _run_workflow_steps(self, workflow: Dict) -> Dict:
        """运行工作流步骤"""
        steps = workflow.get("steps", [])
        context = workflow.get("context", {})
        
        for i, step in enumerate(steps):
            step_name = step.get("name", f"step_{i}")
            logger.info(f"执行步骤: {step_name}")
            
            # 模拟执行步骤
            await asyncio.sleep(0.1)
            
            # 更新上下文
            if "output" in step:
                context[step_name] = step["output"]
                
        return {
            "context": context,
            "steps_completed": len(steps)
        }
        
    async def _retry_workflow(self, task: Dict):
        """重试工作流"""
        task["retry_count"] += 1
        task["status"] = WorkflowStatus.PENDING.value
        
        # 重新加入队列，降低优先级
        original_priority = task["priority"]
        new_priority = max(original_priority - 10, 0)
        
        self.queue.put(task, new_priority)
        logger.info(f"重试工作流: {task['id']} (第{task['retry_count']}次)")
        
    def cancel_workflow(self, workflow_id: str) -> bool:
        """取消工作流"""
        # 从运行中取消
        if workflow_id in self.running_tasks:
            task = self.running_tasks[workflow_id]
            task["status"] = WorkflowStatus.CANCELLED.value
            task["cancelled_at"] = datetime.now().isoformat()
            del self.running_tasks[workflow_id]
            logger.info(f"取消工作流: {workflow_id}")
            return True
            
        # 从队列中取消（简化处理）
        return False
        
    def get_workflow_status(self, workflow_id: str) -> Optional[Dict]:
        """获取工作流状态"""
       
        
        if workflow_id in self.running_tasks:
            return self.running_tasks[workflow_id]
            
        for task in self.completed_tasks:
            if task["id"] == workflow_id:
                return task
                
        return None
        
    async def run_forever(self):
        """持续运行调度器"""
        logger.info("工作流调度器启动")
        
        while True:
            try:
                await self.run_once()
                await asyncio.sleep(0.1)  # 避免CPU占用过高
            except KeyboardInterrupt:
                logger.info("调度器停止")
                break
            except Exception as e:
                logger.error(f"调度器错误: {e}")
                await asyncio.sleep(1)


class WorkflowMonitor:
    """工作流监控"""
    
    def __init__(self, scheduler: WorkflowScheduler):
        self.scheduler = scheduler
        self.metrics = {
            "total_submitted": 0,
            "total_completed": 0,
            "total_failed": 0,
            "total_timeout": 0,
            "average_duration": 0
        }
        
    def update_metrics(self):
        """更新指标"""
        completed = self.scheduler.completed_tasks
        
        self.metrics["total_submitted"] = len(self.scheduler.workflow_history)
        self.metrics["total_completed"] = len([t for t in completed if t["status"] == WorkflowStatus.COMPLETED.value])
        self.metrics["total_failed"] = len([t for t in completed if t["status"] == WorkflowStatus.FAILED.value])
        self.metrics["total_timeout"] = len([t for t in completed if t["status"] == WorkflowStatus.TIMEOUT.value])
        
        # 计算平均执行时间
        durations = []
        for task in completed:
            if "started_at" in task and "completed_at" in task:
                start = datetime.fromisoformat(task["started_at"])
                end = datetime.fromisoformat(task["completed_at"])
                durations.append((end - start).total_seconds())
                
        if durations:
            self.metrics["average_duration"] = sum(durations) / len(durations)
            
    def get_status(self) -> Dict:
        """获取监控状态"""
        self.update_metrics()
        
        return {
            "metrics": self.metrics,
            "running_count": len(self.scheduler.running_tasks),
            "queue_size": self.scheduler.queue.size(),
            "completed_count": len(self.scheduler.completed_tasks)
        }


# 示例使用
if __name__ == "__main__":
    async def main():
        scheduler = WorkflowScheduler(max_concurrent=2)
        monitor = WorkflowMonitor(scheduler)
        
        # 提交示例工作流
        workflow1 = {
            "name": "test_workflow_1",
            "steps": [
                {"name": "step1", "action": "echo", "output": "hello"},
                {"name": "step2", "action": "echo", "output": "world"}
            ],
            "context": {},
            "timeout": 10
        }
        
        workflow2 = {
            "name": "test_workflow_2",
            "steps": [
                {"name": "step1", "action": "test", "output": "test"}
            ],
            "context": {},
            "timeout": 5
        }
        
        # 提交工作流
        id1 = await scheduler.submit_workflow(workflow1, priority=10)
        id2 = await scheduler.submit_workflow(workflow2, priority=5)
        
        # 运行几次
        for _ in range(5):
            await scheduler.run_once()
            await asyncio.sleep(0.2)
            
        # 查看状态
        status1 = scheduler.get_workflow_status(id1)
        status2 = scheduler.get_workflow_status(id2)
        
        print(f"\n工作流1状态: {status1['status']}")
        print(f"工作流2状态: {status2['status']}")
        
        # 查看监控
        monitor_status = monitor.get_status()
        print(f"\n监控状态: {json.dumps(monitor_status, indent=2)}")
        
    asyncio.run(main())
