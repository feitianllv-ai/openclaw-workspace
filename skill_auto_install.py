#!/usr/bin/env python3
"""
技能自动发现和安装工具
自动扫描技能、检查和安装依赖
"""

import json
import os
import subprocess
import sys
from pathlib import Path
from typing import Dict, List, Optional, Set
import logging
import hashlib
from datetime import datetime

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class SkillScanner:
    """技能扫描器"""
    
    def __init__(self, skills_root: str = None):
        if skills_root is None:
            skills_root = os.path.join(
                os.path.dirname(os.path.dirname(__file__)),
                ".agents", "skills"
            )
        self.skills_root = Path(skills_root)
        self.skill_index: Dict[str, Dict] = {}
        self.index_file = self.skills_root / ".skills_index.json"
        self.load_index()
        
    def load_index(self):
        """加载技能索引"""
        if self.index_file.exists():
            try:
                with open(self.index_file, 'r', encoding='utf-8') as f:
                    self.skill_index = json.load(f)
                logger.info(f"加载技能索引: {len(self.skill_index)} 个技能")
            except Exception as e:
                logger.error(f"加载索引失败: {e}")
                self.skill_index = {}
                
    def save_index(self):
        """保存技能索引"""
        self.index_file.parent.mkdir(parents=True, exist_ok=True)
        with open(self.index_file, 'w', encoding='utf-8') as f:
            json.dump(self.skill_index, f, indent=2, ensure_ascii=False)
            
    def scan_skills(self) -> List[Dict]:
        """扫描所有技能"""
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
                
            # 跳过隐藏目录
            if skill_dir.name.startswith('.'):
                continue
                
            skill_info = self._parse_skill(skill_dir, skill_json)
            if skill_info:
                discovered.append(skill_info)
                self.skill_index[skill_dir.name] = skill_info
                
        self.save_index()
        logger.info(f"扫描完成，发现 {len(discovered)} 个技能")
        return discovered
        
    def _parse_skill(self, skill_dir: Path, skill_json: Path) -> Optional[Dict]:
        """解析技能信息"""
        try:
            with open(skill_json, 'r', encoding='utf-8') as f:
                metadata = json.load(f)
                
            return {
                "name": metadata.get("name", skill_dir.name),
                "id": skill_dir.name,
                "version": metadata.get("version", "1.0.0"),
                "description": metadata.get("description", ""),
                "author": metadata.get("author", "Unknown"),
                "directory": str(skill_dir),
                "dependencies": metadata.get("dependencies", {}),
                "tools": [t.get("name") for t in metadata.get("tools", [])],
                "workflows": [w.get("name") for w in metadata.get("workflows", [])],
                "scanned_at": datetime.now().isoformat(),
                "hash": self._calculate_directory_hash(skill_dir)
            }
        except Exception as e:
            logger.error(f"解析技能失败 {skill_dir.name}: {e}")
            return None
            
    def _calculate_directory_hash(self, directory: Path) -> str:
        """计算目录哈希"""
        hash_md5 = hashlib.md5()
        
        try:
            for root, dirs, files in sorted(os.walk(directory)):
                for file in sorted(files):
                    if file.startswith('.'):
                        continue
                    file_path = Path(root) / file
                    with open(file_path, 'rb') as f:
                        for chunk in iter(lambda: f.read(4096), b""):
                            hash_md5.update(chunk)
        except:
            pass
            
        return hash_md5.hexdigest()
        
    def get_skill(self, skill_id: str) -> Optional[Dict]:
        """获取技能信息"""
        return self.skill_index.get(skill_id)
        
    def list_skills(self) -> List[Dict]:
        """列出所有技能"""
        return list(self.skill_index.values())


class DependencyInstaller:
    """依赖自动安装器"""
    
    def __init__(self):
        self.installed_packages: Set[str] = set()
        self._load_installed_packages()
        
    def _load_installed_packages(self):
        """加载已安装的包"""
        # Python 包
        try:
            result = subprocess.run(
                [sys.executable, "-m", "pip", "list", "--format=json"],
                capture_output=True, text=True
            )
            if result.returncode == 0:
                packages = json.loads(result.stdout)
                self.installed_packages.update(p["name"].lower() for p in packages)
        except:
            pass
            
    def check_python_package(self, package_name: str) -> bool:
        """检查 Python 包是否已安装"""
        # 处理版本号
        base_name = package_name.split(">")[0].split("<")[0].split("=")[0].split("[")[0].strip().lower()
        return base_name in self.installed_packages
        
    def install_python_package(self, package_name: str) -> bool:
        """安装 Python 包"""
        logger.info(f"安装 Python 包: {package_name}")
        
        try:
            result = subprocess.run(
                [sys.executable, "-m", "pip", "install", package_name],
                capture_output=True, text=True
            )
            
            if result.returncode == 0:
                logger.info(f"安装成功: {package_name}")
                # 更新已安装包列表
                base_name = package_name.split(">")[0].split("<")[0].split("=")[0].split("[")[0].strip().lower()
                self.installed_packages.add(base_name)
                return True
            else:
                logger.error(f"安装失败: {package_name} - {result.stderr}")
                return False
                
        except Exception as e:
            logger.error(f"安装异常: {package_name} - {e}")
            return False
            
    def check_npm_package(self, package_name: str) -> bool:
        """检查 npm 包是否已安装"""
        try:
            result = subprocess.run(
                ["npm", "list", "--json", package_name],
                capture_output=True, text=True
            )
            return result.returncode == 0
        except:
            return False
            
    def install_npm_package(self, package_name: str) -> bool:
        """安装 npm 包"""
        logger.info(f"安装 npm 包: {package_name}")
        
        try:
            result = subprocess.run(
                ["npm", "install", package_name],
                capture_output=True, text=True
            )
            
            if result.returncode == 0:
                logger.info(f"安装成功: {package_name}")
                return True
            else:
                logger.error(f"安装失败: {package_name} - {result.stderr}")
                return False
                
        except Exception as e:
            logger.error(f"安装异常: {package_name} - {e}")
            return False
            
    def check_binary(self, binary_name: str) -> bool:
        """检查二进制文件是否存在"""
        try:
            result = subprocess.run(
                ["which", binary_name],
                capture_output=True, text=True
            )
            return result.returncode == 0
        except:
            # Windows 兼容
            try:
                result = subprocess.run(
                    ["where", binary_name],
                    capture_output=True, text=True
                )
                return result.returncode == 0
            except:
                return False
                
    def install_dependencies(self, dependencies: Dict) -> Dict:
        """安装所有依赖"""
        results = {
            "python_packages": {"success": [], "failed": []},
            "npm_packages": {"success": [], "failed": []},
            "binaries": {"missing": []}
        }
        
        # 安装 Python 包
        for package in dependencies.get("python_packages", []):
            if not self.check_python_package(package):
                if self.install_python_package(package):
                    results["python_packages"]["success"].append(package)
                else:
                    results["python_packages"]["failed"].append(package)
            else:
                logger.info(f"Python包已存在: {package}")
                
        # 安装 npm 包
        for package in dependencies.get("npm_packages", []):
            if not self.check_npm_package(package):
                if self.installation_npm_package(package):
                    results["npm_packages"]["success"].append(package)
                else:
                    results["npm_packages"]["failed"].append(package)
            else:
                logger.info(f"npm包已存在: {package}")
                
        # 检查二进制依赖
        for binary in dependencies.get("binaries", []):
            if not self.check_binary(binary):
                logger.warning(f"二进制依赖缺失: {binary}")
                results["binaries"]["missing"].append(binary)
            else:
                logger.info(f"二进制依赖存在: {binary}")
                
        return results


class SkillAutoManager:
    """技能自动管理器"""
    
    def __init__(self):
        self.scanner = SkillScanner()
        self.installer = DependencyInstaller()
        
    def scan_and_install(self) -> Dict:
        """扫描并安装所有依赖"""
        logger.info("=== 开始扫描技能 ===")
        
        # 扫描技能
        skills = self.scanner.scan_skills()
        logger.info(f"发现 {len(skills)} 个技能")
        
        results = {
            "scanned_count": len(skills),
            "skills_installed": [],
            "skills_failed": []
        }
        
        # 安装每个技能的依赖
        for skill in skills:
            logger.info(f"\n处理技能: {skill['name']} v{skill['version']}")
            
            dependencies = skill.get("dependencies", {})
            install_results = self.installer.install_dependencies(dependencies)
            
            skill_result = {
                "name": skill["name"],
                "version": skill["version"],
                "install_results": install_results
            }
            
            # 检查是否有失败
            has_failures = (
                install_results["python_packages"]["failed"] or
                install_results["npm_packages"]["failed"] or
                install_results["binaries"]["missing"]
            )
            
            if has_failures:
                results["skills_failed"].append(skill_result)
            else:
                results["skills_installed"].append(skill_result)
                
        return results
        
    def check_updates(self) -> List[Dict]:
        """检查技能更新"""
        updates = []
        
        for skill_id, skill_info in self.scanner.skill_index.items():
            skill_dir = Path(skill_info["directory"])
            
            if not skill_dir.exists():
                continue
                
            # 重新计算哈希
            new_hash = self.scanner._calculate_directory_hash(skill_dir)
            
            if new_hash != skill_info.get("hash", ""):
                updates.append({
                    "id": skill_id,
                    "name": skill_info["name"],
                    "old_hash": skill_info.get("hash", ""),
                    "new_hash": new_hash
                })
                
        return updates


# 示例使用
if __name__ == "__main__":
    manager = SkillAutoManager()
    
    # 扫描并安装依赖
    results = manager.scan_and_install()
    
    print(f"\n=== 扫描结果 ===")
    print(f"扫描技能数: {results['scanned_count']}")
    print(f"安装成功: {len(results['skills_installed'])}")
    print(f"安装失败: {len(results['skills_failed'])}")
    
    if results['skills_failed']:
        print(f"\n=== 失败的技能 ===")
        for skill in results['skills_failed']:
            print(f"  - {skill['name']}")
            
    # 检查更新
    updates = manager.check_updates()
    if updates:
        print(f"\n=== 有更新 ===")
        for update in updates:
            print(f"  - {update['name']}")
    else:
        print(f"\n=== 所有技能已是最新 ===")
