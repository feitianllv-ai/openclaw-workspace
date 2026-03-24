#!/usr/bin/env python3
"""
批量扫描所有已安装技能的安全风险
"""
import os
import sys
from pathlib import Path

# 设置UTF-8编码
sys.stdout.reconfigure(encoding='utf-8')
sys.stderr.reconfigure(encoding='utf-8')

# 添加工作目录到路径
sys.path.append("C:\\Users\\Administrator\\.openclaw\\workspace")
from skill_vetter import SkillVetter

SKILLS_DIR = "C:\\Users\\Administrator\\.agents\\skills\\"

def main():
    skills_dir = Path(SKILLS_DIR)
    results = []
    risk_stats = {
        "低风险": 0,
        "中风险": 0,
        "高风险": 0,
        "极高风险": 0
    }
    
    print("开始批量扫描所有技能...\n")
    
    for skill_dir in skills_dir.iterdir():
        if skill_dir.is_dir():
            print(f"扫描中：{skill_dir.name}")
            try:
                vetter = SkillVetter(str(skill_dir))
                result = vetter.scan_skill()
                results.append(result)
                risk_stats[result["risk_level"]] += 1
                
                # 只输出高风险的即时提示
                if result["risk_level"] in ["高风险", "极高风险"]:
                    print(f"⚠️  {skill_dir.name}: {result['risk_level']} (风险值: {result['risk_score']})")
                    
            except Exception as e:
                print(f"❌ 扫描 {skill_dir.name} 失败: {e}")
    
    # 生成报告
    print("\n" + "="*50)
    print("📊 安全扫描完成，统计结果：")
    print(f"总技能数：{len(results)}")
    for level, count in risk_stats.items():
        emoji = "✅" if level == "低风险" else "⚡" if level == "中风险" else "🔴" if level == "高风险" else "💀"
        print(f"{emoji} {level}：{count} 个")
    
    print("\n" + "="*50)
    print("⚠️ 高风险技能列表：")
    for result in results:
        if result["risk_level"] in ["高风险", "极高风险"]:
            print(f"- {os.path.basename(result['skill_path'])}: 风险值 {result['risk_score']}")
            if result["findings"]:
                for finding in result["findings"][:3]:  # 只显示前3个风险点
                    print(f"  * {finding['description']}")
    
    # 保存详细报告
    report_path = "C:\\Users\\Administrator\\.openclaw\\workspace\\skills_security_report.md"
    with open(report_path, "w", encoding="utf-8") as f:
        f.write("# 技能安全审计报告\n\n")
        f.write(f"扫描时间：{os.popen('date /t').read().strip()} {os.popen('time /t').read().strip()}\n")
        f.write(f"总技能数：{len(results)}\n\n")
        
        f.write("## 风险统计\n")
        for level, count in risk_stats.items():
            f.write(f"- {level}：{count} 个\n")
        
        f.write("\n## 高风险技能详情\n")
        for result in results:
            if result["risk_level"] in ["高风险", "极高风险"]:
                f.write(f"\n### {os.path.basename(result['skill_path'])}\n")
                f.write(f"- 风险等级：{result['risk_level']}\n")
                f.write(f"- 风险评分：{result['risk_score']}\n")
                if result["findings"]:
                    f.write("- 风险点：\n")
                    for finding in result["findings"]:
                        f.write(f"  * [{finding['level']}] {finding['description']} (文件：{os.path.basename(finding['file'])})\n")
    
    print(f"\n📝 详细报告已保存到：{report_path}")
    print("✅ 全部扫描完成！")

if __name__ == "__main__":
    main()
