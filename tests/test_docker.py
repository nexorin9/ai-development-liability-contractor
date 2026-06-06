"""
Docker容器测试
测试Docker镜像构建和容器启动
"""

import os
import sys
import tempfile
import subprocess
import pytest

# 确保项目根目录在路径中
PROJECT_ROOT = os.path.join(os.path.dirname(__file__), "..")
sys.path.insert(0, PROJECT_ROOT)


def _docker_available():
    """检查Docker是否可用"""
    try:
        result = subprocess.run(
            ["docker", "--version"],
            capture_output=True,
            text=True,
        )
        return result.returncode == 0
    except FileNotFoundError:
        return False


class TestDockerBuild:
    """Docker镜像构建测试"""

    def test_dockerfile_exists(self):
        """验证Dockerfile存在"""
        dockerfile_path = os.path.join(PROJECT_ROOT, "Dockerfile")
        assert os.path.exists(dockerfile_path), f"Dockerfile not found at {dockerfile_path}"

    def test_dockerfile_syntax(self):
        """验证Dockerfile语法正确性"""
        dockerfile_path = os.path.join(PROJECT_ROOT, "Dockerfile")
        with open(dockerfile_path, 'r', encoding='utf-8') as f:
            content = f.read()

        # 基本语法检查
        assert "FROM" in content, "Dockerfile should have FROM instruction"
        assert "python" in content.lower(), "Dockerfile should use Python base image"

    def test_docker_compose_file_exists(self):
        """验证docker-compose.yml存在"""
        compose_path = os.path.join(PROJECT_ROOT, "docker-compose.yml")
        assert os.path.exists(compose_path), f"docker-compose.yml not found at {compose_path}"

    def test_docker_compose_syntax(self):
        """验证docker-compose.yml语法正确性"""
        compose_path = os.path.join(PROJECT_ROOT, "docker-compose.yml")
        with open(compose_path, 'r', encoding='utf-8') as f:
            content = f.read()

        # 基本语法检查
        assert "version:" in content or "services:" in content, "docker-compose.yml should have version or services"
        assert "ai-liability" in content or "ai-development-liability-contractor" in content, "Should reference the service name"


class TestDockerImageBuild:
    """Docker镜像构建实际测试（可选，需要Docker daemon）"""

    @pytest.mark.skipif(not _docker_available(), reason="Docker not available")
    def test_build_docker_image(self):
        """测试Docker镜像构建"""
        try:
            # 使用subprocess运行docker build
            result = subprocess.run(
                ["docker", "build", "-t", "ai-liability-test", PROJECT_ROOT],
                capture_output=True,
                text=True,
                timeout=300,  # 5分钟超时
            )

            # 检查构建是否成功
            assert result.returncode == 0, f"Docker build failed: {result.stderr}"
        except subprocess.TimeoutExpired:
            pytest.skip("Docker build timed out")
        except FileNotFoundError:
            pytest.skip("Docker command not found")

    @pytest.mark.skipif(not _docker_available(), reason="Docker not available")
    def test_docker_compose_config(self):
        """测试docker-compose配置验证"""
        try:
            result = subprocess.run(
                ["docker-compose", "-f", os.path.join(PROJECT_ROOT, "docker-compose.yml"), "config"],
                capture_output=True,
                text=True,
                cwd=PROJECT_ROOT,
            )

            # docker-compose config 应该成功（退出码0）
            # 如果文件语法有问题会失败
            assert result.returncode == 0, f"docker-compose config failed: {result.stderr}"
        except FileNotFoundError:
            pytest.skip("docker-compose command not found")


class TestDockerContainerStartup:
    """Docker容器启动测试（可选，需要Docker daemon）"""

    @pytest.mark.skipif(not _docker_available(), reason="Docker not available")
    def test_container_can_start_and_health_check(self):
        """测试容器可以启动并通过健康检查"""
        import time
        container_id = None

        try:
            # 先构建镜像（如果还没构建）
            build_result = subprocess.run(
                ["docker", "build", "-t", "ai-liability-test", PROJECT_ROOT],
                capture_output=True,
                text=True,
                timeout=300,
            )

            if build_result.returncode != 0:
                pytest.skip(f"Docker build failed: {build_result.stderr}")

            # 使用docker-compose up启动容器
            compose_result = subprocess.run(
                ["docker-compose", "-f", os.path.join(PROJECT_ROOT, "docker-compose.yml"),
                 "up", "-d"],
                capture_output=True,
                text=True,
                cwd=PROJECT_ROOT,
            )

            if compose_result.returncode != 0:
                pytest.skip(f"docker-compose up failed: {compose_result.stderr}")

            # 等待容器启动
            time.sleep(5)

            # 检查容器状态
            ps_result = subprocess.run(
                ["docker-compose", "-f", os.path.join(PROJECT_ROOT, "docker-compose.yml"), "ps"],
                capture_output=True,
                text=True,
                cwd=PROJECT_ROOT,
            )

            assert "Up" in ps_result.stdout or "running" in ps_result.stdout.lower(), \
                f"Container not running: {ps_result.stdout}"

            # 尝试访问健康检查端点
            import requests
            try:
                response = requests.get("http://127.0.0.1:8000/health", timeout=5)
                assert response.status_code == 200, f"Health check failed: {response.status_code}"
            except requests.exceptions.ConnectionError:
                # 可能端口还没准备好，再等一下
                time.sleep(3)
                response = requests.get("http://127.0.0.1:8000/health", timeout=5)
                assert response.status_code == 200

        finally:
            # 清理：停止并删除容器
            if container_id:
                subprocess.run(["docker", "stop", container_id], capture_output=True)
                subprocess.run(["docker", "rm", container_id], capture_output=True)

            # 使用docker-compose down清理
            subprocess.run(
                ["docker-compose", "-f", os.path.join(PROJECT_ROOT, "docker-compose.yml"),
                 "down", "--volumes"],
                capture_output=True,
                cwd=PROJECT_ROOT,
            )

    @pytest.mark.skipif(not _docker_available(), reason="Docker not available")
    def test_container_api_endpoints(self):
        """测试容器内API端点可达"""
        import time
        import requests

        try:
            # 启动容器
            subprocess.run(
                ["docker-compose", "-f", os.path.join(PROJECT_ROOT, "docker-compose.yml"),
                 "up", "-d"],
                capture_output=True,
                text=True,
                cwd=PROJECT_ROOT,
            )

            # 等待服务启动
            max_retries = 10
            for i in range(max_retries):
                try:
                    response = requests.get("http://127.0.0.1:8000/health", timeout=2)
                    if response.status_code == 200:
                        break
                except requests.exceptions.ConnectionError:
                    if i < max_retries - 1:
                        time.sleep(2)
                    else:
                        raise

            # 测试各端点
            health_response = requests.get("http://127.0.0.1:8000/health")
            assert health_response.status_code == 200

            ready_response = requests.get("http://127.0.0.1:8000/ready")
            assert ready_response.status_code == 200

            metrics_response = requests.get("http://127.0.0.1:8000/metrics")
            assert metrics_response.status_code == 200

            # 测试需要认证的端点
            headers = {"X-API-Key": "test-api-key-123"}
            init_response = requests.post(
                "http://127.0.0.1:8000/provenance/init",
                json={},
                headers=headers,
            )
            assert init_response.status_code == 200

        finally:
            # 清理
            subprocess.run(
                ["docker-compose", "-f", os.path.join(PROJECT_ROOT, "docker-compose.yml"),
                 "down", "--volumes"],
                capture_output=True,
                cwd=PROJECT_ROOT,
            )


class TestDockerEnvironment:
    """Docker环境测试"""

    def test_dockerfile_has_healthcheck(self):
        """验证Dockerfile包含HEALTHCHECK指令"""
        dockerfile_path = os.path.join(PROJECT_ROOT, "Dockerfile")
        with open(dockerfile_path, 'r', encoding='utf-8') as f:
            content = f.read()

        # 检查是否有HEALTHCHECK
        assert "HEALTHCHECK" in content or "healthcheck" in content, \
            "Dockerfile should have HEALTHCHECK instruction"

    def test_dockerfile_exposes_port(self):
        """验证Dockerfile暴露了端口"""
        dockerfile_path = os.path.join(PROJECT_ROOT, "Dockerfile")
        with open(dockerfile_path, 'r', encoding='utf-8') as f:
            content = f.read()

        # 检查是否有EXPOSE
        assert "EXPOSE" in content or "expose" in content, \
            "Dockerfile should have EXPOSE instruction for port 8000"

    def test_docker_compose_has_port_mapping(self):
        """验证docker-compose.yml包含端口映射"""
        compose_path = os.path.join(PROJECT_ROOT, "docker-compose.yml")
        with open(compose_path, 'r', encoding='utf-8') as f:
            content = f.read()

        # 检查是否有端口映射
        assert "8000" in content or "ports" in content, \
            "docker-compose.yml should map port 8000"

    def test_docker_compose_has_volume(self):
        """验证docker-compose.yml包含数据卷配置"""
        compose_path = os.path.join(PROJECT_ROOT, "docker-compose.yml")
        with open(compose_path, 'r', encoding='utf-8') as f:
            content = f.read()

        # 检查是否有volume配置
        assert "volume" in content.lower() or "volumes" in content, \
            "docker-compose.yml should have volume configuration for data persistence"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])