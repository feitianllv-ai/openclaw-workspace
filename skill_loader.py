#!/usr/bin/env python3
"""
技能按需加载器
支持从 skill.json 加载元数据，延迟加载机制
"""

import json
import os
import sys
import importlib.util
from pathlib import Path
from typing import Dict, List, Optional, Any
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class SkillLoader:
    """技能加载器"""
    
    def __init__(self, skills_root: str = None):
        if skills_root is None:
            # 默认技能目录
            skills_root = os.path.join(
                os.path.dirname(os.path.dirname(__file__)),
                ".agents", "skills"
            )
        self.skills_root = Path(skills_root)
        self.loaded_skills: Dict[str, Dict] = {}
        self.skill_metadata: Dict[str, Dict] = {}
        
    def load_metadata(self, skill_name: str) -> Optional[Dict]:
        """加载技能元数据"""
        skill_path = self.skills_root / skill_name / "skill.json"
        
        if not skill_path.exists():
            logger.warning(f"技能元数据不存在: {skill_path}")
            return None
            
        try:
            with open(skill_path, 'r', encoding='utf-8') as f:
                metadata = json.load(f)
            self.skill_metadata[skill_name] = metadata
            logger.info(f"加载技能元数据: {skill_name}")
            return metadata
        except Exception as e:
            logger.error(f"加载元数据失败 {skill_name}: {e}")
            return None
            
    def check_dependencies(self, metadata: Dict) -> bool:
        """检查依赖是否满足"""
        dependencies = metadata.get("dependencies", {})
        
        # 检查二进制依赖
        binaries = dependencies.get("binaries", [])
        for binary in binaries:
            if not self._check_binary(binary):
                logger.warning(f"二进制依赖缺失: {binary}")
                # 这里可以自动安装或提示用户
                
        # 检查 Python 包
        python_packages = dependencies.get("python_packages", [])
        for package in python_packages:
            if not self._check_python_package(package):
                logger.warning(f"Python包缺失: {package}")
                self._install_python_package(package)
                
        # 检查 npm 包
        npm_packages = dependencies.get("npm_packages", [])
        for package in npm_packages:
            if not self._check_npm_package(package):
                logger.warning(f"npm包缺失: {package}")
                self._install_npm_package(package)
                
        return True
        
    def load_skill(self, skill_name: str, lazy: bool = True) -> Optional[Dict]:
        """加载技能"""
        if skill_name in self.loaded_skills:
            logger.info(f"技能已加载: {skill_name}")
            return self.loaded_skills[skill_name]
            
        # 加载元数据
        metadata = self.load_metadata(skill_name)
        if metadata is None:
            return None
            
        # 检查依赖
        if not self.check_dependencies(metadata):
            logger.error(f"依赖检查失败: {skill_name}")
            return None
            
        # 延迟加载：只加载元数据，不真正初始化
        if lazy:
            self.loaded_skills[skill_name] = {
                "metadata": metadata,
                "loaded": False
            }
            logger.info(f"技能延迟加载: {skill_name}")
            return self.loaded_skills[skill_name]
            
        # 立即加载
        return self._initialize_skill(skill_name, metadata)
        
    def _initialize_skill(self, skill_name: str, metadata: Dict) -> Dict:
        """初始化技能"""
        skill_data = {
            "metadata": metadata,
            "loaded": True,
            "tools": metadata.get("tools", []),
            "workflows": metadata.get("workflows", [])
        }
        self.loaded_skills[skill_name] = skill_data
        logger.info(f"技能初始化完成: {skill_name}")
        return skill_data
        
    def get_tool(self, skill_name: str, tool_name: str) -> Optional[Dict]:
        """获取工具定义"""
        skill = self.loaded_skills.get(skill_name)
        if skill is None:
            skill = self.load_skill(skill_name)
            
        if skill is None:
            return None
            
        for tool in skill.get("metadata", {}).get("tools", []):
            if tool.get("name") == tool_name:
                return tool
                
        return None
        
    def _check_binary(self, binary: str) -> bool:
        """检查二进制文件是否存在"""
        try:
            result = os.system(f"which {binary} > /dev/null 2>&1")
            return result == 0
        except:
            return False
            
    def _check_python_package(self, package: str) -> bool:
        """检查 Python 包是否已安装"""
        try:
            import importlib
            importlib.import_module(package.split(">")[0].split("<")[0].split("=")[0])
            return True
        except ImportError:
            return False
            
    def _install_python_package(self, package: str):
        """安装 Python 包"""
        logger.info(f"安装 Python 包: {package}")
        os.system(f"pip install {package}")
        
    def _check_npm_package(self, package: str) -> bool:
        """检查 npm 包是否已安装"""
        # 简化实现
        return True
        
    def _install_npm_package(self, package: str):
        """安装 npm 包"""
        logger.info(f"安装 npm 包: {package}")
        os.system(f"npm install {package}")
        
    def list_skills(self) -> List[str]:
        """列出所有可用技能"""
        if not self.skills_root.exists():
            return []
            
        skills = []
        for skill_dir in self.skills_root.iterdir():
            if skill_dir.is_dir() and (skill_dir / "skill.json").exists():
                skills.append(skill_dir.name)
        return skills
        
    def get_skill_info(self, skill_name: str) -> Optional[Dict]:
        """获取技能信息"""
        metadata = self.skill_metadata.get(skill_name)
        if metadata is None:
            metadata = self.load_metadata(skill_name)
        return metadata


# 示例使用
if __name__ == "__main__":
    loader = SkillLoader()
    
    # 列出所有技能
    skills = loader.list_skills()
    print(f"可用技能: {skills}")
    
    # 加载技能（延迟加载）
    for skill in skills[:3]:  # 只加载前3个作为示例
        print(f"\n加载技能: {skill}")
        skill_data = loader.load_skill(skill, lazy=True)
        if skill_data:
            print(f"  名称: {skill_data['metadata'].get('name')}")
            print(f"  描述: {skill_data['metadata'].get('description')}")
