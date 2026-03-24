import requests
import json

headers = {
    "Authorization": "Bearer 3523009b-0fe4-484b-8d95-c6b469cf227b",
    "Content-Type": "application/json"
}

data = {
    "model": "ep-20250401183559-82qzv",
    "messages": [{"role": "user", "content": "输出Hello World，只返回这四个字，不要其他内容"}],
    "temperature": 0.1,
    "max_tokens": 10
}

try:
    response = requests.post(
        "https://ark.cn-beijing.volces.com/api/v3/chat/completions",
        headers=headers,
        json=data,
        timeout=30
    )
    print(f"状态码: {response.status_code}")
    print(f"响应内容: {response.text}")
    if response.status_code == 200:
        result = response.json()["choices"][0]["message"]["content"]
        print(f"API调用成功，返回: {result}")
    else:
        print("API调用失败")
except Exception as e:
    print(f"连接错误: {str(e)}")
