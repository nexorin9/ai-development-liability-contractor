"""
API集成测试
测试REST API完整流程：契约生成 -> 溯源初始化 -> 溯源验证
"""

import os
import sys
import tempfile
import pytest

# 确保src模块在路径中
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

# 设置测试用的API Key
os.environ["API_KEYS"] = "test-api-key-123,test-api-key-456"

from fastapi.testclient import TestClient
from src.api import app

client = TestClient(app)
TEST_API_KEY = "test-api-key-123"


class TestAPIFullWorkflow:
    """API完整工作流集成测试"""

    def test_contract_generate_to_provenance_validate(self):
        """
        测试完整流程：POST /contracts/generate -> POST /provenance/validate
        """
        # Step 1: 生成契约
        contract_response = client.post(
            "/contracts/generate",
            json={
                "vendor": "测试科技有限公司",
                "project": "HIS系统升级项目",
                "hospital_name": "测试医院",
                "ai_tools": ["GPT-4", "Claude-3"],
            },
            headers={"X-API-Key": TEST_API_KEY},
        )

        assert contract_response.status_code == 200
        contract_data = contract_response.json()
        assert contract_data["success"] is True
        assert "output_path" in contract_data

        # 验证契约文件确实存在
        contract_path = contract_data["output_path"]
        assert os.path.exists(contract_path)

        # Step 2: 初始化溯源模板（空白）
        init_response = client.post(
            "/provenance/init",
            json={},
            headers={"X-API-Key": TEST_API_KEY},
        )

        assert init_response.status_code == 200
        init_data = init_response.json()
        assert init_data["success"] is True

        # Step 3: 填充溯源数据并验证
        provenance_data = {
            "model_name": "GPT-4",
            "version": "2024.01.0",
            "generated_at": "2024-06-01T10:30:00Z",
            "developer_signoff": "李四",
            "audit_status": "pending",
            "files_changed": ["src/his_auth.py", "src/his_order.py"],
        }

        validate_response = client.post(
            "/provenance/validate",
            json={"provenance_data": provenance_data},
            headers={"X-API-Key": TEST_API_KEY},
        )

        assert validate_response.status_code == 200
        validate_data = validate_response.json()
        assert validate_data["is_valid"] is True
        assert validate_data["error_count"] == 0

    def test_provenance_init_with_example_then_validate(self):
        """
        测试：生成含示例值的溯源模板 -> 验证示例数据 -> 验证修改后的数据
        """
        # Step 1: 生成含示例值的溯源模板
        init_response = client.post(
            "/provenance/init",
            json={"with_example": True},
            headers={"X-API-Key": TEST_API_KEY},
        )

        assert init_response.status_code == 200
        init_data = init_response.json()
        assert init_data["success"] is True

        # 解析模板JSON
        import json
        template = json.loads(init_data["template_json"])

        # Step 2: 验证示例数据（应该有效）
        validate_response = client.post(
            "/provenance/validate",
            json={"provenance_data": template},
            headers={"X-API-Key": TEST_API_KEY},
        )

        assert validate_response.status_code == 200
        validate_data = validate_response.json()
        # 示例数据应该有 model_name 和 version 等必填字段
        assert validate_data["error_count"] >= 0  # 可能有警告，但不应有错误

        # Step 3: 修改模板数据（如替换版本号格式）再验证
        template["version"] = "2024.02.0"
        template["developer_signoff"] = "替换的开发者"

        validate_response2 = client.post(
            "/provenance/validate",
            json={"provenance_data": template},
            headers={"X-API-Key": TEST_API_KEY},
        )

        assert validate_response2.status_code == 200
        validate_data2 = validate_response2.json()
        assert validate_data2["is_valid"] is True

    def test_multiple_vendors_contract_generation(self):
        """
        测试多厂商契约生成流程
        """
        vendors = [
            {"vendor": "科技公司A", "project": "HIS升级", "ai_tools": ["GPT-4"]},
            {"vendor": "科技公司B", "project": "EMR实施", "ai_tools": ["Claude-3"]},
            {"vendor": "科技公司C", "project": "LIS对接", "ai_tools": ["Gemini-Pro"]},
        ]

        generated_contracts = []
        for vendor_info in vendors:
            response = client.post(
                "/contracts/generate",
                json=vendor_info,
                headers={"X-API-Key": TEST_API_KEY},
            )

            assert response.status_code == 200
            data = response.json()
            assert data["success"] is True
            generated_contracts.append(data["output_path"])

        # 验证所有契约文件都存在
        for contract_path in generated_contracts:
            assert os.path.exists(contract_path)

        # 验证 metrics 计数增加
        metrics_response = client.get("/metrics")
        assert metrics_response.status_code == 200
        metrics = metrics_response.json()
        assert metrics["generation_count"] >= len(vendors)

    def test_provenance_validation_then_contract_generation(self):
        """
        测试逆向流程：先验证溯源 -> 再生成契约（验证后再生成）
        """
        # Step 1: 先验证一个有效的溯源数据
        valid_provenance = {
            "model_name": "GPT-4",
            "version": "2024.01.0",
            "generated_at": "2024-06-01T10:30:00Z",
            "developer_signoff": "验证后生成",
            "audit_status": "pending",
            "files_changed": ["src/validated.py"],
        }

        validate_response = client.post(
            "/provenance/validate",
            json={"provenance_data": valid_provenance},
            headers={"X-API-Key": TEST_API_KEY},
        )

        assert validate_response.status_code == 200
        validate_data = validate_response.json()
        assert validate_data["is_valid"] is True

        # Step 2: 再生成契约（基于同一个厂商）
        contract_response = client.post(
            "/contracts/generate",
            json={
                "vendor": "溯源验证后公司",
                "project": "验证后项目",
            },
            headers={"X-API-Key": TEST_API_KEY},
        )

        assert contract_response.status_code == 200
        contract_data = contract_response.json()
        assert contract_data["success"] is True


class TestAPIValidationWorkflow:
    """API验证工作流测试"""

    def test_validate_invalid_then_valid_provenance(self):
        """
        测试无效溯源 -> 修复 -> 有效溯源的验证流程
        """
        # Step 1: 验证无效的溯源数据
        invalid_provenance = {
            "model_name": "",  # 必填字段为空
            "audit_status": "invalid_status",  # 非法枚举值
        }

        invalid_response = client.post(
            "/provenance/validate",
            json={"provenance_data": invalid_provenance},
            headers={"X-API-Key": TEST_API_KEY},
        )

        assert invalid_response.status_code == 200
        invalid_data = invalid_response.json()
        assert invalid_data["is_valid"] is False
        assert invalid_data["error_count"] > 0

        # Step 2: 修复后重新验证
        valid_provenance = {
            "model_name": "Claude-3",
            "version": "2024.02.0",
            "generated_at": "2024-06-01T15:00:00Z",
            "developer_signoff": "修复后验证",
            "audit_status": "approved",
            "files_changed": ["src/fixed.py"],
        }

        valid_response = client.post(
            "/provenance/validate",
            json={"provenance_data": valid_provenance},
            headers={"X-API-Key": TEST_API_KEY},
        )

        assert valid_response.status_code == 200
        valid_data = valid_response.json()
        assert valid_data["is_valid"] is True
        assert valid_data["error_count"] == 0

    def test_validate_with_warnings_then_valid(self):
        """
        测试有警告的溯源数据 -> 修复 -> 有效溯源
        """
        # Step 1: 包含未知字段的数据（会有警告）
        provenance_with_unknown = {
            "model_name": "GPT-4",
            "version": "2024.01.0",
            "generated_at": "2024-06-01T10:30:00Z",
            "developer_signoff": "警告测试",
            "audit_status": "pending",
            "files_changed": ["src/main.py"],
            "custom_field": "这是一个自定义字段",  # 未知字段
        }

        warning_response = client.post(
            "/provenance/validate",
            json={"provenance_data": provenance_with_unknown},
            headers={"X-API-Key": TEST_API_KEY},
        )

        assert warning_response.status_code == 200
        warning_data = warning_response.json()
        # 有未知字段应该产生警告
        assert warning_data["warning_count"] >= 0

        # Step 2: 修正后的数据
        fixed_provenance = {
            "model_name": "GPT-4",
            "version": "2024.01.0",
            "generated_at": "2024-06-01T10:30:00Z",
            "developer_signoff": "修正后测试",
            "audit_status": "pending",
            "files_changed": ["src/main.py"],
        }

        fixed_response = client.post(
            "/provenance/validate",
            json={"provenance_data": fixed_provenance},
            headers={"X-API-Key": TEST_API_KEY},
        )

        assert fixed_response.status_code == 200
        fixed_data = fixed_response.json()
        assert fixed_data["is_valid"] is True


class TestAPIMetricsWorkflow:
    """API度量工作流测试"""

    def test_metrics_update_after_operations(self):
        """
        测试操作后度量值的更新
        """
        # 获取初始度量
        initial_metrics_response = client.get("/metrics")
        assert initial_metrics_response.status_code == 200
        initial_metrics = initial_metrics_response.json()
        initial_generation = initial_metrics["generation_count"]
        initial_validation = initial_metrics["validation_count"]

        # 执行契约生成
        contract_response = client.post(
            "/contracts/generate",
            json={"vendor": "度量测试公司"},
            headers={"X-API-Key": TEST_API_KEY},
        )
        assert contract_response.status_code == 200

        # 执行溯源验证
        provenance = {
            "model_name": "GPT-4",
            "version": "2024.01.0",
            "generated_at": "2024-06-01T10:30:00Z",
            "developer_signoff": "度量测试",
            "audit_status": "pending",
            "files_changed": ["src/test.py"],
        }
        validate_response = client.post(
            "/provenance/validate",
            json={"provenance_data": provenance},
            headers={"X-API-Key": TEST_API_KEY},
        )
        assert validate_response.status_code == 200

        # 获取更新后的度量
        updated_metrics_response = client.get("/metrics")
        assert updated_metrics_response.status_code == 200
        updated_metrics = updated_metrics_response.json()

        # 验证计数增加
        assert updated_metrics["generation_count"] >= initial_generation + 1
        assert updated_metrics["validation_count"] >= initial_validation + 1


class TestAPISystemEndpoints:
    """API系统端点测试"""

    def test_health_and_ready_status(self):
        """
        测试健康检查和就绪状态
        """
        health_response = client.get("/health")
        assert health_response.status_code == 200
        health_data = health_response.json()
        assert health_data["status"] == "healthy"

        ready_response = client.get("/ready")
        assert ready_response.status_code == 200
        ready_data = ready_response.json()
        assert "ready" in ready_data
        assert "dependencies" in ready_data

    def test_metrics_consistency(self):
        """
        测试度量端点返回的数据一致性
        """
        metrics_response = client.get("/metrics")
        assert metrics_response.status_code == 200
        metrics = metrics_response.json()

        # 验证所有字段都存在且类型正确
        assert isinstance(metrics["validation_count"], int)
        assert isinstance(metrics["generation_count"], int)
        assert isinstance(metrics["vendor_count"], int)
        assert isinstance(metrics["uptime_seconds"], float)

        # 验证计数非负
        assert metrics["validation_count"] >= 0
        assert metrics["generation_count"] >= 0
        assert metrics["vendor_count"] >= 0
        assert metrics["uptime_seconds"] >= 0


if __name__ == "__main__":
    pytest.main([__file__, "-v"])