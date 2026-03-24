#!/usr/bin/env python3
# -*- coding: utf-8 -*-

def calculate(num1, operator, num2):
    """
    简单计算器函数，支持加减乘除运算
    :param num1: 第一个数字（float或int）
    :param operator: 运算符（+、-、*、/）
    :param num2: 第二个数字（float或int）
    :return: 计算结果或错误信息
    """
    try:
        num1 = float(num1)
        num2 = float(num2)
    except ValueError:
        return "[ERROR] 输入的不是有效的数字，请重新输入"
    
    if operator == '+':
        result = num1 + num2
    elif operator == '-':
        result = num1 - num2
    elif operator == '*':
        result = num1 * num2
    elif operator == '/':
        if num2 == 0:
            return "[ERROR] 除数不能为0"
        result = num1 / num2
    else:
        return "[ERROR] 不支持的运算符，请使用 +、-、*、/"
    
    # 处理整数结果，避免显示.0
    if result.is_integer():
        result = int(result)
    
    return f"[RESULT] {num1} {operator} {num2} = {result}"

def main():
    print("=" * 30)
    print("简易计算器")
    print("支持运算：+ 加 | - 减 | * 乘 | / 除")
    print("输入 q 退出程序")
    print("=" * 30)
    
    while True:
        print("\n请输入计算表达式（例如：1 + 2）：")
        user_input = input("> ").strip()
        
        if user_input.lower() == 'q':
            print("再见！")
            break
        
        # 分割输入
        parts = user_input.split()
        if len(parts) != 3:
            print("❌ 输入格式错误，请按照「数字 运算符 数字」的格式输入")
            continue
        
        num1, operator, num2 = parts
        result = calculate(num1, operator, num2)
        print(result)

if __name__ == "__main__":
    main()
