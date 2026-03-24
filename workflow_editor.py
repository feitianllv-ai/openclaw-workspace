#!/usr/bin/env python3
"""
Workflow Editor - 工作流编辑器基础版
提供交互式命令行界面来创建和编辑工作流
"""

import json
import sys
from typing import Dict, List, Optional, Any
from pathlib import Path
from workflow_engine import WorkflowStep, WorkflowDefinition
from workflow_manager import WorkflowManager


class WorkflowEditor:
    """工作流编辑器"""
    
    def __init__(self, manager: Optional[WorkflowManager] = None):
        self.manager = manager or WorkflowManager()
        self.current_workflow: Optional[WorkflowDefinition] = None
        self.undo_stack: List[Dict] = []
    
    def print_menu(self):
        """打印主菜单"""
        print("\n" + "=" * 80)
        print("🎨 Workflow Editor - 工作流编辑器")
        print("=" * 80)
        
        if self.current_workflow:
            print(f"\n📋 当前工作流: {self.current_workflow.name} ({self.current_workflow.id})")
            print(f"   步骤数: {len(self.current_workflow.steps)}")
        
        print("\n主菜单:")
        print("  1. 创建新工作流")
        print("  2. 加载现有工作流")
        print("  3. 编辑当前工作流")
        print("  4. 添加步骤")
        print("  5. 编辑步骤")
        print("  6. 删除步骤")
        print("  7. 重新排序步骤")
        print("  8. 预览工作流")
        print("  9. 保存工作流")
        print("  10. 测试工作流")
        print("  11. 列出所有工作流")
        print("  u. 撤销")
        print("  q. 退出")
    
    def create_new_workflow(self):
        """创建新工作流"""
        print("\n--- 创建新工作流 ---")
        
        workflow_id = input("工作流ID (kebab-case): ").strip()
        if not workflow_id:
            print("工作流ID不能为空！")
            return
        
        name = input("工作流名称: ").strip() or workflow_id
        description = input("工作流描述: ").strip()
        version = input("版本号 [1.0.0]: ").strip() or "1.0.0"
        trigger = input("触发条件 (可选): ").strip()
        
        # 保存当前状态用于撤销
        if self.current_workflow:
            self._save_undo_point()
        
        self.current_workflow = WorkflowDefinition(
            id=workflow_id,
            name=name,
            description=description,
            version=version,
            trigger=trigger,
            steps=[],
            variables={},
            on_failure="stop"
        )
        
        print(f"✅ 工作流 '{name}' 创建成功！")
    
    def load_workflow(self):
        """加载现有工作流"""
        print("\n--- 加载工作流 ---")
        
        workflows = self.manager.list_workflows()
        if not workflows:
            print("没有已加载的工作流！")
            return
        
        print("\n可用工作流:")
        for i, wf in enumerate(workflows, 1):
            print(f"  {i}. {wf['name']} ({wf['id']})")
        
        choice = input("\n选择工作流编号: ").strip()
        try:
            index = int(choice) - 1
            if 0 <= index < len(workflows):
                workflow_id = workflows[index]['id']
                workflow = self.manager.engine.get_workflow(workflow_id)
                if workflow:
                    # 保存当前状态用于撤销
                    self._save_undo_point()
                    self.current_workflow = workflow
                    print(f"✅ 工作流 '{workflow.name}' 加载成功！")
            else:
                print("无效的选择！")
        except ValueError:
            print("请输入有效的数字！")
    
    def edit_workflow(self):
        """编辑工作流基本信息"""
        if not self.current_workflow:
            print("请先创建或加载一个工作流！")
            return
        
        print("\n--- 编辑工作流信息 ---")
        print(f"当前工作流: {self.current_workflow.name}")
        
        # 保存当前状态用于撤销
        self._save_undo_point()
        
        name = input(f"名称 [{self.current_workflow.name}]: ").strip()
        if name:
            self.current_workflow.name = name
        
        description = input(f"描述 [{self.current_workflow.description}]: ").strip()
        if description:
            self.current_workflow.description = description
        
        version = input(f"版本 [{self.current_workflow.version}]: ").strip()
        if version:
            self.current_workflow.version = version
        
        trigger = input(f"触发条件 [{self.current_workflow.trigger or ''}]: ").strip()
        if trigger:
            self.current_workflow.trigger = trigger
        
        on_failure = input(f"失败策略 [stop/continue/rollback] [{self.current_workflow.on_failure}]: ").strip()
        if on_failure in ["stop", "continue", "rollback"]:
            self.current_workflow.on_failure = on_failure
        
        print("✅ 工作流信息更新成功！")
    
    def add_step(self):
        """添加步骤"""
        if not self.current_workflow:
            print("请先创建或加载一个工作流！")
            return
        
        print("\n--- 添加步骤 ---")
        
        step_id = input("步骤ID (kebab-case): ").strip()
        if not step_id:
            print("步骤ID不能为空！")
            return
        
        # 检查ID是否已存在
        if any(step.id == step_id for step in self.current_workflow.steps):
            print("步骤ID已存在！")
            return
        
        name = input("步骤名称: ").strip() or step_id
        description = input("步骤描述: ").strip()
        action = input("动作描述: ").strip()
        tool = input("工具名称 (可选): ").strip() or None
        
        # 输入参数
        inputs = {}
        print("\n输入参数 (输入空行结束):")
        while True:
            key = input("  参数名: ").strip()
            if not key:
                break
            value = input(f"  参数值 [{key}]: ").strip() or f"${{{key}}}"
            inputs[key] = value
        
        # 依赖关系
        depends_on = []
        if self.current_workflow.steps:
            print("\n可用的前置步骤:")
            for step in self.current_workflow.steps:
                print(f"  - {step.id}: {step.name}")
            
            deps = input("依赖的步骤ID (逗号分隔，可选): ").strip()
            if deps:
                depends_on = [d.strip() for d in deps.split(",")]
        
        # 重试设置
        retry_on_failure = input("失败重试次数 [0]: ").strip()
        retry_on_failure = int(retry_on_failure) if retry_on_failure else 0
        
        retry_delay = input("重试延迟秒数 [1]: ").strip()
        retry_delay = int(retry_delay) if retry_delay else 1
        
        # 保存当前状态用于撤销
        self._save_undo_point()
        
        step = WorkflowStep(
            id=step_id,
            name=name,
            description=description,
            action=action,
            tool=tool,
            inputs=inputs,
            depends_on=depends_on,
            retry_on_failure=retry_on_failure,
            retry_delay=retry_delay
        )
        
        self.current_workflow.steps.append(step)
        print(f"✅ 步骤 '{name}' 添加成功！")
    
    def edit_step(self):
        """编辑步骤"""
        if not self.current_workflow:
            print("请先创建或加载一个工作流！")
            return
        
        if not self.current_workflow.steps:
            print("当前工作流没有步骤！")
            return
        
        print("\n--- 编辑步骤 ---")
        print("可用步骤:")
        for i, step in enumerate(self.current_workflow.steps, 1):
            print(f"  {i}. {step.id}: {step.name}")
        
        choice = input("\n选择步骤编号: ").strip()
        try:
            index = int(choice) - 1
            if 0 <= index < len(self.current_workflow.steps):
                step = self.current_workflow.steps[index]
                
                # 保存当前状态用于撤销
                self._save_undo_point()
                
                print(f"\n编辑步骤: {step.name}")
                
                name = input(f"名称 [{step.name}]: ").strip()
                if name:
                    step.name = name
                
                description = input(f"描述 [{step.description}]: ").strip()
                if description:
                    step.description = description
                
                action = input(f"动作 [{step.action}]: ").strip()
                if action:
                    step.action = action
                
                tool = input(f"工具 [{step.tool or ''}]: ").strip()
                if tool:
                    step.tool = tool
                elif tool == "":
                    step.tool = None
                
                print("✅ 步骤信息更新成功！")
            else:
                print("无效的选择！")
        except ValueError:
            print("请输入有效的数字！")
    
    def delete_step(self):
        """删除步骤"""
        if not self.current_workflow:
            print("请先创建或加载一个工作流！")
            return
        
        if not self.current_workflow.steps:
            print("当前工作流没有步骤！")
            return
        
        print("\n--- 删除步骤 ---")
        print("可用步骤:")
        for i, step in enumerate(self.current_workflow.steps, 1):
            print(f"  {i}. {step.id}: {step.name}")
        
        choice = input("\n选择步骤编号: ").strip()
        try:
            index = int(choice) - 1
            if 0 <= index < len(self.current_workflow.steps):
                step = self.current_workflow.steps[index]
                confirm = input(f"确定要删除步骤 '{step.name}' 吗? (y/N): ").strip().lower()
                if confirm == 'y':
                    # 保存当前状态用于撤销
                    self._save_undo_point()
                    
                    # 删除步骤
                    del self.current_workflow.steps[index]
                    
                    # 清除对该步骤的依赖
                    for s in self.current_workflow.steps:
                        if step.id in s.depends_on:
                            s.depends_on.remove(step.id)
                    
                    print(f"✅ 步骤 '{step.name}' 删除成功！")
            else:
                print("无效的选择！")
        except ValueError:
            print("请输入有效的数字！")
    
    def reorder_steps(self):
        """重新排序步骤"""
        if not self.current_workflow:
            print("请先创建或加载一个工作流！")
            return
        
        if len(self.current_workflow.steps) < 2:
            print("步骤数量不足，无法排序！")
            return
        
        print("\n--- 重新排序步骤 ---")
        print("当前顺序:")
        for i, step in enumerate(self.current_workflow.steps, 1):
            print(f"  {i}. {step.id}: {step.name}")
        
        print("\n输入新的顺序 (用逗号分隔编号，例如: 3,1,2):")
        new_order = input("新顺序: ").strip()
        
        try:
            indices = [int(x.strip()) - 1 for x in new_order.split(",")]
            
            # 验证索引
            if len(indices) != len(self.current_workflow.steps):
                print("步骤数量不匹配！")
                return
            
            if any(i < 0 or i >= len(self.current_workflow.steps) for i in indices):
                print("无效的步骤编号！")
                return
            
            if len(set(indices)) != len(indices):
                print("有重复的步骤编号！")
                return
            
            # 保存当前状态用于撤销
            self._save_undo_point()
            
            # 重新排序
            self.current_workflow.steps = [self.current_workflow.steps[i] for i in indices]
            print("✅ 步骤重新排序成功！")
            
        except ValueError:
            print("请输入有效的数字！")
    
    def preview_workflow(self):
        """预览工作流"""
        if not self.current_workflow:
            print("请先创建或加载一个工作流！")
            return
        
        print("\n" + "=" * 80)
        print(f"📋 工作流预览: {self.current_workflow.name}")
        print("=" * 80)
        print(f"ID: {self.current_workflow.id}")
        print(f"版本: {self.current_workflow.version}")
        print(f"描述: {self.current_workflow.description}")
        if self.current_workflow.trigger:
            print(f"触发: {self.current_workflow.trigger}")
        print(f"失败策略: {self.current_workflow.on_failure}")
        
        if self.current_workflow.variables:
            print("\n📝 变量:")
            for key, value in self.current_workflow.variables.items():
                print(f"  {key} = {value}")
        
        print(f"\n🔄 步骤 ({len(self.current_workflow.steps)}):")
        for i, step in enumerate(self.current_workflow.steps, 1):
            status = "🔄"
            if step.depends_on:
                status = "⏳"
            print(f"\n  {i}. {status} {step.name} ({step.id})")
            print(f"     描述: {step.description}")
            print(f"     动作: {step.action}")
            if step.tool:
                print(f"     工具: {step.tool}")
            if step.inputs:
                print(f"     输入: {json.dumps(step.inputs, ensure_ascii=False)}")
            if step.depends_on:
                print(f"     依赖: {', '.join(step.depends_on)}")
            if step.retry_on_failure > 0:
                print(f"     重试: {step.retry_on_failure}次, 延迟{step.retry_delay}秒")
        
        print("\n" + "=" * 80)
    
    def save_workflow(self):
        """保存工作流"""
        if not self.current_workflow:
            print("请先创建或加载一个工作流！")
            return
        
        print("\n--- 保存工作流 ---")
        
        default_path = f"{self.current_workflow.id}.json"
        path = input(f"保存路径 [{default_path}]: ").strip() or default_path
        
        try:
            self.manager.engine.save_workflow_to_json(self.current_workflow.id, path)
            print(f"✅ 工作流已保存到: {path}")
        except Exception as e:
            print(f"❌ 保存失败: {e}")
    
    def test_workflow(self):
        """测试工作流"""
        if not self.current_workflow:
            print("请先创建或加载一个工作流！")
            return
        
        print("\n--- 测试工作流 ---")
        print("⚠️  注意: 测试工作流需要工具已正确注册")
        print("当前工作流可能无法完整执行，因为工具尚未连接")
        print("这只是一个结构验证测试\n")
        
        # 验证工作流结构
        errors = []
        
        # 检查步骤ID唯一性
        step_ids = [step.id for step in self.current_workflow.steps]
        if len(step_ids) != len(set(step_ids)):
            errors.append("步骤ID有重复")
        
        # 检查依赖关系
        for step in self.current_workflow.steps:
            for dep_id in step.depends_on:
                if dep_id not in step_ids:
                    errors.append(f"步骤 '{step.id}' 依赖不存在的步骤 '{dep_id}'")
        
        # 检查循环依赖
        # 这里可以实现更复杂的循环依赖检测
        
        if errors:
            print("❌ 工作流结构验证失败:")
            for error in errors:
                print(f"  - {error}")
        else:
            print("✅ 工作流结构验证通过！")
            print("工作流可以保存和使用。")
    
    def list_workflows(self):
        """列出所有工作流"""
        self.manager.print_workflow_summary()
    
    def _save_undo_point(self):
        """保存撤销点"""
        if self.current_workflow:
            # 序列化当前工作流
            import copy
            self.undo_stack.append(copy.deepcopy(self._workflow_to_dict()))
            # 限制撤销栈大小
            if len(self.undo_stack) > 20:
                self.undo_stack.pop(0)
    
    def undo(self):
        """撤销"""
        if not self.undo_stack:
            print("没有可撤销的操作！")
            return
        
        data = self.undo_stack.pop()
        self.current_workflow = self._dict_to_workflow(data)
        print("✅ 已撤销！")
    
    def _workflow_to_dict(self) -> Dict:
        """将工作流转换为字典"""
        return {
            'id': self.current_workflow.id,
            'name': self.current_workflow.name,
            'description': self.current_workflow.description,
            'version': self.current_workflow.version,
            'trigger': self.current_workflow.trigger,
            'variables': self.current_workflow.variables,
            'on_failure': self.current_workflow.on_failure,
            'steps': [
                {
                    'id': step.id,
                    'name': step.name,
                    'description': step.description,
                    'action': step.action,
                    'tool': step.tool,
                    'inputs': step.inputs,
                    'depends_on': step.depends_on,
                    'retry_on_failure': step.retry_on_failure,
                    'retry_delay': step.retry_delay
                }
                for step in self.current_workflow.steps
            ]
        }
    
    def _dict_to_workflow(self, data: Dict) -> WorkflowDefinition:
        """从字典恢复工作流"""
        from workflow_engine import WorkflowStep
        
        steps = [
            WorkflowStep(
                id=step_data['id'],
                name=step_data['name'],
                description=step_data.get('description', ''),
                action=step_data['action'],
                tool=step_data.get('tool'),
                inputs=step_data.get('inputs', {}),
                depends_on=step_data.get('depends_on', []),
                retry_on_failure=step_data.get('retry_on_failure', 0),
                retry_delay=step_data.get('retry_delay', 1)
            )
            for step_data in data['steps']
        ]
        
        return WorkflowDefinition(
            id=data['id'],
            name=data['name'],
            description=data.get('description', ''),
            version=data.get('version', '1.0.0'),
            steps=steps,
            trigger=data.get('trigger'),
            variables=data.get('variables', {}),
            on_failure=data.get('on_failure')
        )
    
    def run(self):
        """运行编辑器"""
        print("🎨 欢迎使用 Workflow Editor!")
        
        while True:
            self.print_menu()
            choice = input("\n请选择操作: ").strip().lower()
            
            if choice == 'q' or choice == 'quit' or choice == 'exit':
                print("👋 再见！")
                break
            elif choice == '1':
                self.create_new_workflow()
            elif choice == '2':
                self.load_workflow()
            elif choice == '3':
                self.edit_workflow()
            elif choice == '4':
                self.add_step()
            elif choice == '5':
                self.edit_step()
            elif choice == '6':
                self.delete_step()
            elif choice == '7':
                self.reorder_steps()
            elif choice == '8':
                self.preview_workflow()
            elif choice == '9':
                self.save_workflow()
            elif choice == '10':
                self.test_workflow()
            elif choice == '11':
                self.list_workflows()
            elif choice == 'u':
                self.undo()
            elif choice == '':
                continue
            else:
                print(f"未知的选择: {choice}")


def main():
    """主函数"""
    manager = WorkflowManager()
    
    # 尝试加载示例工作流
    example_file = Path(__file__).parent / "example_workflows.json"
    if example_file.exists():
        manager.load_workflows_from_file(str(example_file))
    
    editor = WorkflowEditor(manager)
    editor.run()


if __name__ == "__main__":
    main()
