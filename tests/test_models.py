"""数据模型单元测试"""
import json
import sys
sys.path.insert(0, "src")

from models import Vendor, Project, AIModel, ProvenanceRecord, ValidationResult


class TestVendor:
    def test_to_json(self):
        vendor = Vendor(
            vendor_id="V001",
            name="某HIS厂商",
            contact_person="张三",
            contract_date="2025-01-15"
        )
        result = vendor.to_json()
        assert "V001" in result
        assert "某HIS厂商" in result

    def test_from_json(self):
        data = json.dumps({
            "vendor_id": "V001",
            "name": "某HIS厂商",
            "contact_person": "张三",
            "contract_date": "2025-01-15"
        })
        vendor = Vendor.from_json(data)
        assert vendor.vendor_id == "V001"
        assert vendor.name == "某HIS厂商"


class TestProject:
    def test_to_json(self):
        project = Project(
            project_id="P001",
            name="电子病历升级项目",
            vendor_id="V001",
            ai_tools_used=["GPT-4", "Claude"]
        )
        result = project.to_json()
        assert "P001" in result
        assert "GPT-4" in result

    def test_from_json(self):
        data = json.dumps({
            "project_id": "P001",
            "name": "电子病历升级项目",
            "vendor_id": "V001",
            "ai_tools_used": ["GPT-4", "Claude"]
        })
        project = Project.from_json(data)
        assert project.project_id == "P001"
        assert "GPT-4" in project.ai_tools_used


class TestAIModel:
    def test_to_json(self):
        model = AIModel(
            model_name="GPT-4",
            version="4.0",
            provider="OpenAI",
            generated_at="2025-01-15T10:30:00Z"
        )
        result = model.to_json()
        assert "GPT-4" in result
        assert "4.0" in result

    def test_from_json(self):
        data = json.dumps({
            "model_name": "GPT-4",
            "version": "4.0",
            "provider": "OpenAI",
            "generated_at": "2025-01-15T10:30:00Z"
        })
        model = AIModel.from_json(data)
        assert model.model_name == "GPT-4"


class TestProvenanceRecord:
    def test_to_json(self):
        record = ProvenanceRecord(
            model_name="GPT-4",
            version="4.0",
            generated_at="2025-01-15T10:30:00Z",
            developer_signoff="李四",
            audit_status="pending",
            files_changed=["src/ai_helper.py", "tests/test_ai.py"],
            commit_hash="abc123",
            review_status="approved"
        )
        result = record.to_json()
        assert "GPT-4" in result
        assert "abc123" in result

    def test_from_json(self):
        data = json.dumps({
            "model_name": "GPT-4",
            "version": "4.0",
            "generated_at": "2025-01-15T10:30:00Z",
            "developer_signoff": "李四",
            "audit_status": "pending",
            "files_changed": ["src/ai_helper.py"],
            "commit_hash": "abc123"
        })
        record = ProvenanceRecord.from_json(data)
        assert record.model_name == "GPT-4"
        assert record.commit_hash == "abc123"


class TestValidationResult:
    def test_valid_result(self):
        result = ValidationResult(
            is_valid=True,
            errors=[],
            warnings=["注意：某些字段为可选"]
        )
        assert result.is_valid is True
        assert len(result.warnings) == 1

    def test_invalid_result(self):
        result = ValidationResult(
            is_valid=False,
            errors=["model_name 字段缺失", "version 格式错误"],
            warnings=[]
        )
        assert result.is_valid is False
        assert len(result.errors) == 2

    def test_to_json(self):
        result = ValidationResult(
            is_valid=False,
            errors=["model_name 缺失"],
            warnings=["注意可选字段"]
        )
        data = result.to_json()
        assert "false" in data
        assert "model_name" in data