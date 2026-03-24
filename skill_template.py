#!/usr/bin/env python3
"""
OpenClaw 技能模板自动生成器
根据自然语言描述自动生成技能骨架
"""
import os
import json
from datetime import datetime

class SkillGenerator:
    def __init__(self, description, author="OpenClaw AI"):
        self.description = description
        self.author = author
        self.created_at = datetime.now().isoformat()
        self.skill_name = self._generate_skill_name()
        self.skill_id = self.skill_name.lower().replace(" ", "-")
    
    def _generate_skill_name(self):
        """从描述中生成技能名称"""
        # 简单实现，后续可以用AI优化
        if "天气" in self.description and "发送" in self.description:
            return "每日天气预报推送"
        elif "笔记" in self.description and "记录" in self.description:
            return "智能笔记助手"
        elif "翻译" in self.description:
            return "多语言翻译助手"
        else:
            return "自定义技能"
    
    def generate_skill_md(self):
        """生成SKILL.md文档"""
        metadata = '{{"openclaw": {{"emoji": "🔧", "requires": {{"bins": []}}}}}}'
        return f"""---
name: {self.skill_id}
description: {self.description}
metadata: {metadata}
---

# {self.skill_name}

{self.description}

## 使用方法
直接描述你的需求即可，系统会自动处理。

## 触发关键词
- 自动触发：满足条件时自动运行
- 手动触发：@{self.skill_id} 或 包含相关关键词
"""
    
    def generate_script(self):
        """生成技能处理脚本"""
        return f"""#!/usr/bin/env python3
\"\"\"
{self.skill_name}
{self.description}
生成时间：{self.created_at}
作者：{self.author}
\"\"\"
import sys
import json

def main():
    # 获取输入
    input_data = json.loads(sys.stdin.read()) if sys.stdin.isatty() else {{}}
    
    # 业务逻辑实现
    result = {{
        "status": "success",
        "message": "{self.skill_name} 执行成功",
        "data": {{}}
    }}
    
    # 输出结果
    print(json.dumps(result, ensure_ascii=False))

if __name__ == "__main__":
    main()
"""
    
    def generate_meta_json(self):
        """生成元数据配置"""
        return json.dumps({
            "id": self.skill_id,
            "name": self.skill_name,
            "description": self.description,
            "author": self.author,
            "created_at": self.created_at,
            "version": "1.0.0",
            "triggers": [],
            "dependencies": []
        }, ensure_ascii=False, indent=2)
    
    def save_skill(self, output_dir="~/.agents/skills/"):
        """保存生成的技能文件"""
        skill_dir = os.path.expanduser(os.path.join(output_dir, self.skill_id))
        os.makedirs(skill_dir, exist_ok=True)
        
        # 保存SKILL.md
        with open(os.path.join(skill_dir, "SKILL.md"), "w", encoding="utf-8") as f:
            f.write(self.generate_skill_md())
        
        # 保存处理脚本
        with open(os.path.join(skill_dir, "main.py"), "w", encoding="utf-8") as f:
            f.write(self.generate_script())
        os.chmod(os.path.join(skill_dir, "main.py"), 0o755)
        
        # 保存元数据
        with open(os.path.join(skill_dir, "meta.json"), "w", encoding="utf-8") as f:
            f.write(self.generate_meta_json())
        
        return skill_dir

# 示例使用
if __name__ == "__main__":
    generator = SkillGenerator("每天早上8点发送当天的天气预报到Telegram")
    skill_path = generator.save_skill()
    print(f"技能已生成到：{skill_path}")
