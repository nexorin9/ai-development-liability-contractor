"""Schema验证引擎测试"""
import json
import pytest
from src.schema_def import (
    ProvenanceValidator,
    ValidationResult,
    ProvenanceSchema
)


class TestValidationResult:
    """ValidationResult类测试"""

    def test_valid_result(self):
        result = ValidationResult(is_valid=True)
        assert result.is_valid is True
        assert len(result.errors) == 0
        assert len(result.warnings) == 0

    def test_invalid_result(self):
        result = ValidationResult(is_valid=False)
        result.add_error("model_name", "必填字段缺失")
        assert result.is_valid is False
        assert len(result.errors) == 1
        assert result.errors[0]["field"] == "model_name"

    def test_add_warning(self):
        result = ValidationResult(is_valid=True)
        result.add_warning("test_coverage", "覆盖率较低")
        assert result.is_valid is True
        assert len(result.warnings) == 1

    def test_to_dict(self):
        result = ValidationResult(is_valid=False)
        result.add_error("model_name", "必填字段缺失")
        d = result.to_dict()
        assert d["is_valid"] is False
        assert d["error_count"] == 1
        assert d["warning_count"] == 0


class TestProvenanceValidator:
    """ProvenanceValidator类测试"""

    @pytest.fixture
    def valid_provenance(self):
        return {
            "model_name": "gpt-4",
            "version": "1.0.0",
            "generated_at": "2024-01-15T10:30:00",
            "developer_signoff": "张工",
            "audit_status": "pending",
            "files_changed": ["src/his_adapter.py", "tests/test_his_adapter.py"]
        }

    @pytest.fixture
    def validator(self):
        return ProvenanceValidator()

    def test_validate_valid_provenance(self, validator, valid_provenance):
        result = validator.validate(valid_provenance)
        assert result.is_valid is True
        assert len(result.errors) == 0

    def test_validate_from_json_string(self, validator, valid_provenance):
        json_str = json.dumps(valid_provenance)
        result = validator.validate(json_str)
        assert result.is_valid is True

    def test_validate_invalid_json(self, validator):
        result = validator.validate("{invalid json}")
        assert result.is_valid is False
        assert len(result.errors) == 1
        assert "$" in result.errors[0]["field"]

    def test_validate_required_fields(self, validator):
        result = validator.validate({})
        assert result.is_valid is False
        error_fields = [e["field"] for e in result.errors]
        assert "model_name" in error_fields
        assert "version" in error_fields
        assert "generated_at" in error_fields

    def test_validate_field_types(self, validator):
        invalid_data = {
            "model_name": 123,
            "version": "1.0.0",
            "generated_at": "2024-01-15T10:30:00",
            "developer_signoff": "张工",
            "audit_status": "pending",
            "files_changed": ["src/his_adapter.py"]
        }
        result = validator.validate(invalid_data)
        assert result.is_valid is False
        error_fields = [e["field"] for e in result.errors]
        assert "model_name" in error_fields

    def test_validate_enum_values(self, validator, valid_provenance):
        valid_provenance["audit_status"] = "invalid_status"
        result = validator.validate(valid_provenance)
        assert result.is_valid is False
        error_fields = [e["field"] for e in result.errors]
        assert "audit_status" in error_fields

    def test_validate_version_format(self, validator, valid_provenance):
        valid_provenance["version"] = "invalid"
        result = validator.validate(valid_provenance)
        assert result.is_valid is False
        version_errors = [e for e in result.errors if e["field"] == "version"]
        assert len(version_errors) > 0

    def test_validate_commit_hash(self, validator, valid_provenance):
        valid_provenance["commit_hash"] = "abc"
        result = validator.validate(valid_provenance)
        assert result.is_valid is False
        commit_errors = [e for e in result.errors if e["field"] == "commit_hash"]
        assert len(commit_errors) > 0

    def test_validate_test_coverage(self, validator, valid_provenance):
        valid_provenance["test_coverage"] = 150
        result = validator.validate(valid_provenance)
        assert result.is_valid is False
        coverage_errors = [e for e in result.errors if e["field"] == "test_coverage"]
        assert len(coverage_errors) > 0

    def test_validate_files_changed_empty(self, validator, valid_provenance):
        valid_provenance["files_changed"] = []
        result = validator.validate(valid_provenance)
        assert result.is_valid is False

    def test_get_field_errors(self, validator):
        result = validator.validate({})
        errors = validator.get_field_errors()
        assert len(errors) >= 6

    def test_handle_unknown_fields(self, validator, valid_provenance):
        valid_provenance["unknown_field"] = "value"
        unknown = validator.handle_unknown_fields(valid_provenance)
        assert len(unknown) == 1
        assert "unknown_field" in unknown[0]["field"]

    def test_suggest_correction_date(self, validator):
        suggestion = validator.suggest_correction("generated_at", "2024-01-15 10:30:00")
        assert suggestion is not None
        assert "T" in suggestion

    def test_format_validation_report_valid(self, validator, valid_provenance):
        result = validator.validate(valid_provenance)
        report = validator.format_validation_report(result)
        assert "通过" in report

    def test_format_validation_report_invalid(self, validator):
        result = validator.validate({})
        report = validator.format_validation_report(result)
        assert "失败" in report

    def test_review_status_enum(self, validator, valid_provenance):
        valid_provenance["review_status"] = "invalid_review"
        result = validator.validate(valid_provenance)
        assert result.is_valid is False
        review_errors = [e for e in result.errors if e["field"] == "review_status"]
        assert len(review_errors) > 0

    def test_complete_valid_record(self, validator):
        """测试完整有效记录"""
        complete_record = {
            "model_name": "claude-3-5-sonnet",
            "version": "2.1.0",
            "generated_at": "2024-06-01T09:00:00Z",
            "developer_signoff": "李工程师",
            "audit_status": "approved",
            "files_changed": [
                "src/patient_service.py",
                "src/appointment.py",
                "tests/test_patient_service.py"
            ],
            "commit_hash": "a1b2c3d4e5f6",
            "review_status": "external",
            "description": "患者服务模块AI辅助开发",
            "test_coverage": 92.5
        }
        result = validator.validate(complete_record)
        assert result.is_valid is True
        assert len(result.errors) == 0