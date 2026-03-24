#!/usr/bin/env python3
"""
工作流调试工具
支持单步执行、断点设置、变量检查
"""

import json
import asyncio
import uuid
from pathlib import Path
from typing import Dict, List, Optional, Any, Callable
from datetime import datetime
import logging
from enum import Enum

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class DebugState(Enum):
    """调试状态"""
    IDLE = "idle"
    RUNNING = "running"
    PAUSED = "paused"
    STEP_OVER = "step_over"
    STEP_INTO = "step_into"
    STEP_OUT = "step_out"
    BREAKPOINT_HIT = "breakpoint_hit"
    COMPLETED = "completed"
    ERROR = "error"


class Breakpoint:
    """断点"""
    
    def __init__(self, step_name: str, condition: str = None):
        self.step_name = step_name
        self.condition = condition
        self.enabled = True
        self.hit_count = 0
        
    def should_break(self, variables: Dict = None) -> bool:
        """检查是否应该中断"""
        if not self.enabled:
            return False
            
        self.hit_count += 1
        
        if self.condition and variables:
            try:
                return eval(self.condition, {}, variables)
            except:
                return False
                
        return True


class CallFrame:
    """调用栈帧"""
    
    def __init__(self, workflow_name: str, step_name: str, variables: Dict):
        self.workflow_name = workflow_name
        self.step_name = step_name
        self.variables = variables.copy()
        self.created_at = datetime.now()
        
    def to_dict(self) -> Dict:
        """转换为字典"""
        return {
            "workflow_name": self.workflow_name,
            "step_name": self.step_name,
            "variables": self.variables,
            "created_at": self.created_at.isoformat()
        }


class WorkflowDebugger:
    """工作流调试器"""
    
    def __init__(self):
        self.state = DebugState.IDLE
        self.breakpoints: Dict[str, Breakpoint] = {}
        self.call_stack: List[CallFrame] = []
        self.current_variables: Dict = {}
        self.step_index: int = 0
        self.current_workflow: Dict = None
        self.execution_history: List[Dict] = []
        self.step_handlers: Dict[str, Callable] = {}
        
    def load_workflow(self, workflow: Dict):
        """加载工作流"""
        self.current_workflow = workflow
        self.state = DebugState.IDLE
        self.step_index = 0
        self.current_variables = workflow.get("context", {}).copy()
        self.call_stack.clear()
        logger.info(f"加载工作流: {workflow.get('name', 'unknown')}")
        
    def set_breakpoint(self, step_name: str, condition: str = None) -> Breakpoint:
        """设置断点"""
        breakpoint = Breakpoint(step_name, condition)
        self.breakpoints[step_name] = breakpoint
        logger.info(f"设置断点: {step_name}")
        return breakpoint
        
    def remove_breakpoint(self, step_name: str):
        """移除断点"""
        if step_name in self.breakpoints:
            del self.breakpoints[step_name]
            logger.info(f"移除断点: {step_name}")
            
    def enable_breakpoint(self, step_name: str):
        """启用断点"""
        if step_name in self.breakpoints:
            self.breakpoints[step_name].enabled = True
            
    def disable_breakpoint(self, step_name: str):
        """禁用断点"""
        if step_name in self.breakpoints:
            self.breakpoints[step_name].enabled = False
            
    def list_breakpoints(self) -> List[Dict]:
        """列出所有断点"""
        return [
            {
                "step_name": bp.step_name,
                "condition": bp.condition,
                "enabled": bp.enabled,
                "hit_count": bp.hit_count
            }
            for bp in self.breakpoints.values()
        ]
        
    async def run(self) -> Dict:
        """运行工作流（调试模式）"""
        if not self.current_workflow:
            raise ValueError("未加载工作流")
            
        self.state = DebugState.RUNNING
        steps = self.current_workflow.get("steps", [])
        
        logger.info("开始调试执行")
        
        try:
            while self.step_index < len(steps):
                step = steps[self.step_index]
                step_name = step.get("name", f"step_{self.step_index}")
                
                # 检查断点
                if step_name in self.breakpoints and self.state != DebugState.STEP_OVER:
                    bp = self.breakpoints[step_name]
                    if bp.should_break(self.current_variables):
                        self.state = DebugState.BREAKPOINT_HIT
                        logger.info(f"断点命中: {step_name}")
                        return self._get_current_state()
                        
                # 推送调用栈
                frame = CallFrame(
                    self.current_workflow.get("name", "unknown"),
                    step_name,
                    self.current_variables
                )
                self.call_stack.append(frame)
                
                # 记录执行历史
                self.execution_history.append({
                    "step_index": self.step_index,
                    "step_name": step_name,
                    "state": self.state.value,
                    "variables": self.current_variables.copy(),
                    "timestamp": datetime.now().isoformat()
                })
                
                # 执行步骤
                result = await self._execute_step(step)
                
                # 更新变量
                if result:
                    "output" in step:
                        self.current_variables[step_name] = step["output"]
                    if "result" in result:
                        self.current_variables[step_name] = result["result"]
                        
                # 根据状态决定下一步
                if self.state == DebugState.BREAKPOINT_HIT:
                    return self._get_current_state()
                elif self.state == DebugState.STEP_OVER:
                    self.step_index += 1
                    self.state = DebugState.RUNNING
                elif self.state == DebugState.PAUSED:
                    return self._get_current_state()
                else:
                    self.step_index += 1
                    
            self.state = DebugState.COMPLETED
            logger.info("执行完成")
            
            return {
                "status": "completed",
                "result": self.current_variables,
                "history": self.execution_history
            }
            
        except Exception as e:
            self.state = DebugState.ERROR
            logger.error(f"执行错误: {e}")
            return {
                "status": "error",
                "error": str(e),
                "step_index": self.step_index,
                "variables": self.current_variables
            }
            
    async def _execute_step(self, step: Dict) -> Dict:
        """执行单个步骤"""
        step_type = step.get("type", "default")
        
        # 调用注册的步骤处理器
        if step_type in self.step_handlers:
            return await self.step_handlers[step_type](step, self.current_variables)
        
        # 默认处理
        await asyncio.sleep(0.1)  # 模拟执行
        
        return {"success": True}
        
    def step_over(self):
        """单步执行（跳过子流程）"""
        if self.state in [DebugState.PAUSED, DebugState.BREAKPOINT_HIT]:
            self.state = DebugState.STEP_OVER
            logger.info("单步执行: step_over")
            
    def step_into(self):
        """单步执行（进入子流程）"""
        if self.state in [DebugState.PAUSED, DebugState.BREAKPOINT_HIT]:
            self.state = DebugState.STEP_INTO
            logger.info("单步执行: step_into")
            
    def step_out(self):
        """单步执行（跳出子流程）"""
        if self.state in [DebugState.PAUSED, DebugState.BREAKPOINT_HIT]:
            self.state = DebugState.STEP_OUT
            logger.info("单步执行: step_out")
            
    def pause(self):
        """暂停执行"""
        if self.state == DebugState.RUNNING:
            self.state = DebugState.PAUSED
            logger.info("暂停执行")
            
    def resume(self):
        """继续执行"""
        if self.state in [DebugState.PAUSED, DebugState.BREAKPOINT_HIT]:
            self.state = DebugState.RUNNING
            logger.info("继续执行")
            
    def stop(self):
        """停止执行"""
        self.state = DebugState.IDLE
        logger.info("停止执行")
        
    def get_variables(self) -> Dict:
        """获取当前变量"""
        return self.current_variables.copy()
        
    def get_call_stack(self) -> List[Dict]:
        """获取调用栈"""
        return [frame.to_dict() for frame in self.call_stack]
        
    def _get_current_state(self) -> Dict:
        """获取当前调试状态"""
        return {
            "state": self.state.value,
            "step_index": self.step_index,
            "variables": self.current_variables.copy(),
            "call_stack": self.get_call_stack(),
            "breakpoints": self.list_breakpoints()
        }
        
    def register_step_handler(self, step_type: str, handler: Callable):
        """注册步骤处理器"""
        self.step_handlers[step_type] = handler
        logger.info(f"注册步骤处理器: {step_type}")
        
    def get_execution_history(self) -> List[Dict]:
        """获取执行历史"""
        return self.execution_history.copy()


class WorkflowTestFramework:
    """工作流测试框架"""
    
    def __init__(self):
        self.test_cases: List[Dict] = []
        self.results: List[Dict] = {}
        
    def add_test_case(self, name: str, workflow: Dict, expected_output: Dict = None):
        """添加测试用例"""
        self.test_cases.append({
            "name": name,
            "workflow": workflow,
            "expected_output": expected_output,
            "mocks": {}
        })
        
    def add_mock(self, test_name: str, step_name: str, mock_data: Any):
        """添加 Mock"""
        for test in self.test_cases:
            if test["name"] == test_name:
                test["mocks"][step_name] = mock_data
                
    async def run_tests(self) -> Dict:
        """运行所有测试"""
        results = {
            "total": len(self.test_cases),
            "passed": 0,
            "failed": 0,
            "tests": []
        }
        
        for test_case in self.test_cases:
            result = await self._run_single_test(test_case)
            results["tests"].append(result)
            
            if result["passed"]:
                results["passed"] += 1
            else:
                results["failed"] += 1
                
        return results
        
    async def _run_single_test(self, test_case: Dict) -> Dict:
        """运行单个测试"""
        name = test_case["name"]
        workflow = test_case["workflow"]
        expected = test_case.get("expected_output")
        mocks = test_case.get("mocks", {})
        
        logger.info(f"运行测试: {name}")
        
        try:
            # 创建调试器
            debugger = WorkflowDebugger()
            debugger.load_workflow(workflow)
            
            # 注册 Mock 处理器
            for step_name, mock_data in mocks.items():
                async def mock_handler(step, variables):
                    return {"result": mock_data}
                debugger.register_step_handler(step_name, mock_handler)
                
            # 运行工作流
            result = await debugger.run()
            
            # 检查结果
            passed = True
            error_msg = None
            
            if result.get("status") == "error":
                passed = False
                error_msg = result.get("error")
            elif expected and result.get("result") != expected:
                passed = False
                error_msg = f"输出不匹配: 期望 {expected}, 得到 {result.get('result')}"
                
            logger.info(f"测试 {name}: {'通过' if passed else '失败'}")
            
            return {
                "name": name,
                "passed": passed,
                "error": error_msg,
                "result": result
            }
            
        except Exception as e:
            logger.error(f"测试异常: {name} - {e}")
            return {
                "name": name,
                "passed": False,
                "error": str(e),
                "result": None
            }


# 示例使用
if __name__ == "__main__":
    async def main():
        # 创建测试工作流
        test_workflow = {
            "name": "test_debug",
            "context": {"input": 42},
            "steps": [
                {"name": "step1", "type": "test", "output": "value1"},
                {"name": "step2", "type": "test", "output": "value2"},
                {"name": "step3", "type": "test", "output": "value3"}
            ]
        }
        
        # 创建调试器
        debugger = WorkflowDebugger()
        debugger.load_workflow(test_workflow)
        
        # 设置断点
        debugger.set_breakpoint("step2")
        
        # 运行到断点
        result = await debugger.run()
        print(f"\n在断点处停止:")
        print(f"  状态: {result['state']}")
        print(f"  变量: {result['variables']}")
        print(f"  调用栈: {len(result['call_stack'])} 帧")
        
        # 单步执行
        debugger.step_over()
        result = await debugger.run()
        print(f"\n单步执行后:")
        print(f"  状态: {result['status']}")
        print(f"  结果: {result['result']}")
        
        # 运行测试
        print(f"\n=== 运行测试 ===")
        framework = WorkflowTestFramework()
        framework.add_test_case("test_1", test_workflow, {"step1": "value1", "step2": "value2", "step3": "value3"})
        
        test_results = await framework.run_tests()
        print(f"测试结果: {test_results['passed']}/{test_results['total']} 通过")
        
    asyncio.run(main())
