"""Schema定义单元测试"""
import json
import os
import tempfile
import pytest
from src.schema_def import (
    ProvenanceSchema,
    ProvenanceRecordCreator,
    PROVENANCE_SCHEMA,
    SCHEMA_VERSION,
    get_schema_fields,
    validate_schema_version,
    create_blank_template,
    create_example_template
)


class TestProvenanceSchema:
    """ProvenanceSchema类测试"""

    def test_schema_version(self):
        """测试默认Schema版本"""
        schema = ProvenanceSchema()
        assert schema.get_version() == SCHEMA_VERSION

    def test_custom_version(self):
        """测试自定义版本"""
        schema = ProvenanceSchema(version="2.0")
        assert schema.get_version() == "2.0"

    def test_to_json(self):
        """测试JSON输出"""
        schema = ProvenanceSchema()
        json_str = schema.to_json()
        parsed = json.loads(json_str)
        assert parsed["title"] == "AI辅助开发溯源记录"
        assert parsed["version"] == SCHEMA_VERSION

    def test_to_dict(self):
        """测试字典输出"""
        schema = ProvenanceSchema()
        d = schema.to_dict()
        assert isinstance(d, dict)
        assert "properties" in d
        assert "required" in d

    def test_get_schema_fields(self):
        """测试获取字段列表"""
        schema = ProvenanceSchema()
        fields = schema.get_schema_fields()
        assert len(fields) > 0

        field_names = [f["name"] for f in fields]
        assert "model_name" in field_names
        assert "version" in field_names
        assert "generated_at" in field_names
        assert "audit_status" in field_names

    def test_required_fields(self):
        """测试必填字段"""
        schema = ProvenanceSchema()
        required = schema.get_required_fields()
        assert "model_name" in required
        assert "version" in required
        assert "generated_at" in required
        assert "developer_signoff" in required
        assert "audit_status" in required
        assert "files_changed" in required

    def test_optional_fields(self):
        """测试可选字段"""
        schema = ProvenanceSchema()
        optional = schema.get_optional_fields()
        assert "commit_hash" in optional
        assert "review_status" in optional

    def test_validate_schema_version_same(self):
        """测试版本兼容性：相同版本"""
        schema = ProvenanceSchema()
        assert schema.validate_schema_version("1.0") is True

    def test_validate_schema_version_major(self):
        """测试版本兼容性：主版本号相同"""
        schema = ProvenanceSchema()
        assert schema.validate_schema_version("1.1") is True
        assert schema.validate_schema_version("1.2") is True

    def test_validate_schema_version_incompatible(self):
        """测试版本兼容性：不兼容"""
        schema = ProvenanceSchema()
        assert schema.validate_schema_version("2.0") is False
        assert schema.validate_schema_version("3.0") is False

    def test_validate_schema_version_invalid(self):
        """测试版本兼容性：无效版本格式"""
        schema = ProvenanceSchema()
        assert schema.validate_schema_version("invalid") is False
        assert schema.validate_schema_version("") is False


class TestConvenienceFunctions:
    """便捷函数测试"""

    def test_get_schema_fields(self):
        """测试便捷函数get_schema_fields"""
        fields = get_schema_fields()
        assert len(fields) > 0
        field_names = [f["name"] for f in fields]
        assert "model_name" in field_names

    def test_validate_schema_version(self):
        """测试便捷函数validate_schema_version"""
        assert validate_schema_version("1.0") is True
        assert validate_schema_version("2.0") is False


class TestPROVENANCE_SCHEMA:
    """PROVENANCE_SCHEMA常量测试"""

    def test_schema_structure(self):
        """测试Schema结构完整性"""
        assert "$schema" in PROVENANCE_SCHEMA
        assert "title" in PROVENANCE_SCHEMA
        assert "type" in PROVENANCE_SCHEMA
        assert PROVENANCE_SCHEMA["type"] == "object"

    def test_required_fields_present(self):
        """测试必填字段存在"""
        required = PROVENANCE_SCHEMA.get("required", [])
        assert "model_name" in required
        assert "version" in required
        assert "generated_at" in required

    def test_properties_fields(self):
        """测试properties中的字段定义"""
        props = PROVENANCE_SCHEMA.get("properties", {})
        assert "model_name" in props
        assert props["model_name"]["type"] == "string"
        assert "audit_status" in props
        assert props["audit_status"]["enum"] == ["pending", "approved", "rejected"]

    def test_files_changed_array(self):
        """测试files_changed为数组类型"""
        props = PROVENANCE_SCHEMA.get("properties", {})
        assert props["files_changed"]["type"] == "array"
        assert props["files_changed"]["minItems"] == 1

    def test_version_field_pattern(self):
        """测试version字段格式正则"""
        props = PROVENANCE_SCHEMA.get("properties", {})
        version_def = props["version"]
        assert "pattern" in version_def
        assert version_def["pattern"] == r"^[0-9]+\.[0-9]+\.[0-9]+$"


class TestProvenanceRecordCreator:
    """ProvenanceRecordCreator类测试"""

    def test_create_from_interactive(self):
        """测试交互式创建溯源记录"""
        creator = ProvenanceRecordCreator()
        result = creator.create_from_interactive(
            model_name="gpt-4",
            version="1.0.0",
            generated_at="2025-01-15T10:30:00",
            developer_signoff="张工",
            audit_status="pending",
            files_changed=["src/his_adapter.py", "src/patient_repo.py"]
        )
        assert result is creator
        record = creator.get_record()
        assert record["model_name"] == "gpt-4"
        assert record["version"] == "1.0.0"
        assert record["developer_signoff"] == "张工"
        assert len(record["files_changed"]) == 2

    def test_create_from_interactive_with_optional(self):
        """测试交互式创建（含可选字段）"""
        creator = ProvenanceRecordCreator()
        creator.create_from_interactive(
            model_name="claude-3",
            version="2.0.0",
            generated_at="2025-02-20T14:00:00",
            developer_signoff="李工",
            audit_status="approved",
            files_changed=["src/billing.py"],
            commit_hash="abc1234",
            review_status="external",
            description="医保计费模块优化",
            test_coverage=92.5
        )
        record = creator.get_record()
        assert record["commit_hash"] == "abc1234"
        assert record["review_status"] == "external"
        assert record["description"] == "医保计费模块优化"
        assert record["test_coverage"] == 92.5

    def test_create_from_json(self):
        """测试从JSON文件加载"""
        with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False, encoding="utf-8") as f:
            json.dump({
                "model_name": "gpt-4",
                "version": "1.0.0",
                "generated_at": "2025-01-15T10:30:00",
                "developer_signoff": "张工",
                "audit_status": "pending",
                "files_changed": ["src/test.py"]
            }, f)
            temp_path = f.name
        try:
            creator = ProvenanceRecordCreator()
            creator.create_from_json(temp_path)
            record = creator.get_record()
            assert record["model_name"] == "gpt-4"
            assert record["version"] == "1.0.0"
            assert record["developer_signoff"] == "张工"
        finally:
            os.unlink(temp_path)

    def test_create_from_dict(self):
        """测试从字典创建"""
        data = {
            "model_name": "gpt-4",
            "version": "1.0.0",
            "generated_at": "2025-01-15T10:30:00",
            "developer_signoff": "张工",
            "audit_status": "approved",
            "files_changed": ["src/test.py"]
        }
        creator = ProvenanceRecordCreator()
        creator.create_from_dict(data)
        record = creator.get_record()
        assert record["model_name"] == "gpt-4"
        assert record["audit_status"] == "approved"

    def test_create_from_csv(self):
        """测试从CSV批量导入"""
        with tempfile.NamedTemporaryFile(mode="w", suffix=".csv", delete=False, encoding="utf-8", newline="") as f:
            f.write("model_name,version,generated_at,developer_signoff,audit_status,files_changed,commit_hash\n")
            f.write("gpt-4,1.0.0,2025-01-15T10:30:00,张工,pending,src/a.py;src/b.py,abc123\n")
            f.write("claude-3,2.0.0,2025-02-20T14:00:00,李工,approved,src/c.py,def456\n")
            temp_path = f.name
        try:
            creators = ProvenanceRecordCreator().create_from_csv(temp_path)
            assert len(creators) == 2
            assert creators[0].get_record()["model_name"] == "gpt-4"
            assert creators[0].get_record()["files_changed"] == ["src/a.py", "src/b.py"]
            assert creators[1].get_record()["model_name"] == "claude-3"
            assert creators[1].get_record()["commit_hash"] == "def456"
        finally:
            os.unlink(temp_path)

    def test_to_json(self):
        """测试输出JSON"""
        creator = ProvenanceRecordCreator()
        creator.create_from_interactive(
            model_name="gpt-4",
            version="1.0.0",
            generated_at="2025-01-15T10:30:00",
            developer_signoff="张工",
            audit_status="pending",
            files_changed=["src/test.py"]
        )
        json_str = creator.to_json()
        parsed = json.loads(json_str)
        assert parsed["model_name"] == "gpt-4"
        assert parsed["version"] == "1.0.0"

    def test_to_dict(self):
        """测试输出字典"""
        creator = ProvenanceRecordCreator()
        creator.create_from_interactive(
            model_name="gpt-4",
            version="1.0.0",
            generated_at="2025-01-15T10:30:00",
            developer_signoff="张工",
            audit_status="pending",
            files_changed=["src/test.py"]
        )
        d = creator.to_dict()
        assert isinstance(d, dict)
        assert d["model_name"] == "gpt-4"

    def test_get_record(self):
        """测试获取记录字典"""
        creator = ProvenanceRecordCreator()
        creator.create_from_interactive(
            model_name="gpt-4",
            version="1.0.0",
            generated_at="2025-01-15T10:30:00",
            developer_signoff="张工",
            audit_status="pending",
            files_changed=["src/test.py"]
        )
        record = creator.get_record()
        assert record["model_name"] == "gpt-4"
        # 确保返回的是副本而非原对象
        record["model_name"] = "modified"
        assert creator.get_record()["model_name"] == "gpt-4"


class TestTemplateFunctions:
    """模板创建函数测试"""

    def test_create_blank_template(self):
        """测试空白模板创建"""
        template_str = create_blank_template()
        template = json.loads(template_str)
        assert template["model_name"] == ""
        assert template["audit_status"] == "pending"
        assert isinstance(template["files_changed"], list)

    def test_create_example_template(self):
        """测试示例模板创建"""
        template_str = create_example_template()
        template = json.loads(template_str)
        assert template["model_name"] == "gpt-4"
        assert template["version"] == "1.0.0"
        assert template["developer_signoff"] == "张工"
        assert len(template["files_changed"]) == 3
        assert template["test_coverage"] == 85.5


class TestSchemaMigration:
    """SchemaMigration类测试"""

    def test_migrate_v1_to_v2_basic(self):
        """测试V1到V2基本迁移"""
        from src.schema_def import SchemaMigration, SCHEMA_VERSION_V2

        v1_record = {
            "model_name": "gpt-4",
            "version": "1.0.0",
            "generated_at": "2025-01-15T10:30:00",
            "developer_signoff": "张工",
            "audit_status": "pending",
            "files_changed": ["src/his_adapter.py"]
        }

        migrated = SchemaMigration.migrate_v1_to_v2(v1_record)

        assert migrated["version"] == SCHEMA_VERSION_V2
        # model_name 无 "/" 时 ai_provider 默认为空（待补全）
        assert migrated["ai_provider"] == ""
        assert migrated["risk_level"] == "medium"  # 默认值
        assert migrated["human_review_required"] is False  # 默认值
        # 原有字段保持不变
        assert migrated["model_name"] == "gpt-4"
        assert migrated["developer_signoff"] == "张工"

    def test_migrate_v1_to_v2_with_provider_format(self):
        """测试V1到V2迁移（provider/model格式）"""
        from src.schema_def import SchemaMigration

        v1_record = {
            "model_name": "openai/gpt-4",
            "version": "1.0.0",
            "generated_at": "2025-01-15T10:30:00",
            "developer_signoff": "张工",
            "audit_status": "approved",
            "files_changed": ["src/billing.py"]
        }

        migrated = SchemaMigration.migrate_v1_to_v2(v1_record)

        assert migrated["ai_provider"] == "openai"
        assert migrated["model_name"] == "openai/gpt-4"

    def test_migrate_v1_to_v2_preserves_existing_v2_fields(self):
        """测试V1到V2迁移（已有V2字段时保留）"""
        from src.schema_def import SchemaMigration

        v1_record = {
            "model_name": "claude-3",
            "version": "1.0.0",
            "generated_at": "2025-01-15T10:30:00",
            "developer_signoff": "李工",
            "audit_status": "approved",
            "files_changed": ["src/patient.py"],
            "risk_level": "high",
            "human_review_required": True
        }

        migrated = SchemaMigration.migrate_v1_to_v2(v1_record)

        # 已有字段保留，不覆盖
        assert migrated["risk_level"] == "high"
        assert migrated["human_review_required"] is True

    def test_migrate_to_version_same(self):
        """测试同版本迁移（无需迁移）"""
        from src.schema_def import SchemaMigration

        v1_record = {
            "model_name": "gpt-4",
            "version": "1.0.0",
            "generated_at": "2025-01-15T10:30:00",
            "developer_signoff": "张工",
            "audit_status": "pending",
            "files_changed": ["src/test.py"]
        }

        migrated = SchemaMigration.migrate_to_version(v1_record, "1.0")
        assert migrated == v1_record

    def test_migrate_to_version_v1_to_v2(self):
        """测试通用迁移方法 V1->V2"""
        from src.schema_def import SchemaMigration, SCHEMA_VERSION_V2

        v1_record = {
            "model_name": "gpt-4",
            "version": "1.0.0",
            "generated_at": "2025-01-15T10:30:00",
            "developer_signoff": "张工",
            "audit_status": "pending",
            "files_changed": ["src/test.py"]
        }

        migrated = SchemaMigration.migrate_to_version(v1_record, "2.0")
        assert migrated["version"] == SCHEMA_VERSION_V2
        assert "ai_provider" in migrated

    def test_migrate_to_version_unsupported(self):
        """测试不支持的迁移路径"""
        from src.schema_def import SchemaMigration

        v1_record = {
            "model_name": "gpt-4",
            "version": "1.0.0",
            "generated_at": "2025-01-15T10:30:00",
            "developer_signoff": "张工",
            "audit_status": "pending",
            "files_changed": ["src/test.py"]
        }

        import pytest
        with pytest.raises(ValueError, match="不支持的迁移路径"):
            SchemaMigration.migrate_to_version(v1_record, "3.0")


class TestSchemaVersionV2:
    """Schema V2版本测试"""

    def test_schema_v2_instance(self):
        """测试V2 Schema实例化"""
        from src.schema_def import ProvenanceSchema, SCHEMA_VERSION_V2

        schema = ProvenanceSchema(version="2.0")
        assert schema.get_version() == SCHEMA_VERSION_V2
        assert "ai_provider" in schema.get_required_fields()

    def test_schema_v2_required_fields(self):
        """测试V2必填字段"""
        from src.schema_def import ProvenanceSchema

        schema = ProvenanceSchema(version="2.0")
        required = schema.get_required_fields()
        assert "ai_provider" in required
        assert "model_name" in required
        assert "version" in required

    def test_schema_v2_optional_fields(self):
        """测试V2可选字段"""
        from src.schema_def import ProvenanceSchema

        schema = ProvenanceSchema(version="2.0")
        optional = schema.get_optional_fields()
        assert "risk_level" in optional
        assert "human_review_required" in optional
        assert "commit_hash" in optional

    def test_schema_v2_validation(self):
        """测试V2 Schema验证"""
        from src.schema_def import ProvenanceValidator

        v2_data = {
            "model_name": "gpt-4",
            "version": "1.0.0",
            "generated_at": "2025-01-15T10:30:00",
            "developer_signoff": "张工",
            "audit_status": "pending",
            "files_changed": ["src/test.py"],
            "ai_provider": "openai",
            "risk_level": "low"
        }

        validator = ProvenanceValidator()
        result = validator.validate(v2_data)
        assert result.is_valid is True

    def test_schema_v2_validation_missing_ai_provider(self):
        """测试V2 Schema验证（缺少ai_provider）"""
        from src.schema_def import ProvenanceValidator, ProvenanceSchema

        v2_data = {
            "model_name": "gpt-4",
            "version": "1.0.0",
            "generated_at": "2025-01-15T10:30:00",
            "developer_signoff": "张工",
            "audit_status": "pending",
            "files_changed": ["src/test.py"]
            # 缺少 ai_provider
        }

        # 使用V2 Schema的Validator
        validator = ProvenanceValidator()
        validator.schema = ProvenanceSchema(version="2.0")
        result = validator.validate(v2_data)
        assert result.is_valid is False
        error_fields = [e["field"] for e in result.errors]
        assert "ai_provider" in error_fields

    def test_validate_with_version(self):
        """测试按指定版本校验"""
        from src.schema_def import ProvenanceSchema

        schema = ProvenanceSchema(version="2.0")
        v1_data = {
            "model_name": "gpt-4",
            "version": "1.0.0",
            "generated_at": "2025-01-15T10:30:00",
            "developer_signoff": "张工",
            "audit_status": "pending",
            "files_changed": ["src/test.py"]
        }

        # 用V2校验V1数据（缺少ai_provider）
        result = schema.validate_with_version(v1_data, "2.0")
        assert result.is_valid is False

        # 用V1校验V1数据（应通过）
        result = schema.validate_with_version(v1_data, "1.0")
        assert result.is_valid is True

    def test_is_compatible(self):
        """测试版本兼容性判断"""
        from src.schema_def import ProvenanceSchema

        schema = ProvenanceSchema(version="1.0")
        assert schema.is_compatible("1.0") is True
        assert schema.is_compatible("1.1") is True
        assert schema.is_compatible("1.9") is True
        assert schema.is_compatible("2.0") is False
        assert schema.is_compatible("3.0") is False

    def test_get_available_versions(self):
        """测试获取可用版本列表"""
        from src.schema_def import ProvenanceSchema

        versions = ProvenanceSchema.get_available_versions()
        assert "1.0" in versions
        assert "2.0" in versions
