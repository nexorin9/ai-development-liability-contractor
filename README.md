# AI辅助开发责任契约生成器

为医院信息科提供与HIS厂商签订定制开发合同时的AI溯源契约工具。

## 目标岗位

- **主要用户**：医院信息科（负责与HIS厂商对接定制开发、验收、合同管理）
- **次要用户**：HIS厂商（填写溯源文件、提交契约附件）
- **合规见证方**：医务部/质控办（审核AI辅助开发合规性）

## 触发场景

在合同签订时生成契约Word附件，要求厂商在交接时提交机器可读的AI生成代码溯源文件，支持飞检举证。

## 核心功能模块

| 模块 | 说明 |
|------|------|
| M1 | Word契约模板生成器 |
| M2 | 机器可读溯源JSON Schema定义与验证引擎 |
| M3 | Typer CLI工具层 |
| M4 | Excel供应商AI使用登记辅助 |
| M5 | REST API + Docker部署层 |

## 安装→配置→摄入→API→CLI→验收 闭环

本工具提供完整的「安装→配置→摄入→API→CLI→验收」闭环，对应医院信息科实际工作流程：

### Step 1：安装

```bash
# 克隆项目
git clone <repo-url>
cd ai-development-liability-contractor

# 安装依赖
pip install -r requirements.txt
```

### Step 2：配置

```bash
# 复制环境变量模板
cp .env.example .env
# 编辑 .env，填入您的 API Key 和输出目录配置

# 检查配置文件
cat config.yaml
```

### Step 3：摄入（导入厂商数据）

```bash
# 方式一：CLI导入CSV厂商数据
python -m src.cli registry import-vendors --input ./samples/vendors.csv

# 方式二：API导入
curl -X POST http://127.0.0.1:8000/vendors/import \
  -H "Content-Type: application/json" \
  -H "X-API-Key: your-api-key-here" \
  -d '{"source": "csv", "path": "./vendors.csv"}'
```

### Step 4：API服务

```bash
# 启动API服务
uvicorn src.api:app --host 0.0.0.0 --port 8000

# 或使用 Docker
docker-compose up -d

# 健康检查
curl http://127.0.0.1:8000/health
```

### Step 5：CLI使用

```bash
# 生成契约（干跑验证）
python -m src.cli contract generate-contract --vendor "某科技有限公司" --project "HIS系统升级项目" --dry-run

# 初始化溯源模板
python -m src.cli provenance init --output ./provenance_template.json

# 验证溯源文件
python -m src.cli provenance validate --file ./provenance_record.json --verbose
```

### Step 6：验收

验收标准检查清单：

- [ ] 契约Word文件生成成功，内容包含8条契约条款和签署页
- [ ] 溯源JSON Schema验证通过（无字段错误）
- [ ] 批量生成多个厂商契约（CSV导入模式）
- [ ] API端点返回正确状态码（200/401/403）
- [ ] Docker容器健康检查通过
- [ ] dry-run模式可独立运行，不依赖真实配置

### 完整流程示例

```bash
# 1. 安装
pip install -r requirements.txt

# 2. 配置
cp .env.example .env

# 3. 干跑验证全流程
python -m src.cli contract generate-contract --vendor "某科技有限公司" --project "HIS系统升级项目" --dry-run
python -m src.cli provenance validate --dry-run

# 4. 启动API并验证
uvicorn src.api:app --host 0.0.0.0 --port 8000 &
curl http://127.0.0.1:8000/health
curl -X POST http://127.0.0.1:8000/contracts/generate \
  -H "Content-Type: application/json" \
  -H "X-API-Key: test-key" \
  -d '{"vendor": "某科技有限公司", "project": "HIS系统升级项目"}'
```

## 快速开始

### 安装依赖

```bash
pip install -r requirements.txt
```

## CLI命令详解

### 契约生成命令（generate-contract）

```bash
# 基本用法（需先配置厂商数据）
python -m src.cli contract generate-contract --vendor "某HIS厂商" --project "门诊系统改造"

#干跑模式（使用示例数据，无需配置）
python -m src.cli contract generate-contract --vendor "某科技有限公司" --project "HIS系统升级项目" --dry-run

# 指定输出路径
python -m src.cli contract generate-contract --vendor "某HIS厂商" --output ./contracts/契约.docx

# 批量生成（从CSV导入）
python -m src.cli contract batch-generate --input ./vendors.csv
```

**参数说明**：
| 参数 | 必填 | 说明 |
|------|------|------|
| `--vendor` | 是 | 厂商名称 |
| `--project` | 否 | 项目名称 |
| `--output` | 否 | 输出文件路径（默认 ./output/契约_YYYYMMDD_HHMMSS.docx） |
| `--dry-run` | 否 | 干跑模式，使用示例数据 |
| `--input` | 否 | CSV文件路径，批量生成时使用 |

### 溯源初始化命令（init-provenance）

```bash
# 生成空白溯源模板
python -m src.cli provenance init --output ./provenance_template.json

# 生成含示例值的模板
python -m src.cli provenance init --output ./provenance_example.json --with-example
```

**参数说明**：
| 参数 | 必填 | 说明 |
|------|------|------|
| `--output` | 是 | 输出文件路径 |
| `--with-example` | 否 | 生成含示例值的模板 |

### 溯源验证命令（validate-provenance）

```bash
# 验证溯源文件
python -m src.cli provenance validate --file ./provenance_record.json

# 详细输出模式
python -m src.cli provenance validate --file ./provenance_record.json --verbose

# 输出验证报告到文件
python -m src.cli provenance validate --file ./provenance_record.json --output ./validation_report.json

# 干跑验证（使用示例数据）
python -m src.cli provenance validate --dry-run
```

**参数说明**：
| 参数 | 必填 | 说明 |
|------|------|------|
| `--file` | 否（干跑时） | 溯源JSON文件路径 |
| `--verbose` | 否 | 输出详细字段级错误 |
| `--output` | 否 | 验证报告输出路径 |
| `--dry-run` | 否 | 干跑模式，使用示例数据 |

### 厂商登记命令（create-registry / import-vendors）

```bash
# 创建供应商AI使用登记表
python -m src.cli registry create-registry --output ./供应商登记.xlsx

# 从CSV导入供应商数据
python -m src.cli registry import-vendors --input ./vendors.csv

# 导出溯源报告为Excel
python -m src.cli registry export-report --output ./溯源报告.xlsx
```

**参数说明**：
| 参数 | 必填 | 说明 |
|------|------|------|
| `--output` | 是 | 输出文件路径 |
| `--input` | 是（导入时） | 输入文件路径（CSV/Excel） |
| `--vendors` | 否 | 逗号分隔的厂商名称列表 |

### 全局选项

| 选项 | 说明 |
|------|------|
| `--config` | 指定配置文件路径（默认 config.yaml） |
| `--verbose` | 详细输出模式 |
| `--help` | 显示帮助信息 |

### Shell自动补全

### 干跑测试（Dry-Run）

本工具提供完整的干跑测试功能，无需配置真实数据即可验证工具行为。

**样例数据位置**：`samples/` 目录包含以下文件：

| 文件 | 说明 |
|------|------|
| `samples/vendors.csv` | 3个示例厂商数据（用于契约生成干跑） |
| `samples/provenance_template.json` | 空白溯源记录模板 |
| `samples/provenance_example.json` | 含示例值的溯源记录（用于验证干跑） |

**干跑测试命令**：

```bash
# 契约生成干跑（使用 vendors.csv 中的第一个厂商数据）
python -m src.cli contract generate-contract --vendor "某科技有限公司" --project "HIS系统升级项目" --dry-run

# 溯源验证干跑（使用 provenance_example.json）
python -m src.cli provenance validate --dry-run

# 查看样例文件内容
cat samples/vendors.csv
cat samples/provenance_example.json
```

**干跑模式特点**：
- `contract generate-contract --dry-run`：自动从 `samples/vendors.csv` 读取第一条厂商记录作为模拟数据
- `provenance validate --dry-run`：使用 `samples/provenance_example.json` 进行Schema验证
- 不生成真实契约文件到生产目录（输出到 `./output/` 但使用模拟数据）
- 可反复执行，不影响真实业务数据

### Shell自动补全

支持 Bash、Zsh、PowerShell 的命令补全，提高使用效率。

```bash
# 安装 Bash 补全
python -m src.cli completion install --shell bash

# 安装 Zsh 补全
python -m src.cli completion install --shell zsh

# 安装 PowerShell 补全
python -m src.cli completion install --shell powershell

# 查看补全脚本内容
python -m src.cli completion show --shell bash
```

安装后，在新终端中即可自动补全命令、子命令和选项。

### API服务

```bash
# 启动API服务
uvicorn src.api:app --host 0.0.0.0 --port 8000

# 检查健康状态（无需鉴权）
curl http://127.0.0.1:8000/health

# 调用需要鉴权的端点（需提供X-API-Key）
curl -X POST http://127.0.0.1:8000/contracts/generate \
  -H "Content-Type: application/json" \
  -H "X-API-Key: your-api-key-here" \
  -d '{"vendor": "某HIS厂商", "project": "门诊系统改造"}'

curl -X POST http://127.0.0.1:8000/provenance/init \
  -H "X-API-Key: your-api-key-here" \
  -d '{"with_example": true}'
```

### API文档（OpenAPI/Swagger）

启动服务后，可以通过以下方式访问自动生成的API文档：

- **Swagger UI**：http://127.0.0.1:8000/docs （推荐）
- **ReDoc**：http://127.0.0.1:8000/redoc
- **OpenAPI JSON**：http://127.0.0.1:8000/openapi.json

在 Swagger UI 中可以：
- 查看所有端点的详细说明和参数
- 在线测试API调用（需要先填写 X-API-Key）
- 下载 openapi.json 用于客户端代码生成

### API Key配置

API Key用于保护需要鉴权的REST API端点（`/contracts/generate`、`/provenance/*`）。

**配置方式**（任选其一）：

1. **环境变量**（多个key用逗号分隔）：
   ```bash
   export API_KEYS="key1,key2,key3"
   ```

2. **配置文件**（config.yaml 或 .env）：
   ```yaml
   api_keys:
     - key1
     - key2
     - key3
   ```

3. **直接配置到`.env`文件**：
   ```bash
   cp .env.example .env
   # 编辑 .env，填入您的 API Key
   ```

**扩展为JWT**：

当前实现为API Key鉴权占位。如需扩展为JWT鉴权，可：

1. 替换 `verify_api_key()` 函数为 JWT 验证逻辑
2. 使用 `python-jose` 或 `PyJWT` 解码和验证 Token
3. 在 `get_current_api_key()` 依赖注入函数中替换验证逻辑
4. 参考 FastAPI 官方文档中的 OAuth2 密码流程实现

## Docker部署

### 构建镜像

```bash
docker build -t ai-liability-contractor .
```

### 启动容器（API模式）

```bash
# 启动API服务（默认端口8000）
docker run -d -p 8000:8000 \
  -v $(pwd)/data:/app/data \
  -v $(pwd)/output:/app/output \
  --name ai-liability \
  ai-liability-contractor

# 检查健康状态
curl http://127.0.0.1:8000/health
```

### 启动容器（CLI模式）

```bash
# 运行CLI命令
docker run --rm -v $(pwd):/app ai-liability-contractor \
  python -m src.cli contract generate-contract --vendor "某HIS厂商" --project "门诊系统改造" --dry-run

# 初始化溯源模板
docker run --rm -v $(pwd):/app ai-liability-contractor \
  python -m src.cli provenance init --output /app/provenance_template.json
```

### 使用 docker-compose

```bash
# 启动所有服务
docker-compose up -d

# 查看服务状态
docker-compose ps

# 查看日志
docker-compose logs -f

# 停止服务
docker-compose down
```

### 环境变量配置

创建 `.env` 文件或通过 `-e` 参数传入：

```bash
docker run -d -p 8000:8000 \
  -e API_KEYS="your-api-key-here" \
  -e OUTPUT_DIR=/app/output \
  ai-liability-contractor
```

### 日志与排查

#### 日志位置

- **容器内日志**：使用 `docker-compose logs -f` 查看实时日志
- **持久化日志**：挂载 `logs/` 目录到宿主机：
  ```bash
  docker run -d -p 8000:8000 \
    -v $(pwd)/logs:/app/logs \
    -v $(pwd)/data:/app/data \
    ai-liability-contractor
  ```
- **API访问日志**：FastAPI 默认输出到 stdout，可通过 `docker-compose logs` 查看

#### 常见问题排查

| 问题 | 可能原因 | 排查方法 |
|------|----------|----------|
| API 返回 401 | 未提供 X-API-Key 或 Key 不正确 | 检查 `.env` 中的 `API_KEYS` 配置，确认 header 名称正确 |
| 契约生成失败 | 模板路径错误或权限不足 | 检查 `config.yaml` 中 `template_path`，确认输出目录有写权限 |
| 溯源验证失败 | JSON 格式不符合 Schema | 使用 `--verbose` 参数查看详细错误：`python -m src.cli provenance validate --file ./x.json --verbose` |
| Docker 容器无法启动 | 端口被占用或镜像构建失败 | 检查端口占用：`netstat -an \| grep 8000`；重新构建：`docker-compose build --no-cache` |
| CSV 导入失败 | 文件编码问题（非 UTF-8）或字段缺失 | 确保 CSV 文件为 UTF-8 编码，参考 `samples/vendors.csv` 格式 |
| 数据库锁定 | 多进程同时写入 SQLite | SQLite 不支持多进程并发写入，请通过 API 串行化请求或使用 PostgreSQL 替代 |

#### 健康检查

```bash
# Docker 容器健康状态
docker inspect --format='{{.State.Health.Status}}' ai-liability-contractor

# API 就绪检查（包含依赖检查）
curl http://127.0.0.1:8000/ready

# 指标端点
curl http://127.0.0.1:8000/metrics
```

#### 重启服务

```bash
# 重启 API 服务
docker-compose restart api

# 完全重建（清除旧数据）
docker-compose down -v
docker-compose up -d
```

## 技术栈

- Python 3.11+
- python-docx (Word文档生成)
- openpyxl (Excel处理)
- Typer (CLI框架)
- FastAPI (REST API)
- SQLite (数据持久化)

## 项目结构

```
ai-development-liability-contractor/
├── src/
│   ├── __init__.py
│   ├── cli.py          # Typer CLI入口
│   ├── api.py          # FastAPI REST接口
│   ├── config_loader.py
│   ├── models.py
│   ├── contract_generator.py
│   ├── schema_def.py
│   └── excel_helper.py
├── tests/
├── docs/
├── samples/
├── README.md
├── requirements.txt
└── buymeacoffee.png
```

## 契约溯源Schema

本工具定义了机器可读的JSON Schema用于记录AI辅助开发过程中的代码溯源信息，包括：

- 模型名称与版本
- 生成时间
- 开发者确认
- 审计状态
- 变更文件列表

详细说明请参考 `docs/schema.md`。

---

## 支持作者

如果您觉得这个项目对您有帮助，欢迎打赏支持！
Wechat:gdgdmp
![Buy Me a Coffee](buymeacoffee.png)

**Buy me a coffee (crypto)**

| 币种 | 地址 |
|------|------|
| BTC | `bc1qc0f5tv577z7yt59tw8sqaq3tey98xehy32frzd` |
| ETH / USDT | `0x3b7b6c47491e4778157f0756102f134d05070704` |
| SOL | `6Xuk373zc6x6XWcAAuqvbWW92zabJdCmN3CSwpsVM6sd` |