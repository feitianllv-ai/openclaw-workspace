#!/usr/bin/env python3
"""
Workflow Manager - 工作流管理工具
提供工作流的加载、执行、监控等功能
"""

import json
import asyncio
import logging
from pathlib import Path
from typing import Dict, List, Optional, Any
from workflow_engine import (
    WorkflowEngine,
    WorkflowDefinition,
    WorkflowResult,
    WorkflowStatus,
    create_engine
)


# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger('workflow-manager')


class WorkflowManager:
    """工作流管理器"""
    
    def __init__(self, workflows_dir: Optional[str] = None):
        self.engine = create_engine()
        self.workflows_dir = Path(workflows_dir) if workflows_dir else None
        self._execution_history: List[WorkflowResult] = []
    
    def discover_workflows(self, directory: str) -> List[str]:
        """发现目录中的工作流文件"""
        dir_path = Path(directory)
        if not dir_path.exists():
            logger.warning(f"Directory not found: {directory}")
            return []
        
        workflow_files = []
        for json_file in dir_path.glob("**/*.json"):
            try:
                with open(json_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    if 'workflows' in data or 'id' in data:
                        workflow_files.append(str(json_file))
                        logger.info(f"Found workflow file: {json_file}")
            except Exception as e:
                logger.debug(f"Skipping {json_file}: {e}")
        
        return workflow_files
    
    def load_workflows_from_file(self, json_path: str) -> List[WorkflowDefinition]:
        """从文件加载工作流"""
        with open(json_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        loaded_workflows = []
        
        if 'workflows' in data:
            # 批量加载
            for workflow_data in data['workflows']:
                try:
                    workflow = self._load_single_workflow(workflow_data)
                    loaded_workflows.append(workflow)
                except Exception as e:
                    logger.error(f"Failed to load workflow: {e}")
        elif 'id' in data:
            # 单个工作流
            workflow = self._load_single_workflow(data)
            loaded_workflows.append(workflow)
        
        return loaded_workflows
    
    def _load_single_workflow(self, data: Dict[str, Any]) -> WorkflowDefinition:
        """加载单个工作流"""
        from workflow_engine import WorkflowStep
        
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
        
        self.engine.register_workflow(workflow)
        logger.info(f"Loaded workflow: {workflow.name} ({workflow.id})")
        return workflow
    
    def load_all_workflows(self, directory: Optional[str] = None) -> int:
        """加载所有工作流"""
        target_dir = directory or str(self.workflows_dir)
        if not target_dir:
            logger.warning("No workflows directory specified")
            return 0
        
        workflow_files = self.discover_workflows(target_dir)
        total_loaded = 0
        
        for workflow_file in workflow_files:
            try:
                workflows = self.load_workflows_from_file(workflow_file)
                total_loaded += len(workflows)
            except Exception as e:
                logger.error(f"Failed to load workflows from {workflow_file}: {e}")
        
        logger.info(f"Loaded {total_loaded} workflows in total")
        return total_loaded
    
    async def execute_workflow(
        self,
        workflow_id: str,
        inputs: Optional[Dict[str, Any]] = None
    ) -> WorkflowResult:
        """执行工作流"""
        logger.info(f"Executing workflow: {workflow_id}")
        result = await self.engine.execute_workflow(workflow_id, inputs)
        self._execution_history.append(result)
        return result
    
    def list_workflows(self) -> List[Dict[str, Any]]:
        """列出所有已加载的工作流"""
        workflows = self.engine.list_workflows()
        return [
            {
                'id': wf.id,
                'name': wf.name,
                'description': wf.description,
                'version': wf.version,
                'trigger': wf.trigger,
                'step_count': len(wf.steps)
            }
            for wf in workflows
        ]
    
    def get_workflow_info(self, workflow_id: str) -> Optional[Dict[str, Any]]:
        """获取工作流详细信息"""
        workflow = self.engine.get_workflow(workflow_id)
        if not workflow:
            return None
        
        return {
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
                    'depends_on': step.depends_on,
                    'retry_on_failure': step.retry_on_failure
                }
                for step in workflow.steps
            ]
        }
    
    def get_execution_history(self, limit: int = 10) -> List[Dict[str, Any]]:
        """获取执行历史"""
        history = self._execution_history[-limit:]
        return [
            {
                'workflow_id': result.workflow_id,
                'status': result.status.value,
                'started_at': result.started_at,
                'completed_at': result.completed_at,
                'duration': result.duration,
                'error': result.error
            }
            for result in history
        ]
    
    def print_workflow_summary(self):
        """打印工作流摘要"""
        workflows = self.list_workflows()
        
        print("\n" + "=" * 80)
        print("Workflow Summary")
        print("=" * 80)
        
        if not workflows:
            print("No workflows loaded.")
        else:
            for wf in workflows:
                print(f"\n📋 {wf['name']} ({wf['id']})")
                print(f"   Version: {wf['version']}")
                print(f"   Description: {wf['description']}")
                print(f"   Steps: {wf['step_count']}")
                if wf['trigger']:
                    print(f"   Trigger: {wf['trigger']}")
        
        print("\n" + "=" * 80)


# 便捷函数
def create_manager(workflows_dir: Optional[str] = None) -> WorkflowManager:
    """创建工作流管理器"""
    return WorkflowManager(workflows_dir)


# 主函数
if __name__ == "__main__":
    import sys
    
    async def main():
        print("OpenClaw Workflow Manager")
        print("=" * 80)
        
        # 创建管理器
        manager = create_manager()
        
        # 加载示例工作流
        if len(sys.argv) > 1:
            workflow_file = sys.argv[1]
            print(f"Loading workflows from: {workflow_file}")
            manager.load_workflows_from_file(workflow_file)
        else:
            # 尝试加载当前目录的工作流
            example_file = Path(__file__).parent / "example_workflows.json"
            if example_file.exists():
                print(f"Loading example workflows from: {example_file}")
                manager.load_workflows_from_file(str(example_file))
        
        # 打印摘要
        manager.print_workflow_summary()
        
        # 交互模式
        print("\nAvailable commands:")
        print("  list     - List all workflows")
        print("  info <id> - Show workflow details")
        print("  run <id>  - Execute a workflow")
        print("  history   - Show execution history")
        print("  quit      - Exit")
        
        while True:
            try:
                cmd = input("\n> ").strip().lower()
                
                if not cmd:
                    continue
                
                if cmd == 'quit' or cmd == 'exit':
                    print("Goodbye!")
                    break
                
                elif cmd == 'list':
                    manager.print_workflow_summary()
                
                elif cmd.startswith('info '):
                    workflow_id = cmd[5:].strip()
                    info = manager.get_workflow_info(workflow_id)
                    if info:
                        print("\n" + json.dumps(info, ensure_ascii=False, indent=2))
                    else:
                        print(f"Workflow not found: {workflow_id}")
                
                elif cmd.startswith('run '):
                    workflow_id = cmd[4:].strip()
                    workflow = manager.engine.get_workflow(workflow_id)
                    if not workflow:
                        print(f"Workflow not found: {workflow_id}")
                        continue
                    
                    # 收集输入
                    inputs = {}
                    if workflow.variables:
                        print("\nEnter workflow inputs (press Enter to skip):")
                        for key, default_value in workflow.variables.items():
                            value = input(f"  {key} [{default_value}]: ").strip()
                            if value:
                                inputs[key] = value
                            else:
                                inputs[key] = default_value
                    
                    # 执行工作流
                    print(f"\nExecuting workflow: {workflow_id}...")
                    result = await manager.execute_workflow(workflow_id, inputs)
                    
                    print(f"\nResult: {result.status.value}")
                    if result.duration:
                        print(f"Duration: {result.duration:.2f}s")
                    if result.output:
                        print(f"Output: {result.output}")
                    if result.error:
                        print(f"Error: {result.error}")
                
                elif cmd == 'history':
                    history = manager.get_execution_history()
                    if not history:
                        print("No execution history.")
                    else:
                        print("\nExecution History:")
                        for entry in history:
                            status_emoji = {
                                'completed': '✅',
                                'failed': '❌',
                                'running': '🔄',
                                'pending': '⏳'
                            }.get(entry['status'], '❓')
                            print(f"  {status_emoji} {entry['workflow_id']} - {entry['status']}")
                            if entry['duration']:
                                print(f"      Duration: {entry['duration']:.2f}s")
                
                else:
                    print(f"Unknown command: {cmd}")
            
            except KeyboardInterrupt:
                print("\nGoodbye!")
                break
            except Exception as e:
                print(f"Error: {e}")
    
    # 运行
    asyncio.run(main())
