#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import requests
import json
import os
from typing import List

def run_subagent(task: str, acceptance_criteria: List[str]) -> str:
    """
    运行子代理任务，自动按照验收标准执行
    :param task: 任务描述，越具体越好
    :param acceptance_criteria: 验收标准列表，每个标准是一个字符串
    :return: 任务执行结果
    """
    prompt = f"""
你是一个专业的代码/任务执行助手，严格按照以下要求执行：
1. 仔细理解任务：{task}
2. 必须完全满足所有验收标准：{json.dumps(acceptance_criteria, ensure_ascii=False)}
3. 输出结果要直接可用，不需要多余的解释，代码要能直接运行
4. 完成后在最后单独一行输出【验收完成】作为结束标记
5. 禁止输出任何和任务无关的内容
"""
    
    headers = {
        "Authorization": "Bearer 3523009b-0fe4-484b-8d95-c6b469cf227b",
        "Content-Type": "application/json"
    }
    
    data = {
        "model": "ep-20250401183559-82qzv",
        "messages": [{"role": "user", "content": prompt}],
        "temperature": 0.3,
        "max_tokens": 2000
    }
    
    try:
        response = requests.post(
            "https://ark.cn-beijing.volces.com/api/v3/chat/completions",
            headers=headers,
            json=data,
            timeout=60
        )
        response.raise_for_status()
        result = response.json()["choices"][0]["message"]["content"]
        return result
    except Exception as e:
        return f"❌ 任务执行失败: {str(e)}"

# 测试用例
if __name__ == "__main__":
    print("[TEST] 开始测试子代理调度器...")
    print("任务：写一个Python计算器脚本")
    print("验收标准：['支持加减乘除', '处理除数为0异常', '支持浮点数运算']")
    print("="*50)
    
    result = run_subagent(
        task="写一个Python计算器脚本，命令行交互",
        acceptance_criteria=[
            "支持加减乘除四种运算",
            "处理除数为0的异常，给出友好提示",
            "支持整数和浮点数运算",
            "命令行交互友好，输入q可以退出"
        ]
    )
    
    print(result)
    print("="*50)
    
    if "验收完成" in result:
        print("[OK] 测试通过！子代理调度器正常工作")
    else:
        print("[WARN] 测试警告：没有找到验收完成标记")
