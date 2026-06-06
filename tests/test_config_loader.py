"""
配置加载模块测试
"""

import os
import tempfile
from pathlib import Path

import pytest
import yaml


class TestConfigLoader:
    """ConfigLoader测试类"""

    def test_load_yaml_config(self):
        """测试加载YAML配置"""
        from src.config_loader import ConfigLoader

        config_data = {
            'template_path': './templates/test.docx',
            'output_dir': './test_output',
            'schema_version': '2.0',
            'vendor_db_path': './test_data/test.db',
        }

        with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False) as f:
            yaml.dump(config_data, f)
            temp_path = f.name

        try:
            loader = ConfigLoader(config_path=temp_path)
            result = loader.get_config()

            assert result['template_path'] == './templates/test.docx'
            assert result['output_dir'] == './test_output'
            assert result['schema_version'] == '2.0'
            assert result['vendor_db_path'] == './test_data/test.db'
        finally:
            os.unlink(temp_path)

    def test_env_override(self):
        """测试环境变量覆盖配置"""
        from src.config_loader import ConfigLoader

        config_data = {
            'output_dir': './original_output',
            'api': {'port': 8000},
        }

        with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False) as f:
            yaml.dump(config_data, f)
            temp_path = f.name

        try:
            # 设置环境变量
            os.environ['OUTPUT_DIR'] = './env_output'
            os.environ['API_PORT'] = '9000'

            loader = ConfigLoader(config_path=temp_path)
            result = loader.get_config()

            assert result['output_dir'] == './env_output'
            assert result['api']['port'] == 9000
        finally:
            os.unlink(temp_path)
            if 'OUTPUT_DIR' in os.environ:
                del os.environ['OUTPUT_DIR']
            if 'API_PORT' in os.environ:
                del os.environ['API_PORT']

    def test_get_nested_value(self):
        """测试获取嵌套配置值"""
        from src.config_loader import ConfigLoader

        config_data = {
            'api': {
                'host': 'localhost',
                'port': 8080,
                'settings': {
                    'timeout': 30,
                },
            },
        }

        with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False) as f:
            yaml.dump(config_data, f)
            temp_path = f.name

        try:
            loader = ConfigLoader(config_path=temp_path)
            loader.load()

            assert loader.get('api', 'host') == 'localhost'
            assert loader.get('api', 'port') == 8080
            assert loader.get('api', 'settings', 'timeout') == 30
            assert loader.get('nonexistent', 'key', default='default') == 'default'
        finally:
            os.unlink(temp_path)

    def test_get_config_function(self):
        """测试便捷函数get_config"""
        from src.config_loader import get_config

        config_data = {'test_key': 'test_value'}

        with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False) as f:
            yaml.dump(config_data, f)
            temp_path = f.name

        try:
            result = get_config(config_path=temp_path)
            assert result['test_key'] == 'test_value'
        finally:
            os.unlink(temp_path)

    def test_missing_config_file(self):
        """测试配置文件不存在时返回空配置"""
        from src.config_loader import ConfigLoader

        loader = ConfigLoader(config_path='./nonexistent_config.yaml')
        result = loader.get_config()

        assert result == {}

    def test_env_file_loading(self):
        """测试.env文件加载"""
        from src.config_loader import ConfigLoader

        with tempfile.NamedTemporaryFile(mode='w', suffix='.env', delete=False) as f:
            f.write('TEST_VAR=test_value\n')
            f.write('OUTPUT_DIR=./from_env\n')
            env_path = f.name

        try:
            loader = ConfigLoader(env_path=env_path)
            loader.load()

            assert os.getenv('TEST_VAR') == 'test_value'
            assert os.getenv('OUTPUT_DIR') == './from_env'
        finally:
            os.unlink(env_path)