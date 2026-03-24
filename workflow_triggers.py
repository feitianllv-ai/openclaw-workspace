#!/usr/bin/env python3
"""
Workflow Triggers - 工作流触发器
支持定时触发（cron）和事件触发
"""

import asyncio
import logging
import json
import time
import re
from typing import Dict, List, Optional, Any, Callable
from dataclasses import dataclass, field
from enum import Enum
from datetime import datetime, timedelta
from pathlib import Path
from workflow_engine import WorkflowEngine, WorkflowResult, VariableContext


# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger('workflow-triggers')


class TriggerType(Enum):
    """触发器类型"""
    CRON = "cron"
    EVENT = "event"
    MANUAL = "manual"
    SCHEDULED = "scheduled"


class EventType(Enum):
    """事件类型"""
    FILE_CREATED = "file_created"
    FILE_MODIFIED = "file_modified"
    FILE_DELETED = "file_deleted"
    MESSAGE_RECEIVED = "message_received"
    SCHEDULE = "schedule"
    CUSTOM = "custom"


@dataclass
class TriggerEvent:
    """触发事件"""
    event_type: EventType
    source: str
    timestamp: float = field(default_factory=time.time)
    data: Dict[str, Any] = field(default_factory=dict)
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class TriggerDefinition:
    """触发器定义"""
    id: str
    name: str
    description: str
    trigger_type: TriggerType
    workflow_id: str
    enabled: bool = True
    config: Dict[str, Any] = field(default_factory=dict)
    condition: Optional[str] = None
    inputs: Dict[str, Any] = field(default_factory=dict)
    created_at: float = field(default_factory=time.time)
    last_triggered: Optional[float] = None
    trigger_count: int = 0


@dataclass
class CronSchedule:
    """Cron调度计划"""
    minute: str = "*"
    hour: str = "*"
    day_of_month: str = "*"
    month: str = "*"
    day_of_week: str = "*"
    
    @classmethod
    def from_string(cls, cron_expr: str) -> 'CronSchedule':
        """从cron表达式创建"""
        parts = cron_expr.strip().split()
        if len(parts) != 5:
            raise ValueError(f"Invalid cron expression: {cron_expr} (expected 5 parts)")
        
        return cls(
            minute=parts[0],
            hour=parts[1],
            day_of_month=parts[2],
            month=parts[3],
            day_of_week=parts[4]
        )
    
    def to_string(self) -> str:
        """转换为cron表达式"""
        return f"{self.minute} {self.hour} {self.day_of_month} {self.month} {self.day_of_week}"
    
    def should_trigger(self, dt: datetime) -> bool:
        """检查是否应该触发"""
        return (
            self._matches_field(self.minute, dt.minute) and
            self._matches_field(self.hour, dt.hour) and
            self._matches_field(self.day_of_month, dt.day) and
            self._matches_field(self.month, dt.month) and
            self._matches_field(self.day_of_week, dt.weekday())
        )
    
    def _matches_field(self, pattern: str, value: int) -> bool:
        """匹配字段"""
        if pattern == "*":
            return True
        
        # 处理范围 (e.g., 1-5)
        if "-" in pattern and "/" not in pattern:
            start, end = map(int, pattern.split("-"))
            return start <= value <= end
        
        # 处理步长 (e.g., */5)
        if pattern.startswith("*/"):
            step = int(pattern[2:])
            return value % step == 0
        
        # 处理列表 (e.g., 1,3,5)
        if "," in pattern:
            values = list(map(int, pattern.split(",")))
            return value in values
        
        # 精确匹配
        return int(pattern) == value
    
    def next_run(self, after: datetime) -> datetime:
        """计算下一次运行时间"""
        # 简化版本：从当前时间开始每分钟检查
        next_dt = after + timedelta(minutes=1)
        for _ in range(525600):  # 最多检查一年
            if self.should_trigger(next_dt):
                return next_dt
            next_dt += timedelta(minutes=1)
        raise ValueError("No next run found within a year")


class EventBus:
    """事件总线"""
    
    def __init__(self):
        self._subscribers: Dict[EventType, List[Callable]] = {}
        self._all_subscribers: List[Callable] = []
    
    def subscribe(self, event_type: EventType, callback: Callable):
        """订阅事件"""
        if event_type not in self._subscribers:
            self._subscribers[event_type] = []
        self._subscribers[event_type].append(callback)
        logger.info(f"Subscribed to {event_type}")
    
    def subscribe_all(self, callback: Callable):
        """订阅所有事件"""
        self._all_subscribers.append(callback)
        logger.info("Subscribed to all events")
    
    def unsubscribe(self, event_type: EventType, callback: Callable):
        """取消订阅"""
        if event_type in self._subscribers:
            if callback in self._subscribers[event_type]:
                self._subscribers[event_type].remove(callback)
                logger.info(f"Unsubscribed from {event_type}")
    
    async def emit(self, event: TriggerEvent):
        """发射事件"""
        logger.info(f"Emitting event: {event.event_type} from {event.source}")
        
        # 通知特定事件订阅者
        if event.event_type in self._subscribers:
            for callback in self._subscribers[event.event_type]:
                try:
                    if asyncio.iscoroutinefunction(callback):
                        await callback(event)
                    else:
                        callback(event)
                except Exception as e:
                    logger.error(f"Error in event subscriber: {e}")
        
        # 通知所有事件订阅者
        for callback in self._all_subscribers:
            try:
                if asyncio.iscoroutinefunction(callback):
                    await callback(event)
                else:
                    callback(event)
            except Exception as e:
                logger.error(f"Error in event subscriber: {e}")


class TriggerManager:
    """触发器管理器"""
    
    def __init__(self, engine: WorkflowEngine):
        self.engine = engine
        self.event_bus = EventBus()
        self._triggers: Dict[str, TriggerDefinition] = {}
        self._running = False
        self._cron_task: Optional[asyncio.Task] = None
        self._trigger_results: List[Dict] = []
    
    def register_trigger(self, trigger: TriggerDefinition):
        """注册触发器"""
        self._triggers[trigger.id] = trigger
        logger.info(f"Registered trigger: {trigger.name} ({trigger.id})")
        
        # 如果是事件触发器，订阅事件
        if trigger.trigger_type == TriggerType.EVENT:
            event_type = EventType(trigger.config.get('event_type', 'custom'))
            self.event_bus.subscribe(event_type, lambda e: self._handle_event_trigger(trigger, e))
    
    def unregister_trigger(self, trigger_id: str):
        """注销触发器"""
        if trigger_id in self._triggers:
            trigger = self._triggers[trigger_id]
            del self._triggers[trigger_id]
            logger.info(f"Unregistered trigger: {trigger.name} ({trigger_id})")
    
    def get_trigger(self, trigger_id: str) -> Optional[TriggerDefinition]:
        """获取触发器"""
        return self._triggers.get(trigger_id)
    
    def list_triggers(self) -> List[Dict[str, Any]]:
        """列出所有触发器"""
        return [
            {
                'id': t.id,
                'name': t.name,
                'description': t.description,
                'type': t.trigger_type.value,
                'workflow_id': t.workflow_id,
                'enabled': t.enabled,
                'last_triggered': t.last_triggered,
                'trigger_count': t.trigger_count
            }
            for t in self._triggers.values()
        ]
    
    async def start(self):
        """启动触发器管理器"""
        if self._running:
            logger.warning("Trigger manager is already running")
            return
        
        self._running = True
        logger.info("Starting trigger manager...")
        
        # 启动cron检查任务
        self._cron_task = asyncio.create_task(self._cron_loop())
        
        logger.info("Trigger manager started")
    
    async def stop(self):
        """停止触发器管理器"""
        if not self._running:
            return
        
        self._running = False
        logger.info("Stopping trigger manager...")
        
        if self._cron_task:
            self._cron_task.cancel()
            try:
                await self._cron_task
            except asyncio.CancelledError:
                pass
        
        logger.info("Trigger manager stopped")
    
    async def _cron_loop(self):
        """Cron循环"""
        logger.info("Cron loop started")
        
        while self._running:
            try:
                now = datetime.now()
                
                # 检查所有cron触发器
                for trigger in self._triggers.values():
                    if not trigger.enabled:
                        continue
                    
                    if trigger.trigger_type != TriggerType.CRON:
                        continue
                    
                    # 解析cron表达式
                    cron_expr = trigger.config.get('cron', '* * * * *')
                    try:
                        schedule = CronSchedule.from_string(cron_expr)
                        if schedule.should_trigger(now):
                            await self._trigger_workflow(trigger)
                    except Exception as e:
                        logger.error(f"Error checking cron trigger {trigger.id}: {e}")
                
                # 等待到下一分钟
                next_minute = (now + timedelta(minutes=1)).replace(second=0, microsecond=0)
                wait_seconds = (next_minute - datetime.now()).total_seconds()
                
                if wait_seconds > 0:
                    await asyncio.sleep(min(wait_seconds, 60))
            
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Error in cron loop: {e}")
                await asyncio.sleep(10)
    
    async def _handle_event_trigger(self, trigger: TriggerDefinition, event: TriggerEvent):
        """处理事件触发"""
        if not trigger.enabled:
            return
        
        # 检查条件
        if trigger.condition:
            # 这里可以实现条件判断逻辑
            pass
        
        # 合并事件数据到输入
        inputs = trigger.inputs.copy()
        inputs['event'] = {
            'type': event.event_type.value,
            'source': event.source,
            'timestamp': event.timestamp,
            'data': event.data
        }
        
        await self._trigger_workflow(trigger, inputs)
    
    async def _trigger_workflow(self, trigger: TriggerDefinition, inputs: Optional[Dict] = None):
        """触发工作流"""
        logger.info(f"Triggering workflow {trigger.workflow_id} via {trigger.name}")
        
        try:
            # 合并输入
            final_inputs = trigger.inputs.copy()
            if inputs:
                final_inputs.update(inputs)
            
            # 执行工作流
            result = await self.engine.execute_workflow(trigger.workflow_id, final_inputs)
            
            # 更新触发器统计
            trigger.last_triggered = time.time()
            trigger.trigger_count += 1
            
            # 记录结果
            self._trigger_results.append({
                'trigger_id': trigger.id,
                'workflow_id': trigger.workflow_id,
                'timestamp': time.time(),
                'status': result.status.value,
                'error': result.error
            })
            
            logger.info(f"Workflow {trigger.workflow_id} completed: {result.status.value}")
            
        except Exception as e:
            logger.error(f"Error triggering workflow {trigger.workflow_id}: {e}")
    
    def create_cron_trigger(
        self,
        trigger_id: str,
        name: str,
        description: str,
        workflow_id: str,
        cron_expr: str,
        inputs: Optional[Dict] = None,
        enabled: bool = True
    ) -> TriggerDefinition:
        """创建cron触发器"""
        trigger = TriggerDefinition(
            id=trigger_id,
            name=name,
            description=description,
            trigger_type=TriggerType.CRON,
            workflow_id=workflow_id,
            enabled=enabled,
            config={'cron': cron_expr},
            inputs=inputs or {}
        )
        self.register_trigger(trigger)
        return trigger
    
    def create_event_trigger(
        self,
        trigger_id: str,
        name: str,
        description: str,
        workflow_id: str,
        event_type: EventType,
        event_source: Optional[str] = None,
        inputs: Optional[Dict] = None,
        enabled: bool = True
    ) -> TriggerDefinition:
        """创建事件触发器"""
        trigger = TriggerDefinition(
            id=trigger_id,
            name=name,
            description=description,
            trigger_type=TriggerType.EVENT,
            workflow_id=workflow_id,
            enabled=enabled,
            config={
                'event_type': event_type.value,
                'event_source': event_source
            },
            inputs=inputs or {}
        )
        self.register_trigger(trigger)
        return trigger
    
    def save_triggers(self, file_path: str):
        """保存触发器到文件"""
        data = {
            'triggers': [
                {
                    'id': t.id,
                    'name': t.name,
                    'description': t.description,
                    'trigger_type': t.trigger_type.value,
                    'workflow_id': t.workflow_id,
                    'enabled': t.enabled,
                    'config': t.config,
                    'condition': t.condition,
                    'inputs': t.inputs,
                    'created_at': t.created_at,
                    'last_triggered': t.last_triggered,
                    'trigger_count': t.trigger_count
                }
                for t in self._triggers.values()
            ]
        }
        
        with open(file_path, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        
        logger.info(f"Saved {len(self._triggers)} triggers to {file_path}")
    
    def load_triggers(self, file_path: str):
        """从文件加载触发器"""
        if not Path(file_path).exists():
            logger.warning(f"Triggers file not found: {file_path}")
            return
        
        with open(file_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        for trigger_data in data.get('triggers', []):
            trigger = TriggerDefinition(
                id=trigger_data['id'],
                name=trigger_data['name'],
                description=trigger_data.get('description', ''),
                trigger_type=TriggerType(trigger_data['trigger_type']),
                workflow_id=trigger_data['workflow_id'],
                enabled=trigger_data.get('enabled', True),
                config=trigger_data.get('config', {}),
                condition=trigger_data.get('condition'),
                inputs=trigger_data.get('inputs', {}),
                created_at=trigger_data.get('created_at', time.time()),
                last_triggered=trigger_data.get('last_triggered'),
                trigger_count=trigger_data.get('trigger_count', 0)
            )
            self.register_trigger(trigger)
        
        logger.info(f"Loaded {len(data.get('triggers', []))} triggers from {file_path}")
    
    def print_trigger_summary(self):
        """打印触发器摘要"""
        triggers = self.list_triggers()
        
        print("\n" + "=" * 80)
        print("📋 Trigger Summary")
        print("=" * 80)
        
        if not triggers:
            print("No triggers registered.")
        else:
            for t in triggers:
                status = "✅" if t['enabled'] else "⏸️"
                print(f"\n  {status} {t['name']} ({t['id']})")
                print(f"     Type: {t['type']}")
                print(f"     Workflow: {t['workflow_id']}")
                print(f"     Triggered: {t['trigger_count']} times")
                if t['last_triggered']:
                    last_time = datetime.fromtimestamp(t['last_triggered']).strftime('%Y-%m-%d %H:%M:%S')
                    print(f"     Last: {last_time}")
        
        print("\n" + "=" * 80)


# 便捷函数
def create_trigger_manager(engine: WorkflowEngine) -> TriggerManager:
    """创建触发器管理器"""
    return TriggerManager(engine)


# 主函数
if __name__ == "__main__":
    import sys
    
    async def main():
        print("OpenClaw Workflow Triggers")
        print("=" * 80)
        
        # 创建引擎和触发器管理器
        from workflow_engine import create_engine
        engine = create_engine()
        manager = create_trigger_manager(engine)
        
        # 创建一些示例触发器
        print("\nCreating example triggers...")
        
        # 每分钟触发的示例
        manager.create_cron_trigger(
            trigger_id="heartbeat-cron",
            name="Heartbeat Check",
            description="Trigger workflow every minute",
            workflow_id="demo-workflow",
            cron_expr="* * * * *",
            inputs={'message': 'Heartbeat'}
        )
        
        # 事件触发器示例
        manager.create_event_trigger(
            trigger_id="file-watcher",
            name="File Watcher",
            description="Trigger workflow when file changes",
            workflow_id="demo-workflow",
            event_type=EventType.FILE_MODIFIED,
            inputs={'message': 'File changed'}
        )
        
        manager.print_trigger_summary()
        
        print("\nTrigger manager ready!")
        print("Use TriggerManager in your code to manage triggers.")
    
    asyncio.run(main())
