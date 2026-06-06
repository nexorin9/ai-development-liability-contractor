"""机器可读溯源JSON Schema定义与验证引擎"""
from typing import Any
import json
import sqlite3
import os
from datetime import datetime

# 当前Schema版本
SCHEMA_VERSION = "1.0"
SCHEMA_VERSION_V2 = "2.0"

# 溯源JSON Schema定义（V1）
PROVENANCE_SCHEMA_V1 = {
    "$schema": "http://json-schema.org/draft-07/schema#",
    "title": "AI辅助开发溯源记录",
    "description": "医院信息科与HIS厂商定制开发契约的AI生成代码溯源Schema",
    "type": "object",
    "version": SCHEMA_VERSION,
    "required": [
        "model_name",
        "version",
        "generated_at",
        "developer_signoff",
        "audit_status",
        "files_changed"
    ],
    "properties": {
        "model_name": {
            "type": "string",
            "description": "AI模型/工具名称",
            "minLength": 1
        },
        "version": {
            "type": "string",
            "description": "模型版本号",
            "pattern": "^[0-9]+\\.[0-9]+\\.[0-9]+$"
        },
        "generated_at": {
            "type": "string",
            "description": "生成时间（ISO8601格式）",
            "format": "date-time"
        },
        "developer_signoff": {
            "type": "string",
            "description": "开发者签署人姓名",
            "minLength": 1
        },
        "audit_status": {
            "type": "string",
            "description": "审核状态",
            "enum": ["pending", "approved", "rejected"]
        },
        "files_changed": {
            "type": "array",
            "description": "变更文件列表",
            "items": {
                "type": "string",
                "description": "文件路径"
            },
            "minItems": 1
        },
        "commit_hash": {
            "type": "string",
            "description": "代码提交哈希值（可选）",
            "pattern": "^[a-f0-9]{7,40}$"
        },
        "review_status": {
            "type": "string",
            "description": "代码审查状态（可选）",
            "enum": ["none", "internal", "external", "approved"]
        },
        "description": {
            "type": "string",
            "description": "变更说明（可选）"
        },
        "test_coverage": {
            "type": "number",
            "description": "测试覆盖率（可选，0-100）",
            "minimum": 0,
            "maximum": 100
        }
    }
}

# 溯源JSON Schema定义（V2）- 新增字段：risk_level, ai_provider
PROVENANCE_SCHEMA_V2 = {
    "$schema": "http://json-schema.org/draft-07/schema#",
    "title": "AI辅助开发溯源记录",
    "description": "医院信息科与HIS厂商定制开发契约的AI生成代码溯源Schema V2",
    "type": "object",
    "version": SCHEMA_VERSION_V2,
    "required": [
        "model_name",
        "version",
        "generated_at",
        "developer_signoff",
        "audit_status",
        "files_changed",
        "ai_provider"
    ],
    "properties": {
        "model_name": {
            "type": "string",
            "description": "AI模型/工具名称",
            "minLength": 1
        },
        "version": {
            "type": "string",
            "description": "模型版本号",
            "pattern": "^[0-9]+\\.[0-9]+\\.[0-9]+$"
        },
        "generated_at": {
            "type": "string",
            "description": "生成时间（ISO8601格式）",
            "format": "date-time"
        },
        "developer_signoff": {
            "type": "string",
            "description": "开发者签署人姓名",
            "minLength": 1
        },
        "audit_status": {
            "type": "string",
            "description": "审核状态",
            "enum": ["pending", "approved", "rejected"]
        },
        "files_changed": {
            "type": "array",
            "description": "变更文件列表",
            "items": {
                "type": "string",
                "description": "文件路径"
            },
            "minItems": 1
        },
        "commit_hash": {
            "type": "string",
            "description": "代码提交哈希值（可选）",
            "pattern": "^[a-f0-9]{7,40}$"
        },
        "review_status": {
            "type": "string",
            "description": "代码审查状态（可选）",
            "enum": ["none", "internal", "external", "approved"]
        },
        "description": {
            "type": "string",
            "description": "变更说明（可选）"
        },
        "test_coverage": {
            "type": "number",
            "description": "测试覆盖率（可选，0-100）",
            "minimum": 0,
            "maximum": 100
        },
        "ai_provider": {
            "type": "string",
            "description": "AI服务提供方（V2新增，必填）",
            "minLength": 1
        },
        "risk_level": {
            "type": "string",
            "description": "风险等级（V2新增，可选）：low/medium/high",
            "enum": ["low", "medium", "high"]
        },
        "human_review_required": {
            "type": "boolean",
            "description": "是否需要人工复核（V2新增）",
            "default": False
        }
    }
}

# 默认使用V1
PROVENANCE_SCHEMA = PROVENANCE_SCHEMA_V1.copy()


class ProvenanceSchema:
    """溯源Schema类，提供Schema输出和字段信息"""

    _SCHEMA_REGISTRY = {
        "1.0": PROVENANCE_SCHEMA_V1,
        "2.0": PROVENANCE_SCHEMA_V2,
    }

    def __init__(self, version: str = SCHEMA_VERSION):
        self.version = version
        base_schema = self._SCHEMA_REGISTRY.get(version, PROVENANCE_SCHEMA_V1)
        self.schema = base_schema.copy()

    def to_json(self) -> str:
        """输出Schema JSON字符串"""
        return json.dumps(self.schema, ensure_ascii=False, indent=2)

    def to_dict(self) -> dict[str, Any]:
        """输出Schema字典"""
        return self.schema.copy()

    def get_schema_fields(self) -> list[dict[str, Any]]:
        """返回字段列表及类型说明"""
        fields = []
        props = self.schema.get("properties", {})
        required = self.schema.get("required", [])

        for field_name, field_def in props.items():
            fields.append({
                "name": field_name,
                "type": field_def.get("type"),
                "description": field_def.get("description", ""),
                "required": field_name in required,
                "enum": field_def.get("enum"),
                "pattern": field_def.get("pattern"),
                "format": field_def.get("format"),
                "minLength": field_def.get("minLength"),
                "minItems": field_def.get("minItems"),
                "minimum": field_def.get("minimum"),
                "maximum": field_def.get("maximum")
            })
        return fields

    def validate_schema_version(self, target_version: str) -> bool:
        """检查Schema版本兼容性（同主版本号兼容）"""
        try:
            major_current = int(self.version.split(".")[0])
            major_target = int(target_version.split(".")[0])
            return major_current == major_target
        except (ValueError, IndexError):
            return False

    def is_compatible(self, other_version: str) -> bool:
        """判断两个Schema版本是否兼容（主版本号相同则兼容）"""
        try:
            major_current = int(self.version.split(".")[0])
            major_other = int(other_version.split(".")[0])
            return major_current == major_other
        except (ValueError, IndexError):
            return False

    def validate_with_version(self, data: dict[str, Any], target_version: str) -> "ValidationResult":
        """按指定版本校验数据

        Args:
            data: 待验证的溯源数据
            target_version: 要使用的Schema版本

        Returns:
            验证结果
        """
        validator = ProvenanceValidator()
        schema_for_validation = ProvenanceSchema(version=target_version)
        validator.schema = schema_for_validation
        return validator.validate(data)

    def get_version(self) -> str:
        """获取当前Schema版本"""
        return self.version

    def get_required_fields(self) -> list[str]:
        """获取必填字段列表"""
        return self.schema.get("required", [])

    def get_optional_fields(self) -> list[str]:
        """获取可选字段列表"""
        all_fields = set(self.schema.get("properties", {}).keys())
        required = set(self.schema.get("required", []))
        return list(all_fields - required)

    @classmethod
    def get_available_versions(cls) -> list[str]:
        """获取所有可用的Schema版本"""
        return list(cls._SCHEMA_REGISTRY.keys())


class SchemaMigration:
    """Schema版本迁移类，提供版本迁移方法"""

    @staticmethod
    def migrate_v1_to_v2(data: dict[str, Any]) -> dict[str, Any]:
        """从V1迁移到V2

        V2新增必填字段 ai_provider，从 model_name 中提取或置空待补全
        V2新增可选字段 risk_level（默认 medium）、human_review_required（默认 False）

        Args:
            data: V1版本的溯源记录

        Returns:
            V2版本的溯源记录
        """
        migrated = data.copy()

        # 确保 version 更新为 2.0
        migrated["version"] = SCHEMA_VERSION_V2

        # V2新增必填字段：ai_provider
        # 从 model_name 格式 "provider/model-name" 中提取 provider
        model_name = migrated.get("model_name", "")
        if "/" in model_name:
            migrated["ai_provider"] = model_name.split("/")[0]
        else:
            migrated["ai_provider"] = ""  # 待补全

        # V2新增可选字段
        if "risk_level" not in migrated:
            migrated["risk_level"] = "medium"

        if "human_review_required" not in migrated:
            migrated["human_review_required"] = False

        return migrated

    @staticmethod
    def migrate_to_version(data: dict[str, Any], target_version: str) -> dict[str, Any]:
        """通用迁移方法

        Args:
            data: 源版本的溯源记录
            target_version: 目标版本号

        Returns:
            目标版本的溯源记录
        """
        source_version = data.get("version", SCHEMA_VERSION)

        # 解析版本号
        try:
            major_source = int(source_version.split(".")[0])
            major_target = int(target_version.split(".")[0])
        except (ValueError, IndexError):
            raise ValueError(f"无效的版本号: source={source_version}, target={target_version}")

        # 同一版本无需迁移
        if major_source == major_target:
            return data.copy()

        # V1 -> V2
        if major_source == 1 and major_target == 2:
            return SchemaMigration.migrate_v1_to_v2(data)

        # 不支持的迁移路径
        raise ValueError(f"不支持的迁移路径: {source_version} -> {target_version}")


def get_schema_fields() -> list[dict[str, Any]]:
    """便捷函数：获取字段列表"""
    schema = ProvenanceSchema()
    return schema.get_schema_fields()


def validate_schema_version(target_version: str) -> bool:
    """便捷函数：检查版本兼容性"""
    schema = ProvenanceSchema()
    return schema.validate_schema_version(target_version)


class ProvenanceRecordCreator:
    """溯源记录创建器，提供交互式或文件导入方式创建溯源记录"""

    def __init__(self):
        self.record: dict[str, Any] = {}

    def create_from_interactive(
        self,
        model_name: str,
        version: str,
        generated_at: str,
        developer_signoff: str,
        audit_status: str,
        files_changed: list[str],
        commit_hash: str | None = None,
        review_status: str | None = None,
        description: str | None = None,
        test_coverage: float | None = None
    ) -> "ProvenanceRecordCreator":
        """通过CLI交互式收集字段创建溯源记录"""
        self.record = {
            "model_name": model_name,
            "version": version,
            "generated_at": generated_at,
            "developer_signoff": developer_signoff,
            "audit_status": audit_status,
            "files_changed": files_changed
        }
        if commit_hash is not None:
            self.record["commit_hash"] = commit_hash
        if review_status is not None:
            self.record["review_status"] = review_status
        if description is not None:
            self.record["description"] = description
        if test_coverage is not None:
            self.record["test_coverage"] = test_coverage
        return self

    def create_from_json(self, json_path: str) -> "ProvenanceRecordCreator":
        """从JSON文件加载溯源记录"""
        with open(json_path, "r", encoding="utf-8") as f:
            self.record = json.load(f)
        return self

    def create_from_dict(self, data: dict[str, Any]) -> "ProvenanceRecordCreator":
        """从字典对象创建溯源记录"""
        self.record = data.copy()
        return self

    def create_from_csv(self, csv_path: str) -> list["ProvenanceRecordCreator"]:
        """从CSV批量导入溯源记录（每行一个记录）"""
        import csv
        creators = []
        with open(csv_path, "r", encoding="utf-8", newline="") as f:
            reader = csv.DictReader(f)
            for row in reader:
                creator = ProvenanceRecordCreator()
                files_changed = row.get("files_changed", "")
                creator.record = {
                    "model_name": row.get("model_name", ""),
                    "version": row.get("version", ""),
                    "generated_at": row.get("generated_at", ""),
                    "developer_signoff": row.get("developer_signoff", ""),
                    "audit_status": row.get("audit_status", "pending"),
                    "files_changed": [f.strip() for f in files_changed.split(";") if f.strip()]
                }
                if row.get("commit_hash"):
                    creator.record["commit_hash"] = row["commit_hash"]
                if row.get("review_status"):
                    creator.record["review_status"] = row["review_status"]
                if row.get("description"):
                    creator.record["description"] = row["description"]
                if row.get("test_coverage"):
                    try:
                        creator.record["test_coverage"] = float(row["test_coverage"])
                    except ValueError:
                        pass
                creators.append(creator)
        return creators

    def to_json(self) -> str:
        """输出符合PROVENANCE_SCHEMA的JSON"""
        return json.dumps(self.record, ensure_ascii=False, indent=2)

    def to_dict(self) -> dict[str, Any]:
        """输出字典格式"""
        return self.record.copy()

    def get_record(self) -> dict[str, Any]:
        """获取溯源记录字典"""
        return self.record.copy()


def create_blank_template() -> str:
    """创建空白溯源记录模板JSON"""
    template = {
        "model_name": "",
        "version": "",
        "generated_at": "",
        "developer_signoff": "",
        "audit_status": "pending",
        "files_changed": [""],
        "commit_hash": "",
        "review_status": "none",
        "description": "",
        "test_coverage": 0
    }
    return json.dumps(template, ensure_ascii=False, indent=2)


def create_example_template() -> str:
    """创建含示例值的溯源记录模板JSON"""
    from datetime import datetime, timedelta
    example_time = (datetime.now() - timedelta(days=1)).isoformat()
    template = {
        "model_name": "gpt-4",
        "version": "1.0.0",
        "generated_at": example_time,
        "developer_signoff": "张工",
        "audit_status": "pending",
        "files_changed": [
            "src/his_adapter.py",
            "src/patient_repo.py",
            "tests/test_his_adapter.py"
        ],
        "commit_hash": "a1b2c3d",
        "review_status": "internal",
        "description": "HIS患者档案模块重构，AI辅助生成核心逻辑",
        "test_coverage": 85.5
    }
    return json.dumps(template, ensure_ascii=False, indent=2)


class ValidationResult:
    """验证结果类"""

    def __init__(
        self,
        is_valid: bool,
        errors: list[dict[str, str]] | None = None,
        warnings: list[dict[str, str]] | None = None
    ):
        self.is_valid = is_valid
        self.errors = errors if errors is not None else []
        self.warnings = warnings if warnings is not None else []

    def add_error(self, field: str, message: str) -> None:
        """添加错误"""
        self.errors.append({"field": field, "message": message})
        self.is_valid = False

    def add_warning(self, field: str, message: str) -> None:
        """添加警告"""
        self.warnings.append({"field": field, "message": message})

    def to_dict(self) -> dict[str, Any]:
        """转换为字典"""
        return {
            "is_valid": self.is_valid,
            "error_count": len(self.errors),
            "warning_count": len(self.warnings),
            "errors": self.errors,
            "warnings": self.warnings
        }


class ProvenanceValidator:
    """溯源JSON Schema验证器"""

    def __init__(self):
        self.schema = ProvenanceSchema()
        self.errors: list[dict[str, str]] = []
        self.warnings: list[dict[str, str]] = []

    def validate(self, provenance_json: dict[str, Any] | str) -> ValidationResult:
        """验证溯源JSON，返回验证结果"""
        self.errors = []
        self.warnings = []

        # 如果是JSON字符串，先解析
        if isinstance(provenance_json, str):
            try:
                provenance_json = json.loads(provenance_json)
            except json.JSONDecodeError as e:
                result = ValidationResult(is_valid=False)
                result.add_error("$", f"JSON格式错误: {str(e)}")
                return result

        # 执行各项验证
        self.validate_required_fields(provenance_json)
        self.validate_field_types(provenance_json)
        self.validate_enum_values(provenance_json)
        self._validate_version_format(provenance_json)
        self._validate_commit_hash(provenance_json)
        self._validate_test_coverage(provenance_json)
        self._validate_files_changed(provenance_json)

        # 检测未知字段并给出友好提示（作为警告而非错误，保留向后兼容）
        unknown_field_suggestions = self.handle_unknown_fields(provenance_json)
        for item in unknown_field_suggestions:
            field = item["field"]
            message = item["message"]
            # 尝试从数据中推断可能字段并给出修正建议
            for known_field in self.schema.to_dict().get("properties", {}).keys():
                correction = self.suggest_correction(known_field, provenance_json.get(field))
                if correction:
                    message = f"{message}；{correction}"
                    break
            self.warnings.append({"field": field, "message": message})

        is_valid = len(self.errors) == 0
        return ValidationResult(is_valid=is_valid, errors=self.errors, warnings=self.warnings)

    def validate_required_fields(self, data: dict[str, Any]) -> None:
        """检查必填字段是否存在"""
        required_fields = self.schema.get_required_fields()
        for field in required_fields:
            if field not in data or data[field] is None or data[field] == "":
                self.errors.append({
                    "field": field,
                    "message": f"必填字段 '{field}' 缺失或为空"
                })

    def validate_field_types(self, data: dict[str, Any]) -> None:
        """检查字段类型是否正确"""
        field_types = {
            "model_name": str,
            "version": str,
            "generated_at": str,
            "developer_signoff": str,
            "audit_status": str,
            "files_changed": list,
            "commit_hash": str,
            "review_status": str,
            "description": str,
            "test_coverage": (int, float)
        }

        for field, expected_type in field_types.items():
            if field not in data or data[field] is None:
                continue

            value = data[field]
            if isinstance(expected_type, tuple):
                if not any(isinstance(value, t) for t in expected_type):
                    expected_names = "/".join(t.__name__ for t in expected_type)
                    self.errors.append({
                        "field": field,
                        "message": f"字段 '{field}' 类型错误，期望 {expected_names}，实际 {type(value).__name__}"
                    })
            else:
                if not isinstance(value, expected_type):
                    self.errors.append({
                        "field": field,
                        "message": f"字段 '{field}' 类型错误，期望 {expected_type.__name__}，实际 {type(value).__name__}"
                    })

    def validate_enum_values(self, data: dict[str, Any]) -> None:
        """检查枚举字段是否合法"""
        enum_fields = {
            "audit_status": ["pending", "approved", "rejected"],
            "review_status": ["none", "internal", "external", "approved"]
        }

        for field, allowed_values in enum_fields.items():
            if field in data and data[field] is not None:
                if data[field] not in allowed_values:
                    self.errors.append({
                        "field": field,
                        "message": f"字段 '{field}' 枚举值不合法，可选值: {', '.join(allowed_values)}"
                    })

    def get_field_errors(self) -> list[dict[str, str]]:
        """返回字段级错误列表"""
        return self.errors

    def handle_unknown_fields(
        self, data: dict[str, Any]
    ) -> list[dict[str, str]]:
        """检测未知字段并给出建议"""
        unknown = []
        schema_fields = set(self.schema.to_dict().get("properties", {}).keys())
        data_fields = set(data.keys())

        unknown_fields = data_fields - schema_fields
        for field in unknown_fields:
            suggestions = self._find_similar_fields(field, schema_fields)
            if suggestions:
                unknown.append({
                    "field": field,
                    "message": f"未知字段 '{field}'，是否想要: {', '.join(suggestions)}"
                })
            else:
                unknown.append({
                    "field": field,
                    "message": f"未知字段 '{field}'，请检查拼写或移除该字段"
                })
        return unknown

    def suggest_correction(self, field: str, value: Any) -> str | None:
        """对常见格式错误给出修正建议"""
        if field == "generated_at":
            # 检查是否是日期格式错误
            if isinstance(value, str):
                if "T" not in value and " " in value:
                    return "建议将空格替换为 T，如: 2024-01-15T10:30:00"
                if len(value) == 10 and "-" in value:
                    return "建议添加时间部分，如: 2024-01-15T00:00:00"
        if field == "version":
            if isinstance(value, str) and not value.replace(".", "").replace("0-9", "").isdigit():
                return "版本号格式应为: X.Y.Z，如 1.0.0"
        if field == "commit_hash":
            if isinstance(value, str) and len(value) < 7:
                return "commit_hash 长度至少为7位"
        return None

    def format_validation_report(self, result: ValidationResult) -> str:
        """生成人类可读的验证报告"""
        lines = []
        if result.is_valid:
            lines.append("✅ 验证通过")
        else:
            lines.append("❌ 验证失败")

        if result.errors:
            lines.append(f"\n发现 {len(result.errors)} 个错误:")
            for err in result.errors:
                lines.append(f"  - [{err['field']}] {err['message']}")

        if result.warnings:
            lines.append(f"\n发现 {len(result.warnings)} 个警告:")
            for warn in result.warnings:
                lines.append(f"  - [{warn['field']}] {warn['message']}")

        return "\n".join(lines)

    def _validate_version_format(self, data: dict[str, Any]) -> None:
        """验证版本号格式"""
        if "version" in data and data["version"]:
            import re
            version_pattern = r"^[0-9]+\.[0-9]+\.[0-9]+$"
            if not re.match(version_pattern, str(data["version"])):
                self.errors.append({
                    "field": "version",
                    "message": "版本号格式错误，应为 X.Y.Z 格式，如 1.0.0"
                })

    def _validate_commit_hash(self, data: dict[str, Any]) -> None:
        """验证commit_hash格式"""
        if "commit_hash" in data and data["commit_hash"]:
            commit_hash = str(data["commit_hash"])
            if len(commit_hash) < 7:
                self.errors.append({
                    "field": "commit_hash",
                    "message": "commit_hash 长度至少为7位"
                })
            if not all(c in "0123456789abcdefABCDEF" for c in commit_hash):
                self.errors.append({
                    "field": "commit_hash",
                    "message": "commit_hash 应为十六进制字符"
                })

    def _validate_test_coverage(self, data: dict[str, Any]) -> None:
        """验证测试覆盖率范围"""
        if "test_coverage" in data and data["test_coverage"] is not None:
            try:
                coverage = float(data["test_coverage"])
                if coverage < 0 or coverage > 100:
                    self.errors.append({
                        "field": "test_coverage",
                        "message": "测试覆盖率应在 0-100 范围内"
                    })
            except (ValueError, TypeError):
                self.errors.append({
                    "field": "test_coverage",
                    "message": "test_coverage 应为数字类型"
                })

    def _validate_files_changed(self, data: dict[str, Any]) -> None:
        """验证files_changed数组"""
        if "files_changed" in data:
            if not isinstance(data["files_changed"], list):
                self.errors.append({
                    "field": "files_changed",
                    "message": "files_changed 应为数组类型"
                })
            elif len(data["files_changed"]) == 0:
                self.errors.append({
                    "field": "files_changed",
                    "message": "files_changed 至少包含一个文件"
                })
            else:
                for i, f in enumerate(data["files_changed"]):
                    if not isinstance(f, str) or not f.strip():
                        self.errors.append({
                            "field": f"files_changed[{i}]",
                            "message": "文件路径不能为空"
                        })

    def _find_similar_fields(
        self, field: str, schema_fields: set[str]
    ) -> list[str]:
        """查找相似字段名"""
        suggestions = []
        for sf in schema_fields:
            # 简单的编辑距离启发式
            if field.lower() == sf.lower():
                suggestions.append(sf)
            elif field.lower().startswith(sf.lower()) or sf.lower().startswith(field.lower()):
                suggestions.append(sf)
        return suggestions[:3]


class ProvenanceStore:
    """溯源记录SQLite持久化存储"""

    def __init__(self, db_path: str = "provenance.db"):
        """初始化存储库

        Args:
            db_path: SQLite数据库文件路径
        """
        self.db_path = db_path
        self.conn: sqlite3.Connection | None = None

    def _get_connection(self) -> sqlite3.Connection:
        """获取数据库连接"""
        if self.conn is None:
            self.conn = sqlite3.connect(self.db_path)
            self.conn.row_factory = sqlite3.Row
        return self.conn

    def init_db(self) -> None:
        """创建SQLite数据库和表结构"""
        conn = self._get_connection()
        cursor = conn.cursor()

        # 创建溯源记录表
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS provenance_records (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                vendor_id TEXT,
                vendor_name TEXT,
                project_id TEXT,
                project_name TEXT,
                model_name TEXT NOT NULL,
                version TEXT NOT NULL,
                generated_at TEXT NOT NULL,
                developer_signoff TEXT NOT NULL,
                audit_status TEXT NOT NULL,
                files_changed TEXT NOT NULL,
                commit_hash TEXT,
                review_status TEXT,
                description TEXT,
                test_coverage REAL,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
        """)

        # 创建索引以加速查询
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_vendor
            ON provenance_records(vendor_id)
        """)
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_project
            ON provenance_records(project_id)
        """)
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_generated_at
            ON provenance_records(generated_at)
        """)

        conn.commit()

    def close(self) -> None:
        """关闭数据库连接"""
        if self.conn:
            self.conn.close()
            self.conn = None

    def save_record(
        self,
        vendor_id: str | None = None,
        vendor_name: str | None = None,
        project_id: str | None = None,
        project_name: str | None = None,
        model_name: str | None = None,
        version: str | None = None,
        generated_at: str | None = None,
        developer_signoff: str | None = None,
        audit_status: str | None = None,
        files_changed: list[str] | None = None,
        commit_hash: str | None = None,
        review_status: str | None = None,
        description: str | None = None,
        test_coverage: float | None = None
    ) -> int:
        """保存溯源记录到数据库

        Returns:
            插入记录的ID
        """
        conn = self._get_connection()
        cursor = conn.cursor()

        files_changed_json = json.dumps(files_changed or [], ensure_ascii=False)

        cursor.execute("""
            INSERT INTO provenance_records (
                vendor_id, vendor_name, project_id, project_name,
                model_name, version, generated_at, developer_signoff,
                audit_status, files_changed, commit_hash, review_status,
                description, test_coverage
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            vendor_id, vendor_name, project_id, project_name,
            model_name, version, generated_at, developer_signoff,
            audit_status, files_changed_json, commit_hash, review_status,
            description, test_coverage
        ))

        conn.commit()
        return cursor.lastrowid

    def query_by_vendor(self, vendor_id: str) -> list[dict[str, Any]]:
        """按厂商查询记录

        Args:
            vendor_id: 厂商ID

        Returns:
            溯源记录列表
        """
        conn = self._get_connection()
        cursor = conn.cursor()

        cursor.execute("""
            SELECT * FROM provenance_records
            WHERE vendor_id = ?
            ORDER BY created_at DESC
        """, (vendor_id,))

        rows = cursor.fetchall()
        return [self._row_to_record(row) for row in rows]

    def query_by_project(self, project_id: str) -> list[dict[str, Any]]:
        """按项目查询记录

        Args:
            project_id: 项目ID

        Returns:
            溯源记录列表
        """
        conn = self._get_connection()
        cursor = conn.cursor()

        cursor.execute("""
            SELECT * FROM provenance_records
            WHERE project_id = ?
            ORDER BY created_at DESC
        """, (project_id,))

        rows = cursor.fetchall()
        return [self._row_to_record(row) for row in rows]

    def query_by_date_range(
        self,
        start_date: str,
        end_date: str
    ) -> list[dict[str, Any]]:
        """按时间范围查询记录

        Args:
            start_date: 开始日期（ISO8601格式）
            end_date: 结束日期（ISO8601格式）

        Returns:
            溯源记录列表
        """
        conn = self._get_connection()
        cursor = conn.cursor()

        cursor.execute("""
            SELECT * FROM provenance_records
            WHERE generated_at >= ? AND generated_at <= ?
            ORDER BY generated_at DESC
        """, (start_date, end_date))

        rows = cursor.fetchall()
        return [self._row_to_record(row) for row in rows]

    def query_all(self) -> list[dict[str, Any]]:
        """查询所有溯源记录

        Returns:
            所有溯源记录列表
        """
        conn = self._get_connection()
        cursor = conn.cursor()

        cursor.execute("""
            SELECT * FROM provenance_records
            ORDER BY created_at DESC
        """)

        rows = cursor.fetchall()
        return [self._row_to_record(row) for row in rows]

    def export_records(self, output_path: str | None = None) -> str:
        """导出记录为JSONL格式

        Args:
            output_path: 输出文件路径，如果为None则返回JSONL字符串

        Returns:
            JSONL格式的记录字符串，如果指定output_path则为空字符串
        """
        conn = self._get_connection()
        cursor = conn.cursor()

        cursor.execute("""
            SELECT * FROM provenance_records
            ORDER BY created_at DESC
        """)

        rows = cursor.fetchall()
        records = [self._row_to_record(row) for row in rows]

        jsonl_lines = [json.dumps(record, ensure_ascii=False) for record in records]

        if output_path:
            with open(output_path, "w", encoding="utf-8") as f:
                f.write("\n".join(jsonl_lines))
            return ""
        else:
            return "\n".join(jsonl_lines)

    def _row_to_record(self, row: sqlite3.Row) -> dict[str, Any]:
        """将数据库行转换为记录字典"""
        record = dict(row)
        # 解析files_changed JSON
        if "files_changed" in record and record["files_changed"]:
            try:
                record["files_changed"] = json.loads(record["files_changed"])
            except json.JSONDecodeError:
                record["files_changed"] = []
        return record
