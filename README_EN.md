# AI-Assisted Development Liability Contract Generator

An AI provenance contract tool for hospital IT departments when signing custom development contracts with HIS vendors.

## Target Roles

- **Primary Users**: Hospital IT Department (responsible for interfacing with HIS vendors on custom development, acceptance, and contract management)
- **Secondary Users**: HIS Vendors (filling out provenance documents and submitting contract attachments)
- **Compliance Witness**: Medical Affairs / Quality Control Office (reviewing AI-assisted development compliance)

## Trigger Scenario

Generate a contract Word attachment when signing a contract, requiring the vendor to submit a machine-readable AI-generated code provenance file upon handover, supporting spot inspection evidence.

## Core Function Modules

| Module | Description |
|--------|-------------|
| M1 | Word Contract Template Generator |
| M2 | Machine-Readable Provenance JSON Schema Definition and Validation Engine |
| M3 | Typer CLI Tool Layer |
| M4 | Excel Vendor AI Usage Registration Assistant |
| M5 | REST API + Docker Deployment Layer |

## Installation → Configuration → Ingestion → API → CLI → Acceptance闭环

This tool provides a complete "Installation → Configuration → Ingestion → API → CLI → Acceptance" closed loop, corresponding to the actual workflow of hospital IT departments:

### Step 1: Installation

```bash
# Clone the project
git clone <repo-url>
cd ai-development-liability-contractor

# Install dependencies
pip install -r requirements.txt
```

### Step 2: Configuration

```bash
# Copy environment variable template
cp .env.example .env
# Edit .env, fill in your API Key and output directory configuration

# Check configuration file
cat config.yaml
```

### Step 3: Ingestion (Import Vendor Data)

```bash
# Method 1: CLI import CSV vendor data
python -m src.cli registry import-vendors --input ./samples/vendors.csv

# Method 2: API import
curl -X POST http://127.0.0.1:8000/vendors/import \
  -H "Content-Type: application/json" \
  -H "X-API-Key: your-api-key-here" \
  -d '{"source": "csv", "path": "./vendors.csv"}'
```

### Step 4: API Service

```bash
# Start API service
uvicorn src.api:app --host 0.0.0.0 --port 8000

# Or use Docker
docker-compose up -d

# Health check
curl http://127.0.0.1:8000/health
```

### Step 5: CLI Usage

```bash
# Generate contract (dry-run validation)
python -m src.cli contract generate-contract --vendor "某科技有限公司" --project "HIS系统升级项目" --dry-run

# Initialize provenance template
python -m src.cli provenance init --output ./provenance_template.json

# Validate provenance file
python -m src.cli provenance validate --file ./provenance_record.json --verbose
```

### Step 6: Acceptance

Acceptance criteria checklist:

- [ ] Contract Word file generated successfully, content includes 8 contract clauses and signature page
- [ ] Provenance JSON Schema validation passed (no field errors)
- [ ] Batch generate contracts for multiple vendors (CSV import mode)
- [ ] API endpoints return correct status codes (200/401/403)
- [ ] Docker container health check passed
- [ ] Dry-run mode can run independently without real configuration

### Complete Workflow Example

```bash
# 1. Installation
pip install -r requirements.txt

# 2. Configuration
cp .env.example .env

# 3. Dry-run validate full workflow
python -m src.cli contract generate-contract --vendor "某科技有限公司" --project "HIS系统升级项目" --dry-run
python -m src.cli provenance validate --dry-run

# 4. Start API and validate
uvicorn src.api:app --host 0.0.0.0 --port 8000 &
curl http://127.0.0.1:8000/health
curl -X POST http://127.0.0.1:8000/contracts/generate \
  -H "Content-Type: application/json" \
  -H "X-API-Key: test-key" \
  -d '{"vendor": "某科技有限公司", "project": "HIS系统升级项目"}'
```

## Quick Start

### Install Dependencies

```bash
pip install -r requirements.txt
```

## CLI Command Reference

### Contract Generation Command (generate-contract)

```bash
# Basic usage (vendor data must be configured first)
python -m src.cli contract generate-contract --vendor "某HIS厂商" --project "门诊系统改造"

# Dry-run mode (uses sample data, no configuration required)
python -m src.cli contract generate-contract --vendor "某科技有限公司" --project "HIS系统升级项目" --dry-run

# Specify output path
python -m src.cli contract generate-contract --vendor "某HIS厂商" --output ./contracts/契约.docx

# Batch generate (from CSV import)
python -m src.cli contract batch-generate --input ./vendors.csv
```

**Parameter Reference**:
| Parameter | Required | Description |
|-----------|----------|-------------|
| `--vendor` | Yes | Vendor name |
| `--project` | No | Project name |
| `--output` | No | Output file path (default: ./output/契约_YYYYMMDD_HHMMSS.docx) |
| `--dry-run` | No | Dry-run mode, uses sample data |
| `--input` | No | CSV file path, used for batch generation |

### Provenance Init Command (init-provenance)

```bash
# Generate blank provenance template
python -m src.cli provenance init --output ./provenance_template.json

# Generate template with example values
python -m src.cli provenance init --output ./provenance_example.json --with-example
```

**Parameter Reference**:
| Parameter | Required | Description |
|-----------|----------|-------------|
| `--output` | Yes | Output file path |
| `--with-example` | No | Generate template with example values |

### Provenance Validation Command (validate-provenance)

```bash
# Validate provenance file
python -m src.cli provenance validate --file ./provenance_record.json

# Verbose output mode
python -m src.cli provenance validate --file ./provenance_record.json --verbose

# Output validation report to file
python -m src.cli provenance validate --file ./provenance_record.json --output ./validation_report.json

# Dry-run validation (uses sample data)
python -m src.cli provenance validate --dry-run
```

**Parameter Reference**:
| Parameter | Required | Description |
|-----------|----------|-------------|
| `--file` | No (for dry-run) | Provenance JSON file path |
| `--verbose` | No | Output detailed field-level errors |
| `--output` | No | Validation report output path |
| `--dry-run` | No | Dry-run mode, uses sample data |

### Vendor Registration Command (create-registry / import-vendors)

```bash
# Create supplier AI usage registration form
python -m src.cli registry create-registry --output ./供应商登记.xlsx

# Import supplier data from CSV
python -m src.cli registry import-vendors --input ./vendors.csv

# Export provenance report as Excel
python -m src.cli registry export-report --output ./溯源报告.xlsx
```

**Parameter Reference**:
| Parameter | Required | Description |
|-----------|----------|-------------|
| `--output` | Yes | Output file path |
| `--input` | Yes (for import) | Input file path (CSV/Excel) |
| `--vendors` | No | Comma-separated list of vendor names |

### Global Options

| Option | Description |
|--------|-------------|
| `--config` | Specify configuration file path (default: config.yaml) |
| `--verbose` | Verbose output mode |
| `--help` | Display help information |

### Shell Auto-Completion

### Dry-Run Testing

This tool provides complete dry-run testing functionality, allowing validation of tool behavior without configuring real data.

**Sample Data Locations**: The `samples/` directory contains the following files:

| File | Description |
|------|-------------|
| `samples/vendors.csv` | 3 sample vendor records (for contract generation dry-run) |
| `samples/provenance_template.json` | Blank provenance record template |
| `samples/provenance_example.json` | Provenance record with example values (for validation dry-run) |

**Dry-Run Test Commands**:

```bash
# Contract generation dry-run (uses first vendor record from vendors.csv)
python -m src.cli contract generate-contract --vendor "某科技有限公司" --project "HIS系统升级项目" --dry-run

# Provenance validation dry-run (uses provenance_example.json)
python -m src.cli provenance validate --dry-run

# View sample file contents
cat samples/vendors.csv
cat samples/provenance_example.json
```

**Dry-Run Mode Features**:
- `contract generate-contract --dry-run`: Automatically reads the first vendor record from `samples/vendors.csv` as mock data
- `provenance validate --dry-run`: Uses `samples/provenance_example.json` for Schema validation
- Does not generate real contract files to production directory (outputs to `./output/` but uses mock data)
- Can be executed repeatedly without affecting real business data

### Shell Auto-Completion

Supports Bash, Zsh, and PowerShell command completion to improve usage efficiency.

```bash
# Install Bash completion
python -m src.cli completion install --shell bash

# Install Zsh completion
python -m src.cli completion install --shell zsh

# Install PowerShell completion
python -m src.cli completion install --shell powershell

# View completion script content
python -m src.cli completion show --shell bash
```

After installation, commands, subcommands, and options will auto-complete in new terminals.

### API Service

```bash
# Start API service
uvicorn src.api:app --host 0.0.0.0 --port 8000

# Check health status (no authentication required)
curl http://127.0.0.1:8000/health

# Call authenticated endpoint (X-API-Key required)
curl -X POST http://127.0.0.1:8000/contracts/generate \
  -H "Content-Type: application/json" \
  -H "X-API-Key: your-api-key-here" \
  -d '{"vendor": "某HIS厂商", "project": "门诊系统改造"}'

curl -X POST http://127.0.0.1:8000/provenance/init \
  -H "X-API-Key: your-api-key-here" \
  -d '{"with_example": true}'
```

### API Documentation (OpenAPI/Swagger)

After starting the service, access auto-generated API documentation via:

- **Swagger UI**: http://127.0.0.1:8000/docs (recommended)
- **ReDoc**: http://127.0.0.1:8000/redoc
- **OpenAPI JSON**: http://127.0.0.1:8000/openapi.json

In Swagger UI you can:
- View detailed descriptions and parameters for all endpoints
- Test API calls online (X-API-Key must be provided first)
- Download openapi.json for client code generation

### API Key Configuration

API Key is used to protect authenticated REST API endpoints (`/contracts/generate`, `/provenance/*`).

**Configuration Methods** (choose one):

1. **Environment Variable** (multiple keys separated by comma):
   ```bash
   export API_KEYS="key1,key2,key3"
   ```

2. **Configuration File** (config.yaml or .env):
   ```yaml
   api_keys:
     - key1
     - key2
     - key3
   ```

3. **Direct configuration in `.env` file**:
   ```bash
   cp .env.example .env
   # Edit .env, fill in your API Key
   ```

**Extending to JWT**:

Current implementation is API Key authentication placeholder. To extend to JWT authentication:

1. Replace `verify_api_key()` function with JWT validation logic
2. Use `python-jose` or `PyJWT` to decode and verify Token
3. Replace validation logic in `get_current_api_key()` dependency injection function
4. Refer to FastAPI official documentation for OAuth2 password flow implementation

## Docker Deployment

### Build Image

```bash
docker build -t ai-liability-contractor .
```

### Start Container (API Mode)

```bash
# Start API service (default port 8000)
docker run -d -p 8000:8000 \
  -v $(pwd)/data:/app/data \
  -v $(pwd)/output:/app/output \
  --name ai-liability \
  ai-liability-contractor

# Check health status
curl http://127.0.0.1:8000/health
```

### Start Container (CLI Mode)

```bash
# Run CLI command
docker run --rm -v $(pwd):/app ai-liability-contractor \
  python -m src.cli contract generate-contract --vendor "某HIS厂商" --project "门诊系统改造" --dry-run

# Initialize provenance template
docker run --rm -v $(pwd):/app ai-liability-contractor \
  python -m src.cli provenance init --output /app/provenance_template.json
```

### Using docker-compose

```bash
# Start all services
docker-compose up -d

# View service status
docker-compose ps

# View logs
docker-compose logs -f

# Stop services
docker-compose down
```

### Environment Variable Configuration

Create a `.env` file or pass via `-e` parameter:

```bash
docker run -d -p 8000:8000 \
  -e API_KEYS="your-api-key-here" \
  -e OUTPUT_DIR=/app/output \
  ai-liability-contractor
```

### Logs and Troubleshooting

#### Log Locations

- **Container logs**: Use `docker-compose logs -f` to view real-time logs
- **Persistent logs**: Mount `logs/` directory to host:
  ```bash
  docker run -d -p 8000:8000 \
    -v $(pwd)/logs:/app/logs \
    -v $(pwd)/data:/app/data \
    ai-liability-contractor
  ```
- **API access logs**: FastAPI outputs to stdout by default, viewable via `docker-compose logs`

#### Common Issues

| Issue | Possible Cause | Troubleshooting |
|-------|---------------|-----------------|
| API returns 401 | X-API-Key not provided or incorrect | Check `API_KEYS` in `.env`, confirm header name is correct |
| Contract generation failed | Template path error or insufficient permissions | Check `template_path` in `config.yaml`, confirm output directory has write permission |
| Provenance validation failed | JSON format doesn't match Schema | Use `--verbose` to view detailed errors: `python -m src.cli provenance validate --file ./x.json --verbose` |
| Docker container won't start | Port occupied or image build failed | Check port: `netstat -an \| grep 8000`; rebuild: `docker-compose build --no-cache` |
| CSV import failed | File encoding issue (non-UTF-8) or missing fields | Ensure CSV file is UTF-8 encoded, refer to `samples/vendors.csv` format |
| Database locked | Multiple processes writing to SQLite simultaneously | SQLite doesn't support multi-process concurrent writes, serialize requests via API or use PostgreSQL instead |

#### Health Checks

```bash
# Docker container health status
docker inspect --format='{{.State.Health.Status}}' ai-liability-contractor

# API readiness check (includes dependency check)
curl http://127.0.0.1:8000/ready

# Metrics endpoint
curl http://127.0.0.1:8000/metrics
```

#### Restart Service

```bash
# Restart API service
docker-compose restart api

# Full rebuild (clear old data)
docker-compose down -v
docker-compose up -d
```

## Tech Stack

- Python 3.11+
- python-docx (Word document generation)
- openpyxl (Excel processing)
- Typer (CLI framework)
- FastAPI (REST API)
- SQLite (data persistence)

## Project Structure

```
ai-development-liability-contractor/
├── src/
│   ├── __init__.py
│   ├── cli.py          # Typer CLI entry point
│   ├── api.py          # FastAPI REST interface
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

## Contract Provenance Schema

This tool defines a machine-readable JSON Schema for recording code provenance information during AI-assisted development, including:

- Model name and version
- Generation timestamp
- Developer confirmation
- Audit status
- Changed file list

For detailed documentation, refer to `docs/schema.md`.