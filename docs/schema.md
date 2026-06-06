# AI辅助开发溯源JSON Schema 说明文档

## 概述

本 Schema 用于记录医院信息科与 HIS 厂商定制开发契约中 AI 生成代码的溯源信息，支持版本演进和跨版本迁移。

## 字段定义

### V1 字段

| 字段名 | 类型 | 必填 | 说明 |
|--------|------|------|------|
| `model_name` | string | 是 | AI 模型/工具名称，如 `gpt-4`、`claude-3` |
| `version` | string | 是 | 模型版本号，格式：`X.Y.Z`（如 `1.0.0`） |
| `generated_at` | string | 是 | 生成时间，ISO8601 格式（如 `2024-01-15T10:30:00`） |
| `developer_signoff` | string | 是 | 开发者签署人姓名 |
| `audit_status` | string | 是 | 审核状态，枚举值见下表 |
| `files_changed` | array | 是 | 变更文件列表，至少包含一个文件路径 |
| `commit_hash` | string | 否 | 代码提交哈希值，7-40 位十六进制字符 |
| `review_status` | string | 否 | 代码审查状态，枚举值：`none`、`internal`、`external`、`approved` |
| `description` | string | 否 | 变更说明 |
| `test_coverage` | number | 否 | 测试覆盖率，范围 0-100 |

### V2 新增字段

| 字段名 | 类型 | 必填 | 说明 |
|--------|------|------|------|
| `ai_provider` | string | 是 | AI 服务提供方（如 `openai`、`anthropic`、`azure`） |
| `risk_level` | string | 否 | 风险等级，枚举值：`low`、`medium`、`high` |
| `human_review_required` | boolean | 否 | 是否需要人工复核，默认 `false` |

## 枚举值说明

### audit_status（审核状态）

| 值 | 说明 |
|----|------|
| `pending` | 待审核 |
| `approved` | 已通过 |
| `rejected` | 已驳回 |

### review_status（代码审查状态）

| 值 | 说明 |
|----|------|
| `none` | 未审查 |
| `internal` | 内部审查 |
| `external` | 外部审查 |
| `approved` | 审查通过 |

### risk_level（风险等级，V2）

| 值 | 说明 |
|----|------|
| `low` | 低风险 |
| `medium` | 中风险 |
| `high` | 高风险 |

## 字段示例JSON

### V1 最小必填示例

```json
{
  "model_name": "gpt-4",
  "version": "1.0.0",
  "generated_at": "2024-01-15T10:30:00",
  "developer_signoff": "张工",
  "audit_status": "pending",
  "files_changed": [
    "src/his_adapter.py",
    "src/patient_repo.py"
  ]
}
```

### V1 完整示例

```json
{
  "model_name": "gpt-4",
  "version": "1.0.0",
  "generated_at": "2024-01-15T10:30:00",
  "developer_signoff": "张工",
  "audit_status": "approved",
  "files_changed": [
    "src/his_adapter.py",
    "src/patient_repo.py",
    "tests/test_his_adapter.py"
  ],
  "commit_hash": "a1b2c3d4e5f6",
  "review_status": "internal",
  "description": "HIS患者档案模块重构，AI辅助生成核心逻辑",
  "test_coverage": 85.5
}
```

### V2 完整示例

```json
{
  "model_name": "gpt-4",
  "version": "2.0.0",
  "generated_at": "2024-06-01T14:00:00",
  "developer_signoff": "李工",
  "audit_status": "approved",
  "files_changed": [
    "src/emr_processor.py",
    "src/audit_logger.py"
  ],
  "commit_hash": "f7e8a9b0c1d2",
  "review_status": "external",
  "description": "电子病历处理模块升级，集成AI质控",
  "test_coverage": 92.0,
  "ai_provider": "openai",
  "risk_level": "medium",
  "human_review_required": true
}
```

## 版本演进说明

### V1 → V2 变更内容

1. **新增必填字段 `ai_provider`**
   - 用于标识 AI 服务提供方
   - 可从 `model_name` 格式 `provider/model-name` 中提取

2. **新增可选字段 `risk_level`**
   - 用于评估 AI 生成代码的风险等级
   - 默认值为 `medium`

3. **新增可选字段 `human_review_required`**
   - 标识是否需要人工复核
   - 默认值为 `false`

### 版本兼容性

- V1 和 V2 **主版本号不同**，不直接兼容
- 同主版本号内（如 1.0.x 与 1.1.x）**向后兼容**
- 跨主版本号需要使用迁移工具

### 迁移方法

#### V1 → V2

使用 `SchemaMigration.migrate_v1_to_v2()` 方法：

```python
from src.schema_def import SchemaMigration

v1_record = {
    "model_name": "gpt-4",
    "version": "1.0.0",
    "generated_at": "2024-01-15T10:30:00",
    "developer_signoff": "张工",
    "audit_status": "pending",
    "files_changed": ["src/test.py"]
}

v2_record = SchemaMigration.migrate_v1_to_v2(v1_record)
```

迁移规则：
- `ai_provider`：从 `model_name` 中提取 provider 部分；若 `model_name` 不含 `/`，则置空待补全
- `risk_level`：默认设为 `medium`
- `human_review_required`：默认设为 `false`

#### 通用迁移

```python
from src.schema_def import SchemaMigration

# 迁移到指定版本
v2_record = SchemaMigration.migrate_to_version(v1_record, "2.0")
```

## 验证规则

### 必填字段验证

以下字段为必填，缺失或为空将导致验证失败：
- `model_name`
- `version`
- `generated_at`
- `developer_signoff`
- `audit_status`
- `files_changed`

V2 额外必填：
- `ai_provider`

### 格式验证

| 字段 | 验证规则 |
|------|----------|
| `version` | 格式：`X.Y.Z`，如 `1.0.0` |
| `generated_at` | ISO8601 日期时间格式 |
| `commit_hash` | 7-40 位十六进制字符 |
| `test_coverage` | 数值，范围 0-100 |
| `files_changed` | 数组，至少包含一个非空字符串 |

### 枚举验证

| 字段 | 允许值 |
|------|--------|
| `audit_status` | `pending`, `approved`, `rejected` |
| `review_status` | `none`, `internal`, `external`, `approved` |
| `risk_level` | `low`, `medium`, `high` |

## 使用场景

### CLI 命令

```bash
# 初始化溯源文件模板
python -m src.cli provenance init --output ./template.json

# 初始化含示例的模板
python -m src.cli provenance init --output ./example.json --with-example

# 验证溯源文件
python -m src.cli provenance validate --file ./record.json

# 详细验证输出
python -m src.cli provenance validate --file ./record.json --verbose
```

### API 调用

```bash
# 生成溯源模板
curl -X POST http://127.0.0.1:8000/provenance/init \
  -H "X-API-Key: your-api-key" \
  -d '{"with_example": true}'

# 验证溯源文件
curl -X POST http://127.0.0.1:8000/provenance/validate \
  -H "X-API-Key: your-api-key" \
  -H "Content-Type: application/json" \
  -d @record.json
```

## 错误处理

验证失败时，返回详细的错误信息：

```json
{
  "is_valid": false,
  "error_count": 2,
  "warning_count": 1,
  "errors": [
    {"field": "version", "message": "版本号格式错误，应为 X.Y.Z 格式"},
    {"field": "files_changed", "message": "files_changed 至少包含一个文件"}
  ],
  "warnings": [
    {"field": "unknown_field", "message": "未知字段 'unkown'，是否想要: commit_hash"}
  ]
}
```

### 常见错误与修正建议

| 错误信息 | 可能原因 | 修正建议 |
|----------|----------|----------|
| `generated_at` 类型错误 | 日期格式不正确 | 使用 ISO8601 格式：`2024-01-15T10:30:00` |
| `version` 格式错误 | 版本号不符合 X.Y.Z | 修正为如 `1.0.0` 格式 |
| `commit_hash` 长度不足 | 哈希值太短 | 确保至少 7 位十六进制字符 |
| 枚举值不合法 | `audit_status` 不在允许列表中 | 使用 `pending`、`approved` 或 `rejected` |