#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import subprocess
import sys

def test_calculator():
    test_cases = [
        ("1 + 2", "✅ 计算结果：1.0 + 2.0 = 3"),
        ("10.5 * 2", "✅ 计算结果：10.5 * 2.0 = 21"),
        ("8 / 0", "❌ 错误：除数不能为0"),
        ("10 - 3.5", "✅ 计算结果：10.0 - 3.5 = 6.5"),
        ("5 / 2", "✅ 计算结果：5.0 / 2.0 = 2.5"),
        ("a + 3", "❌ 错误：输入的不是有效的数字，请重新输入"),
        ("1 ^ 2", "❌ 错误：不支持的运算符，请使用 +、-、*、/"),
    ]
    
    print("[TEST] 开始测试计算器功能...")
    print("=" * 50)
    
    all_passed = True
    for input_expr, expected in test_cases:
        # 运行计算器并输入测试用例
        p = subprocess.Popen(
            [sys.executable, "calculator.py"],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            encoding='utf-8'
        )
        
        # 输入测试用例 + q 退出
        input_data = f"{input_expr}\nq\n"
        stdout, stderr = p.communicate(input=input_data)
        
        # 检查结果
        if expected in stdout:
            print(f"[PASS] 测试通过: {input_expr}")
        else:
            print(f"[FAIL] 测试失败: {input_expr}")
            print(f"       期望: {expected}")
            print(f"       实际: {stdout.strip()}")
            all_passed = False
    
    print("=" * 50)
    if all_passed:
        print("[OK] 所有测试通过！计算器功能正常")
        return 0
    else:
        print("[ERROR] 部分测试失败，请检查代码")
        return 1

if __name__ == "__main__":
    exit(test_calculator())
