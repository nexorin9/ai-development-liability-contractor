"""核心数据模型定义"""
from dataclasses import dataclass, asdict
from datetime import datetime
from typing import Optional
import json


@dataclass
class Vendor:
    """厂商信息"""
    vendor_id: str
    name: str
    contact_person: str
    contract_date: str # ISO8601格式

    def to_json(self) -> str:
        return json.dumps(asdict(self), ensure_ascii=False, indent=2)

    @staticmethod
    def from_json(data: str) -> "Vendor":
        d = json.loads(data)
        return Vendor(**d)


@dataclass
class Project:
    """项目信息"""
    project_id: str
    name: str
    vendor_id: str
    ai_tools_used: list[str]  # AI工具列表

    def to_json(self) -> str:
        return json.dumps(asdict(self), ensure_ascii=False, indent=2)

    @staticmethod
    def from_json(data: str) -> "Project":
        d = json.loads(data)
        return Project(**d)


@dataclass
class AIModel:
    """AI模型信息"""
    model_name: str
    version: str
    provider: str  # 模型提供方
    generated_at: str  # ISO8601格式

    def to_json(self) -> str:
        return json.dumps(asdict(self), ensure_ascii=False, indent=2)

    @staticmethod
    def from_json(data: str) -> "AIModel":
        d = json.loads(data)
        return AIModel(**d)


@dataclass
class ProvenanceRecord:
    """溯源记录"""
    model_name: str
    version: str
    generated_at: str  # ISO8601格式
    developer_signoff: str  # 开发者签署人
    audit_status: str  # pending/approved/rejected
    files_changed: list[str]  # 变更文件列表
    commit_hash: Optional[str] = None
    review_status: Optional[str] = None

    def to_json(self) -> str:
        return json.dumps(asdict(self), ensure_ascii=False, indent=2)

    @staticmethod
    def from_json(data: str) -> "ProvenanceRecord":
        d = json.loads(data)
        return ProvenanceRecord(**d)


@dataclass
class ValidationResult:
    """验证结果"""
    is_valid: bool
    errors: list[str]
    warnings: list[str]

    def to_json(self) -> str:
        return json.dumps(asdict(self), ensure_ascii=False, indent=2)

    @staticmethod
    def from_json(data: str) -> "ValidationResult":
        d = json.loads(data)
        return ValidationResult(**d)