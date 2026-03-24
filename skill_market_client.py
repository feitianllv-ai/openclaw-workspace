#!/usr/bin/env python3
"""
技能市场客户端
连接 ClawHub，支持技能搜索、安装、评级、发布
"""

import json
import os
import httpx
import shutil
from pathlib import Path
from typing import Dict, List, Optional, Any
import logging
from datetime import datetime

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class ClawHubClient:
    """ClawHub 技能市场客户端"""
    
    def __init__(self, api_url: str = "https://api.clawhub.com", api_key: str = None):
        self.api_url = api_url.rstrip("/")
        self.api_key = api_key or os.environ.get("CLAWHUB_API_KEY", "")
        self.client = None
        self.user_token = None
        
    async def _get_client(self):
        if self.client is None:
            self.client = httpx.AsyncClient(
                timeout=30.0,
                headers={
                    "User-Agent": "OpenClaw-SkillClient/1.0",
                    "Authorization": f"Bearer {self.api_key}" if self.api_key else ""
                }
            )
        return self.client
        
    async def _request(self, method: str, endpoint: str, data: Any = None, params: Dict = None) -> Dict:
        """发送API请求"""
        client = await self._get_client()
        url = f"{self.api_url}{endpoint}"
        
        try:
            if method == "GET":
                response = await client.get(url, params=params)
            elif method == "POST":
                response = await client.post(url, json=data)
            elif method == "PUT":
                response = await client.put(url, json=data)
            elif method == "DELETE":
                response = await client.delete(url)
            else:
                raise ValueError(f"不支持的HTTP方法: {method}")
                
            response.raise_for_status()
            return response.json()
            
        except httpx.HTTPError as e:
            logger.error(f"API请求失败: {e}")
            return {"error": str(e)}
            
    async def search_skills(
        self,
        query: str = None,
        category: str = None,
        author: str = None,
        limit: int = 20,
        offset: int = 0
    ) -> List[Dict]:
        """搜索技能"""
        params = {
            "limit": limit,
            "offset": offset
        }
        
        if query:
            params["q"] = query
        if category:
            params["category"] = category
        if author:
            params["author"] = author
            
        result = await self._request("GET", "/api/v1/skills/search", params=params)
        return result.get("skills", [])
        
    async def get_skill(self, skill_id: str) -> Optional[Dict]:
        """获取技能详情"""
        result = await self._request("GET", f"/api/v1/skills/{skill_id}")
        return result if "error" not in result else None
        
    async def list_categories(self) -> List[Dict]:
        """列出所有分类"""
        result = await self._request("GET", "/api/v1/categories")
        return result.get("categories", [])
        
    async def get_skill_versions(self, skill_id: str) -> List[Dict]:
        """获取技能版本列表"""
        result = await self._request("GET", f"/api/v1/skills/{skill_id}/versions")
        return result.get("versions", [])
        
    async def get_skill_reviews(self, skill_id: str, limit: int = 10) -> List[Dict]:
        """获取技能评价"""
        params = {"limit": limit}
        result = await self._request("GET", f"/api/v1/skills/{skill_id}/reviews", params=params)
        return result.get("reviews", [])
        
    async def post_review(
        self,
        skill_id: str,
        rating: int,
        comment: str = None
    ) -> bool:
        """提交评价"""
        if not (1 <= rating <= 5):
            raise ValueError("评分必须在1-5之间")
            
        data = {
            "rating": rating,
            "comment": comment or ""
        }
        
        result = await self._request("POST", f"/api/v1/skills/{skill_id}/reviews", data=data)
        return "error" not in result
        
    async def get_trending_skills(self, limit: int = 10) -> List[Dict]:
        """获取热门技能"""
        params = {"limit": limit}
        result = await self._request("GET", "/api/v1/skills/trending", params=params)
        return result.get("skills", [])
        
    async def get_latest_skills(self, limit: int = 10) -> List[Dict]:
        """获取最新技能"""
        params = {"limit": limit}
        result = await self._request("GET", "/api/v1/skills/latest", params=params)
        return result.get("skills", [])
        
    async def close(self):
        """关闭客户端"""
        if self.client:
            await self.client.aclose()
            self.client = None


class SkillInstaller:
    """技能安装向导"""
    
    def __init__(self, skills_root: str = None, hub_client: ClawHubClient = None):
        if skills_root is None:
            skills_root = os.path.join(
                os.path.dirname(os.path.dirname(__file__)),
                ".agents", "skills"
            )
        self.skills_root = Path(skills_root)
        self.hub_client = hub_client or ClawHubClient()
        
    async def install_from_hub(
        self,
        skill_id: str,
        version: str = "latest",
        confirm: bool = True
    ) -> bool:
        """从 ClawHub 安装技能"""
        # 获取技能信息
        logger.info(f"获取技能信息: {skill_id}")
        skill_info = await self.hub_client.get_skill(skill_id)
        
        if not skill_info:
            logger.error(f"技能不存在: {skill_id}")
            return False
            
        # 检查是否已安装
        skill_dir = self.skills_root / skill_info["id"]
        if skill_dir.exists():
            logger.warning(f"技能已安装: {skill_id}")
            if confirm:
                response = input("是否覆盖安装？(y/N): ")
                if response.lower() != "y":
                    return False
            shutil.rmtree(skill_dir)
            
        # 显示信息并确认
        if confirm:
            print(f"\n技能信息:")
            print(f"  名称: {skill_info['name']}")
            print(f"  版本: {skill_info['version']}")
            print(f"  作者: {skill_info['author']}")
            print(f"  描述: {skill_info['description']}")
            print(f"  下载量: {skill_info.get('downloads', 0)}")
            print(f"  评分: {skill_info.get('rating', 'N/A')}")
            
            response = input("\n确认安装？(Y/n): ")
            if response.lower() == "n":
                return False
                
        # 下载技能包
        logger.info(f"下载技能包...")
        download_url = skill_info.get("download_url")
        if not download_url:
            logger.error("下载链接不存在")
            return False
            
        # 创建临时目录
        import tempfile
        temp_dir = Path(tempfile.mkdtemp())
        
        try:
            # 下载文件
            client = await self.hub_client._get_client()
            response = await client.get(download_url)
            response.raise_for_status()
            
            # 保存到临时文件
            zip_path = temp_dir / f"{skill{info['id']}.zip"
            zip_path.write_bytes(response.content)
            
            # 解压
            import zipfile
            with zipfile.ZipFile(zip_path, 'r') as zip_ref:
                zip_ref.extractall(temp_dir)
                
            # 找到技能目录
            extracted_dirs = [d for d in temp_dir.iterdir() if d.is_dir()]
            if not extracted_dirs:
                logger.error("解压后找不到技能目录")
                return False
                
            skill_source = extracted_dirs[0]
            
            # 验证 skill.json
            skill_json = skill_source / "skill.json"
            if not skill_json.exists():
                logger.error("缺少 skill.json 文件")
                return False
                
            # 移动到目标目录
            shutil.move(str(skill_source), str(skill_dir))
            
            logger.info(f"技能安装成功: {skill_id}")
            return True
            
        except Exception as e:
            logger.error(f"安装失败: {e}")
            return False
            
        finally:
            # 清理临时目录
            shutil.rmtree(temp_dir, ignore_errors=True)
            
    async def update_skill(self, skill_id: str) -> bool:
        """更新技能"""
        logger.info(f"更新技能: {skill_id}")
        return await self.install_from_hub(skill_id, confirm=False)
        
    async def search_and_install(
        self,
        query: str,
        limit: int = 10
    ) -> bool:
        """搜索并安装技能（交互式）"""
        # 搜索技能
        logger.info(f"搜索技能: {query}")
        skills = await self.hub_client.search_skills(query, limit=limit)
        
        if not skills:
            print(f"未找到匹配的技能: {query}")
            return False
            
        # 显示搜索结果
        print(f"\n找到 {len(skills)} 个技能:")
        for i, skill in enumerate(skills, 1):
            print(f"{i}. {skill['name']} (v{skill['version']})")
            print(f"   作者: {skill['author']}")
            print(f"   描述: {skill['description'][:80]}...")
            print(f"   评分: {skill.get('rating', 'N/A')}")
            print()
            
        # 选择技能
        choice = input("选择要安装的技能编号: ")
        try:
            index = int(choice) - 1
            if index < 0 or index >= len(skills):
                print("无效的选择")
                return False
                
            skill_id = skills[index]["id"]
            return await self.install_from_hub(skill_id)
            
        except ValueError:
            print("无效的输入")
            return False
            
    def check_permissions(self, skill_info: Dict) -> Dict:
        """检查权限要求"""
        permissions = {
            "required": [],
            "optional": [],
            "warnings": []
        }
        
        # 检查依赖
        deps = skill_info.get("dependencies", {})
        
        for binary in deps.get("binaries", []):
            if not self._check_binary(binary):
                permissions["required"].append(f"二进制: {binary}")
                
        for package in deps.get("python_packages", []):
            if not self._check_python_package(package):
                permissions["optional"].append(f"Python包: {package}")
                
        for env_var in deps.get("env_vars", []):
            if env_var not in os.environ:
                permissions["required"].append(f"环境变量: {env_var}")
                permissions["warnings"].append(f"需要设置环境变量: {env_var}")
                
        return permissions
        
    def _check_binary(self, binary: str) -> bool:
        """检查二进制是否存在"""
        try:
            result = os.system(f"which {binary} > /dev/null 2>&1")
            return result == 0
        except:
            return False
            
    def _check_python_package(self, package: str) -> bool:
        """检查 Python 包是否已安装"""
        try:
            import importlib
            package_name = package.split(">")[0].split("<")[0].split("=")[0]
            importlib.import_module(package_name)
            return True
        except ImportError:
            return False


class SkillPublisher:
    """技能发布工具"""
    
    def __init__(self, hub_client: ClawHubClient = None):
        self.hub_client = hub_client or ClawHubClient()
        
    async def publish_skill(
        self,
        skill_dir: str,
        github_repo: str = None,
        readme_path: str = None
    ) -> bool:
        """发布技能到 ClawHub"""
        skill_dir = Path(skill_dir)
        
        # 验证技能目录
        skill_json = skill_dir / "skill.json"
        if not skill_json.exists():
            logger.error("缺少 skill.json 文件")
            return False
            
        # 加载元数据
        try:
            with open(skill_json, 'r', encoding='utf-8') as f:
                metadata = json.load(f)
        except Exception as e:
            logger.error(f"加载 skill.json 失败: {e}")
            return False
            
        # 验证元数据
        validation = self._validate_metadata(metadata)
        if not validation["valid"]:
            logger.error("元数据验证失败:")
            for error in validation["errors"]:
                logger.error(f"  - {error}")
            return False
            
        # 读取 README
        readme_content = None
        if readme_path:
            readme_path = Path(readme_path)
        elif (skill_dir / "README.md").exists():
            readme_path = skill_dir / "README.md"
            
        if readme_path and readme_path.exists():
            readme_content = readme_path.read_text(encoding="utf-8")
            
        # 准备发布数据
        publish_data = {
            "name": metadata["name"],
            "id": metadata["id"],
            "version": metadata["version"],
            "description": metadata["description"],
            "long_description": metadata.get("long_description", ""),
            "author": metadata["author"],
            "category": metadata.get("category", "utility"),
            "homepage": metadata.get("homepage", ""),
            "license": metadata.get("license", "MIT"),
            "readme": readme_content or "",
            "github_repo": github_repo or "",
            "dependencies": metadata.get("dependencies", {}),
            "tools": metadata.get("tools", []),
            "workflows": metadata.get("workflows", [])
        }
        
        # 发送到 ClawHub
        logger.info(f"发布技能: {metadata['id']} v{metadata['version']}")
        result = await self.hub_client._request(
            "POST",
            "/api/v1/skills/publish",
            data=publish_data
        )
        
        if "error" in result:
            logger.error(f"发布失败: {result['error']}")
            return False
            
        logger.info(f"发布成功！技能ID: {result.get('skill_id')}")
        return True
        
    def _validate_metadata(self, metadata: Dict) -> Dict:
        """验证技能元数据"""
        errors = []
        
        required_fields = ["name", "id", "version", "description", "author"]
        for field in required_fields:
            if field not in metadata:
                errors.append(f"缺少必填字段: {field}")
                
        # 验证版本号格式
        if "version" in metadata:
            if not self._validate_version(metadata["version"]):
                errors.append("版本号格式不正确，应为语义化版本号（如 1.0.0）")
                
        # 验证工具定义
        if "tools" in metadata:
            for i, tool in enumerate(metadata["tools"]):
                if "name" not in tool:
                    errors.append(f"工具 #{i} 缺少 name 字段")
                if "type" not in tool:
                    errors.append(f"工具 {tool.get('name', i)} 缺少 type 字段")
                    
        return {
            "valid": len(errors) == 0,
            "errors": errors
        }
        
    def _validate_version(self, version: str) -> bool:
        """验证版本号格式"""
        import re
        pattern = r"^\d+\.\d+\.\d+(-[a-zA-Z0-9.]+)?$"
        return bool(re.match(pattern, version))


# 示例使用
if __name__ == "__main__":
    async def main():
        # 创建客户端
        hub_client = ClawHubClient()
        installer = SkillInstaller(hub_client=hub_client)
        publisher = SkillPublisher(hub_client=hub_client)
        
        # 示例1：检索热门技能
        print("=== 热门技能 ===")
        trending = await hub_client.get_trending_skills(limit=5)
        for skill in trending:
            print(f"  • {skill['name']} - {skill['description'][:50]}...")
            
        # 示例2：搜索技能
        print(f"\n=== 搜索技能 ===")
        results = await hub_client.search_skills(query="browser", limit=5)
        for skill in results:
            print(f"  • {skill['name']} v{skill['version']} - 评分: {skill.get('rating', 'N/A')}")
            
        # 示例3：获取分类列表
        print(f"\n=== 技能分类 ===")
        categories = await hub_client.list_categories()
        for category in categories[:10]:
            print(f"  • {category['name']} ({category.get('count', 0)} 个技能)")
            
        await hub_client.close()
        
    import asyncio
    asyncio.run(main())
