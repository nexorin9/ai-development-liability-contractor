"""
API认证测试
测试401/403场景：缺少API Key、无效API Key
"""

import os
import sys
import pytest
from fastapi.testclient import TestClient

# 确保src模块在路径中
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

# 设置测试用的API Key
os.environ["API_KEYS"] = "test-api-key-123,test-api-key-456"

from src.api import app, verify_api_key, get_current_api_key


client = TestClient(app)


class TestVerifyApiKey:
    """测试 verify_api_key 函数"""

    def test_verify_valid_key(self):
        """有效的API Key应验证通过"""
        assert verify_api_key("test-api-key-123") is True
        assert verify_api_key("test-api-key-456") is True

    def test_verify_invalid_key(self):
        """无效的API Key应验证失败"""
        assert verify_api_key("invalid-key") is False
        assert verify_api_key("") is False
        assert verify_api_key(None) is False

    def test_verify_empty_key(self):
        """空Key应验证失败"""
        assert verify_api_key("") is False


class TestGetCurrentApiKey:
    """测试 get_current_api_key 依赖注入函数"""

    def test_missing_api_key_raises_401(self):
        """缺少API Key应返回401"""
        from fastapi import HTTPException
        with pytest.raises(HTTPException) as exc_info:
            get_current_api_key(None)
        assert exc_info.value.status_code == 401
        assert "缺少 X-API-Key" in exc_info.value.detail

    def test_invalid_api_key_raises_403(self):
        """无效API Key应返回403"""
        from fastapi import HTTPException
        with pytest.raises(HTTPException) as exc_info:
            get_current_api_key("invalid-key")
        assert exc_info.value.status_code == 403
        assert "无效的 API Key" in exc_info.value.detail

    def test_valid_api_key_returns_key(self):
        """有效API Key应正常返回"""
        result = get_current_api_key("test-api-key-123")
        assert result == "test-api-key-123"


class TestContractGenerateAuth:
    """测试 /contracts/generate 端点鉴权"""

    def test_missing_api_key_returns_401(self):
        """缺少API Key时应返回401"""
        response = client.post(
            "/contracts/generate",
            json={"vendor": "测试厂商"},
        )
        assert response.status_code == 401
        assert "缺少 X-API-Key" in response.json()["detail"]

    def test_invalid_api_key_returns_403(self):
        """无效API Key时应返回403"""
        response = client.post(
            "/contracts/generate",
            json={"vendor": "测试厂商"},
            headers={"X-API-Key": "invalid-key"},
        )
        assert response.status_code == 403
        assert "无效的 API Key" in response.json()["detail"]

    def test_valid_api_key_succeeds(self):
        """有效API Key时应成功"""
        response = client.post(
            "/contracts/generate",
            json={"vendor": "测试厂商"},
            headers={"X-API-Key": "test-api-key-123"},
        )
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True


class TestProvenanceInitAuth:
    """测试 /provenance/init 端点鉴权"""

    def test_missing_api_key_returns_401(self):
        """缺少API Key时应返回401"""
        response = client.post(
            "/provenance/init",
            json={},
        )
        assert response.status_code == 401
        assert "缺少 X-API-Key" in response.json()["detail"]

    def test_invalid_api_key_returns_403(self):
        """无效API Key时应返回403"""
        response = client.post(
            "/provenance/init",
            json={},
            headers={"X-API-Key": "wrong-key"},
        )
        assert response.status_code == 403
        assert "无效的 API Key" in response.json()["detail"]

    def test_valid_api_key_succeeds(self):
        """有效API Key时应成功"""
        response = client.post(
            "/provenance/init",
            json={"with_example": True},
            headers={"X-API-Key": "test-api-key-123"},
        )
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True


class TestProvenanceValidateAuth:
    """测试 /provenance/validate 端点鉴权"""

    def test_missing_api_key_returns_401(self):
        """缺少API Key时应返回401"""
        response = client.post(
            "/provenance/validate",
            json={"provenance_data": {"model_name": "test"}},
        )
        assert response.status_code == 401
        assert "缺少 X-API-Key" in response.json()["detail"]

    def test_invalid_api_key_returns_403(self):
        """无效API Key时应返回403"""
        response = client.post(
            "/provenance/validate",
            json={"provenance_data": {"model_name": "test"}},
            headers={"X-API-Key": "not-a-valid-key"},
        )
        assert response.status_code == 403
        assert "无效的 API Key" in response.json()["detail"]

    def test_valid_api_key_succeeds(self):
        """有效API Key时应成功"""
        valid_data = {
            "model_name": "GPT-4",
            "version": "2024.01.01",
            "generated_at": "2024-01-15T10:30:00",
            "developer_signoff": "测试",
            "audit_status": "pending",
            "files_changed": ["test.py"],
        }
        response = client.post(
            "/provenance/validate",
            json={"provenance_data": valid_data},
            headers={"X-API-Key": "test-api-key-456"},
        )
        assert response.status_code == 200
        data = response.json()
        assert data["is_valid"] is True


class TestPublicEndpointsNoAuth:
    """测试公开端点（不需要鉴权）"""

    def test_health_no_auth_required(self):
        """健康检查不需要鉴权"""
        response = client.get("/health")
        assert response.status_code == 200
        assert response.json()["status"] == "healthy"

    def test_ready_no_auth_required(self):
        """就绪检查不需要鉴权"""
        response = client.get("/ready")
        assert response.status_code == 200

    def test_metrics_no_auth_required(self):
        """度量端点不需要鉴权"""
        response = client.get("/metrics")
        assert response.status_code == 200


if __name__ == "__main__":
    pytest.main([__file__, "-v"])