#!/usr/bin/env python3
"""
OpenClaw Skill Vetter 安全审查工具
自动扫描技能安全风险，分级提示
"""
import os
import re
import json
from pathlib import Path

class SkillVetter:
    def __init__(self, skill_path):
        self.skill_path = Path(skill_path).resolve()
        self.risk_level = "低风险"
        self.risk_score = 0
        self.findings = []
        self.sensitive_patterns = [
            # 高风险操作
            (r"rm\s+-rf\s+/", "删除系统根目录文件", 100, "极高风险"),
            (r"dd\s+if=/dev/(zero|random)", "磁盘写入操作", 80, "高风险"),
            (r"(sudo|su)\s+", "获取管理员权限", 90, "极高风险"),
            (r"chmod\s+777", "设置777权限", 70, "高风险"),
            (r"chown\s+root:", "修改文件所有者为root", 80, "高风险"),
            
            # 敏感信息访问
            (r"(~|\\$HOME)/\.ssh", "访问SSH密钥目录", 90, "极高风险"),
            (r"(~|\\$HOME)/\.aws", "访问AWS配置", 80, "高风险"),
            (r"(~|\\$HOME)/\.gcp", "访问GCP配置", 80, "高风险"),
            (r"api[_-]key|token|secret|password", "访问敏感信息变量", 60, "中风险"),
            (r"MEMORY\.md|USER\.md|SOUL\.md|CONFIG\.json", "访问系统敏感配置文件", 95, "极高风险"),
            
            # 系统操作
            (r"exec\(|eval\(|system\(|subprocess\.|os\.system", "执行系统命令", 70, "高风险"),
            (r"os\.remove|os\.unlink|shutil\.rmtree", "删除文件操作", 50, "中风险"),
            (r"os\.chmod|os\.chown", "修改文件权限/所有者", 60, "中风险"),
            (r"socket\.|requests\.post|urllib\.request", "外部网络请求", 40, "中风险"),
            
            # 可疑操作
            (r"base64\.b64decode|base64\.b64encode", "Base64编解码（可能隐藏恶意代码）", 30, "低风险"),
            (r"__import__\(|importlib\.import_module", "动态导入模块", 40, "中风险"),
            (r"open\(.*,\s*['\"]w['\"]", "写入文件操作", 30, "低风险"),
        ]
    
    def scan_file(self, file_path):
        """扫描单个文件的风险"""
        try:
            with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                content = f.read()
            
            file_risk = 0
            file_findings = []
            
            for pattern, desc, score, level in self.sensitive_patterns:
                matches = re.findall(pattern, content, re.IGNORECASE)
                if matches:
                    count = len(matches)
                    file_risk += score * count
                    file_findings.append({
                        "file": str(file_path),
                        "pattern": pattern,
                        "description": desc,
                        "count": count,
                        "score": score * count,
                        "level": level
                    })
            
            return file_risk, file_findings
        except Exception as e:
            return 0, []
    
    def scan_skill(self):
        """扫描整个技能目录"""
        total_risk = 0
        all_findings = []
        
        # 扫描所有代码文件
        for ext in ['.py', '.sh', '.js', '.bash', '.ps1']:
            for file_path in self.skill_path.rglob(f"*{ext}"):
                if file_path.is_file():
                    risk, findings = self.scan_file(file_path)
                    total_risk += risk
                    all_findings.extend(findings)
        
        # 确定风险等级
        if total_risk >= 200:
            self.risk_level = "极高风险"
        elif total_risk >= 100:
            self.risk_level = "高风险"
        elif total_risk >= 50:
            self.risk_level = "中风险"
        else:
            self.risk_level = "低风险"
        
        self.risk_score = total_risk
        self.findings = all_findings
        
        return {
            "skill_path": str(self.skill_path),
            "risk_level": self.risk_level,
            "risk_score": self.risk_score,
            "findings": self.findings
        }
    
    def generate_report(self):
        """生成可读的审查报告"""
        report = f"# Skill Vetter 安全审查报告\n"
        report += f"技能路径：{self.skill_path}\n"
        report += f"风险等级：{self.risk_level}\n"
        report += f"风险评分：{self.risk_score}\n\n"
        
        if self.findings:
            report += "## 发现的风险点：\n"
            for finding in self.findings:
                report += f"- [{finding['level']}] {finding['description']} (文件：{os.path.basename(finding['file'])}, 次数：{finding['count']}, 风险值：{finding['score']})\n"
        else:
            report += "✅ 未发现安全风险\n"
        
        # 安全建议
        report += "\n## 安全建议：\n"
        if self.risk_level == "极高风险":
            report += "❌ 强烈建议不要安装此技能，存在严重安全隐患，可能窃取敏感信息或破坏系统。\n"
        elif self.risk_level == "高风险":
            report += "⚠️  高风险技能，安装前请仔细审查代码，确认没有恶意操作。\n"
        elif self.risk_level == "中风险":
            report += "⚡ 中风险技能，注意权限控制，不要授予不必要的权限。\n"
        else:
            report += "✅ 低风险技能，可以安全安装。\n"
        
        return report

# 示例使用
if __name__ == "__main__":
    import sys
    if len(sys.argv) != 2:
        print("使用方法：python skill_vetter.py <技能目录路径>")
        sys.exit(1)
    
    vetter = SkillVetter(sys.argv[1])
    result = vetter.scan_skill()
    print(vetter.generate_report())
    
    # 高风险退出码
    if result["risk_level"] in ["高风险", "极高风险"]:
        sys.exit(1)
