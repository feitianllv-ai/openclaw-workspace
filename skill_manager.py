#!/usr/bin/env python3
"""
技能管理器
支持技能发现、注册、版本管理、更新和卸载
"""

import json
import os
import shutil
import hashlib
from pathlib import Path
from typing import Dict, List, Optional Optional
import logging
from datetime import datetime

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class SkillManager:
    """技能管理器"""
    
    def __init__(self, skills_root: str = None):
        if skills_root is None:
            skills_root = os.path.join(
                os.path.dirname(os.path.dirname(__file__)),
                ".agents", "skills"
            )
        self.skills_root = Path(skills_root)
        self.index_file = self.skills_root / ".index.json"
        self.skill_index: Dict = {}
        self.load_index()
        
    def load_index(self):
        """加载技能索引"""
        if self.index_file.exists():
            try:
                with open(self.index_file, 'r', encoding='utf-8') as f:
                    self.skill_index = json.load(f)
                logger.info("加载技能索引成功")
            except Exception as e:
                logger.error(f"加载索引失败: {e}")
                self.skill_index = {}
        else:
            self.skill_index = {}
            
    def save_index(self):
        """保存技能索引"""
        self.index_file.parent.mkdir(parents=True, exist_ok=True)
        with open(self.index_file, 'w', encoding='utf-8') as f:
            json.dump(self.skill_index, f, indent=2, ensure_ascii=False)
        logger.info("保存技能索引成功")
        
    def discover_skills(self) -> List[Dict]:
        """发现所有技能"""
        discovered = []
        
        if not self.skills_root.exists():
            logger.warning(f"技能目录不存在: {self.skills_root}")
            return discovered
            
        for skill_dir in self.skills_root.iterdir():
            if not skill_dir.is_dir():
                continue
                
            skill_json = skill_dir / "skill.json"
            if not skill_json.exists():
                continue
                
            try:
                with open(skill_json, 'r', encoding='utf-8') as f:
                    metadata = json.load(f)
                    
                skill_name = skill_dir.name
                skill_hash = self._calculate_skill_hash(skill_dir)
                
                # 更新索引
                if skill_name not in self.skill_index:
                    self.skill_index[skill_name] = {}
                    
                self.skill_index[skill_name].update({
                    "name": metadata.get("name", skill_name),
                    "version": metadata.get("version", "1.0.0"),
                    "description": metadata.get("description", ""),
                    "author": metadata.get("author", ""),
                    "directory": str(skill_dir),
                    "hash": skill_hash,
                    "last_discovered": datetime.now().isoformat()
                })
                
                discovered.append({
                    "name": skill_name,
                    "metadata": metadata,
                    "directory": str(skill_dir)
                })
                
                logger.info(f"发现技能: {skill_name} v{metadata.get('version', '1.0.0')}")
                
            except Exception as e:
                logger.error(f"读取技能失败 {ari_dir.name}: {e}")
                
        self.save_index()
        return discovered
        
    def register_skill(self, skill_path: str) -> bool:
        """注册技能"""
        skill_path = Path(skill_path)
        
        if not skill_path.exists():
            logger.error(f"技能路径不存在: {skill_path}")
            return False
            
        skill_json = skill_path / "skill.json"
        if not skill_json.exists():
            logger.error(f"skill.json 不存在: {skill_json}")
            return False
            
        try:
            with open(skill_json, 'r', encoding='utf-8') as f:
                metadata = json.load(f)
                
            skill_name = skill_path.name
            self.skill_index[skill_name] = {
                "name": metadata.get("name", skill_name),
                "version": metadata.get("version", "1.0.0"),
                "description": metadata.get("description", ""),
                "author": metadata.get("author", ""),
                "directory": str(skill_path),
                "registered_at": datetime.now().isoformat()
            }
            
            self.save_index()
            logger.info(f"注册技能成功: {skill_name}")
            return True
            
        except Exception as e:
            logger.error(f"注册技能失败: {e}")
            return False
            
    def get_skill(self, skill_name: str) -> Optional[Dict]:
        """获取技能信息"""
        return self.skill_index.get(skill_name)
        
    def list_skills(self) -> List[Dict]:
        """列出所有技能"""
        return list(self.skill_index.values())
        
    def check_updates(self, skill_name: str) -> bool:
        """检查技能是否有更新"""
        skill_info = self.skill_index.get(skill_name)
        if not skill_info:
            return False
            
        skill_dir = Path(skill_info["directory"])
        if not skill_dir.exists():
            return False
            
        current_hash = self._calculate_skill_hash(skill_dir)
        return current_hash != skill_info.get("hash", "")
        
    def update_skill(self, skill_name: str) -> bool:
        """更新技能"""
        skill_info = self.skill_index.get(skill_name)
        if not skill_info:
            logger.error(f"技能不存在: {skill_name}")
            return False
            
        # 重新扫描技能
        discovered = self.discover_skills()
        for skill in discovered:
            if skill["name"] == skill_name:
                logger.info(f"更新技能成功: {skill_name}")
                return True
                
        return False
        
    def uninstall_skill(self, skill_name: str, keep_config: bool = False) -> bool:
        """卸载技能"""
        skill_info = self.skill_index.get(skill_name)
        if not skill_info:
            logger.error(f"技能不存在: {skill_name}")
            return False
            
        skill_dir = Path(skill_info["directory"])
        
        try:
            # 删除技能目录
            shutil.rmtree(skill_dir)
            
            # 从索引中移除
            del self.skill_index[skill_name]
            self.save_index()
            
            logger.info(f"卸载技能成功: {skill_name}")
            return True
            
        except Exception as e:
            logger.error(f"卸载技能失败: {e}")
            return False
            
    def check_dependency_conflicts(self, skill_name: str) -> List[str]:
        """检查依赖冲突"""
        conflicts = []
        skill_info = self.skill_index.get(skill_name)
        
        if not skill_info:
            return conflicts
            
        # 加载技能元数据
        skill_dir = Path(skill_info["directory"])
        skill_json = skill_dir / "skill.json"
        
        if not skill_json.exists():
            return conflicts
            
        try:
            with open(skill_json, 'r', encoding='utf-8') as f:
                metadata = json.load(f)
                
            dependencies = metadata.get("dependencies", {})
            
            # 检查与其他技能的冲突
            for other_name, other_info in self.skill_index.items():
                if other_name == skill_name:
                    continue
                    
                other_dir = Path(other_info["directory"])
                other_json = other_dir / "skill.json"
                
                if not other_json.exists():
                    continue
                    
                try:
                    with open(other_json, 'r', encoding='utf-8') as f:
                        other_metadata = json.load(f)
                        
                    other_deps = other_metadata.get("dependencies", {})
                    
                    # 检查 Python 包冲突
                    my_py = set(dependencies.get("python_packages", []))
                    other_py = set(other_deps.get("python_packages", []))
                    
                    for pkg in my_py & other_py:
                        conflicts.append(f"Python包冲突: {pkg}")
                        
                    # 检查二进制冲突
                    my_bin = set(dependencies.get("binaries", []))
                    other_bin = set(other_deps.get("binaries", []))
                    
                    for binary in my_bin & other_bin:
                        conflicts.append(f"二进制冲突: {binary}")
                        
                except:
                    continue
                    
        except Exception as e:
            logger.error(f"检查依赖冲突失败: {e}")
            
        return conflicts
        
    def _calculate_skill_hash(self, skill_dir: Path) -> str:
        """计算技能目录的哈希值"""
        hash_md5 = hashlib.md5()
        
        try:
            for root, dirs, files in os.walk(skill_dir):
                for file in sorted(files):
                    file_path = Path(root) / file
                    if file_path.name == "skill.json":
                        continue
                    with open(file_path, 'rb') as f:
                        for chunk in iter(lambda: f.read(4096), b""):
                            hash_md5.update(chunk)
        except:
            pass
            
        return hash_md5.hexdigest()


# 示例使用
if __name__ == "__main__":
    manager = SkillManager()
    
    # 发现技能
    print("=== 发现技能 ===")
    discovered = manager.discover_skills()
    print(f"发现 {len(discovered)} 个技能")
    
    # 列出技能
    print("\n=== 技能列表 ===")
    skills = manager.list_skills()
    for skill in skills:
        print(f"  - {skill['name']} v{skill['version']}: {skill['description']}")
    
    # 检查更新
    print("\n=== 检查更新 ===")
    for skill_name in manager.skill_index.keys():
        has_update = manager.check_updates(skill_name)
        print(f"  {skill_name}: {'有更新' if has_update else '已是最新'}")
