"""
配置加载模块
实现YAML和.env文件的加载逻辑，支持从多个来源合并配置
"""

import os
from pathlib import Path
from typing import Any, Dict, Optional

import yaml
from dotenv import load_dotenv


class ConfigLoader:
    """配置加载器，支持YAML和.env文件"""

    def __init__(self, config_path: Optional[str] = None, env_path: Optional[str] = None):
        """
        初始化配置加载器

        Args:
            config_path: YAML配置文件路径，默认为 ./config.yaml
            env_path: .env文件路径，默认为 None（不加载.env）
        """
        self.config_path = config_path
        self.env_path = env_path
        self._config: Dict[str, Any] = {}
        self._loaded = False

    def load(self) -> Dict[str, Any]:
        """
        加载配置

        Returns:
            配置字典
        """
        self._config = {}

        # 加载.env文件（如果指定）
        if self.env_path and os.path.exists(self.env_path):
            load_dotenv(self.env_path)

        # 加载YAML配置
        yaml_path = self.config_path or self._get_default_config_path()
        if yaml_path and os.path.exists(yaml_path):
            with open(yaml_path, 'r', encoding='utf-8') as f:
                yaml_config = yaml.safe_load(f)
                if yaml_config:
                    self._config.update(yaml_config)

        # 从环境变量覆盖（环境变量优先级最高）
        self._apply_env_overrides()

        self._loaded = True
        return self._config

    def _get_default_config_path(self) -> Optional[str]:
        """获取默认配置文件路径"""
        possible_paths = [
            './config.yaml',
            './cfg/config.yaml',
            os.path.join(os.path.dirname(__file__), '..', 'config.yaml'),
        ]
        for path in possible_paths:
            if os.path.exists(path):
                return path
        return None

    def _apply_env_overrides(self):
        """从环境变量覆盖配置"""
        env_mappings = {
            'OUTPUT_DIR': ('output_dir',),
            'TEMPLATE_VERSION': ('template_version',),
            'DEFAULT_TEMPLATE_PATH': ('template_path',),
            'VENDOR_DB_PATH': ('vendor_db_path',),
            'API_HOST': ('api', 'host'),
            'API_PORT': ('api', 'port'),
            'LOG_LEVEL': ('logging', 'level'),
        }

        for env_var, config_path in env_mappings.items():
            value = os.getenv(env_var)
            if value is not None:
                self._set_nested(self._config, config_path, value)

    def _set_nested(self, config: Dict[str, Any], path: tuple, value: Any):
        """设置嵌套配置值"""
        current = config
        for key in path[:-1]:
            if key not in current:
                current[key] = {}
            current = current[key]

        # 类型转换
        if isinstance(value, str):
            if value.isdigit():
                value = int(value)
            elif value.lower() in ('true', 'false'):
                value = value.lower() == 'true'

        current[path[-1]] = value

    def get(self, *keys: str, default: Any = None) -> Any:
        """
        获取配置值

        Args:
            *keys: 配置键路径，如 get('api', 'port')
            default: 默认值

        Returns:
            配置值
        """
        if not self._loaded:
            self.load()

        current = self._config
        for key in keys:
            if isinstance(current, dict) and key in current:
                current = current[key]
            else:
                return default
        return current

    def get_config(self) -> Dict[str, Any]:
        """
        获取完整配置字典

        Returns:
            完整配置字典
        """
        if not self._loaded:
            self.load()
        return self._config.copy()


# 全局默认配置加载器实例
_default_loader: Optional[ConfigLoader] = None


def get_config(config_path: Optional[str] = None, env_path: Optional[str] = None) -> Dict[str, Any]:
    """
    获取配置字典的便捷函数

    Args:
        config_path: YAML配置文件路径
        env_path: .env文件路径

    Returns:
        配置字典
    """
    global _default_loader
    if _default_loader is None:
        _default_loader = ConfigLoader(config_path=config_path, env_path=env_path)
    return _default_loader.get_config()