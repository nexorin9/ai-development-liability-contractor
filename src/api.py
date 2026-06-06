"""
FastAPI REST API入口
提供契约生成、溯源模板生成与验证等REST接口

端点：
- GET /health - 服务健康状态
- GET /ready - 服务就绪状态（含依赖检查）
- GET /metrics - 基本度量（验证次数、生成次数）
- POST /contracts/generate - 生成契约Word文档
- POST /provenance/init - 生成溯源模板JSON
- POST /provenance/validate - 验证溯源JSON

中间件：
- CORS配置（允许医院内网访问）
- 限流配置（防止滥用）
- 超时配置（外部HTTP调用保护）
"""

import os
import tempfile
from datetime import datetime
from typing import Optional
from collections import defaultdict
from time import time

from fastapi import FastAPI, HTTPException, status, Depends, Header, Request
from fastapi.responses import FileResponse, JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import Response
from pydantic import BaseModel, Field

from .config_loader import get_config
from .contract_generator import ContractGenerator
from .schema_def import (
    ProvenanceValidator,
    ProvenanceRecordCreator,
    ProvenanceStore,
    create_blank_template,
    create_example_template,
    ValidationResult as SchemaValidationResult,
)
from .excel_helper import ExcelVendorRegistry


# ============================================================================
# Pydantic请求/响应模型
# ============================================================================

class ContractGenerateRequest(BaseModel):
    """契约生成请求"""
    vendor: str = Field(..., description="厂商名称（必填）")
    project: Optional[str] = Field(None, description="项目名称（可选）")
    hospital_name: Optional[str] = Field("某医院信息科", description="医院名称（用于页眉）")
    ai_tools: Optional[list[str]] = Field(default_factory=list, description="AI工具列表")


class ContractGenerateResponse(BaseModel):
    """契约生成响应"""
    success: bool
    output_path: Optional[str] = None
    message: str
    file_size: Optional[int] = None


class ProvenanceInitRequest(BaseModel):
    """溯源模板生成请求"""
    with_example: bool = Field(False, description="是否生成含示例值的模板")
    output_path: Optional[str] = Field(None, description="输出文件路径（可选）")


class ProvenanceInitResponse(BaseModel):
    """溯源模板生成响应"""
    success: bool
    output_path: Optional[str] = None
    template_json: str
    message: str


class ProvenanceValidateRequest(BaseModel):
    """溯源验证请求"""
    provenance_data: dict = Field(..., description="溯源记录JSON数据")


class ProvenanceValidateResponse(BaseModel):
    """溯源验证响应"""
    is_valid: bool
    error_count: int
    warning_count: int
    errors: list[dict]
    warnings: list[dict]


class HealthResponse(BaseModel):
    """健康检查响应"""
    status: str
    timestamp: str
    version: str


class ReadyResponse(BaseModel):
    """就绪检查响应"""
    status: str
    ready: bool
    dependencies: dict


class MetricsResponse(BaseModel):
    """度量响应"""
    validation_count: int
    generation_count: int
    vendor_count: int
    uptime_seconds: float


# API Key配置（支持环境变量或配置文件）
_API_KEYS = set()


def _load_api_keys():
    """从环境变量或配置文件加载API Key列表"""
    global _API_KEYS
    # 优先从环境变量加载（多个key用逗号分隔）
    env_keys = os.environ.get("API_KEYS", "")
    if env_keys:
        for key in env_keys.split(","):
            key = key.strip()
            if key:
                _API_KEYS.add(key)

    # 从配置文件加载（如果存在）
    try:
        config = get_config()
        config_keys = config.get("api_keys", [])
        if isinstance(config_keys, list):
            for key in config_keys:
                if key:
                    _API_KEYS.add(key)
    except Exception:
        pass


# 启动时加载API Keys
_load_api_keys()


# ============================================================================
# 限流中间件（基于时间窗口）
# ============================================================================

class RateLimitMiddleware(BaseHTTPMiddleware):
    """
    基于时间窗口的限流中间件
    每分钟允许N次请求，超出限制返回429状态码
    """

    def __init__(self, app, requests_per_minute: int = 60):
        super().__init__(app)
        self.requests_per_minute = requests_per_minute
        self.window_size = 60  # 时间窗口大小（秒）
        # 使用字典存储每个IP的请求时间戳列表
        self.request_logs: dict[str, list[float]] = defaultdict(list)

    def _cleanup_old_requests(self, ip: str, current_time: float) -> None:
        """清理过期的请求记录"""
        if ip in self.request_logs:
            # 保留窗口内的请求
            self.request_logs[ip] = [
                ts for ts in self.request_logs[ip]
                if current_time - ts < self.window_size
            ]

    def _is_rate_limited(self, ip: str) -> bool:
        """检查是否超出限流"""
        current_time = time()
        self._cleanup_old_requests(ip, current_time)
        return len(self.request_logs[ip]) >= self.requests_per_minute

    def _record_request(self, ip: str) -> None:
        """记录请求时间戳"""
        current_time = time()
        self.request_logs[ip].append(current_time)

    async def dispatch(self, request: Request, call_next) -> Response:
        """处理请求"""
        # 获取客户端IP
        client_ip = request.client.host if request.client else "unknown"

        # 检查是否限流
        if self._is_rate_limited(client_ip):
            return JSONResponse(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                content={
                    "detail": "请求过于频繁，请稍后再试",
                    "error": "rate_limit_exceeded",
                    "retry_after_seconds": self.window_size,
                },
                headers={
                    "Retry-After": str(self.window_size),
                    "X-RateLimit-Limit": str(self.requests_per_minute),
                    "X-RateLimit-Remaining": "0",
                },
            )

        # 记录请求
        self._record_request(client_ip)

        # 获取剩余请求次数（用于响应头）
        current_time = time()
        self._cleanup_old_requests(client_ip, current_time)
        remaining = max(0, self.requests_per_minute - len(self.request_logs[client_ip]))

        # 处理请求
        response = await call_next(request)

        # 添加限流响应头
        response.headers["X-RateLimit-Limit"] = str(self.requests_per_minute)
        response.headers["X-RateLimit-Remaining"] = str(remaining)

        return response


def configure_cors(app: FastAPI) -> None:
    """
    配置CORS，允许医院内网访问

    Args:
        app: FastAPI应用实例
    """
    app.add_middleware(
        CORSMiddleware,
        allow_origins=[
            "http://localhost",
            "http://localhost:8000",
            "http://127.0.0.1",
            "http://127.0.0.1:8000",
            # 医院内网常见域名/段
            "http://192.168.0.0/16",
            "http://192.168.1.0/24",
            "http://10.0.0.0/8",
            "http://172.16.0.0/12",
        ],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )


def rate_limit_middleware(app: FastAPI, requests_per_minute: int = 60) -> None:
    """
    配置限流中间件

    Args:
        app: FastAPI应用实例
        requests_per_minute: 每分钟允许的请求数（默认60）
    """
    app.add_middleware(RateLimitMiddleware, requests_per_minute=requests_per_minute)


def timeout_config() -> dict:
    """
    获取超时配置

    Returns:
        dict: 超时配置字典，包含各类型超时时间（秒）
    """
    default_config = {
        "http_timeout": 30,
        "database_timeout": 10,
        "file_operation_timeout": 60,
        "slow_query_threshold": 5,
    }

    #尝试从配置文件加载
    try:
        config = get_config()
        timeout_config_dict = config.get("timeout", {})
        return {
            "http_timeout": timeout_config_dict.get("http_timeout", default_config["http_timeout"]),
            "database_timeout": timeout_config_dict.get("database_timeout", default_config["database_timeout"]),
            "file_operation_timeout": timeout_config_dict.get("file_operation_timeout", default_config["file_operation_timeout"]),
            "slow_query_threshold": timeout_config_dict.get("slow_query_threshold", default_config["slow_query_threshold"]),
        }
    except Exception:
        return default_config


# ============================================================================
# 超时和错误处理
# ============================================================================

async def timeout_handler(request: Request, exc: Exception) -> JSONResponse:
    """
    超时异常处理函数

    Args:
        request: 请求对象
        exc: 异常对象

    Returns:
        JSONResponse: 友好的错误响应
    """
    return JSONResponse(
        status_code=status.HTTP_504_GATEWAY_TIMEOUT,
        content={
            "detail": "请求超时，请稍后再试",
            "error": "request_timeout",
        },
    )


def verify_api_key(api_key: str) -> bool:
    """
    验证API Key是否合法

    Args:
        api_key: 待验证的API Key

    Returns:
        bool: True表示合法，False表示非法
    """
    if not api_key:
        return False
    return api_key in _API_KEYS


def get_current_api_key(x_api_key: Optional[str] = Header(None, alias="X-API-Key")) -> str:
    """
    依赖注入函数：从请求头获取并验证API Key

    Args:
        x_api_key: X-API-Key请求头值（由FastAPI自动从请求头提取）

    Returns:
        str: 经验证的API Key

    Raises:
        HTTPException: 当API Key无效时抛出401错误
    """
    if not x_api_key:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="缺少 X-API-Key 请求头",
            headers={"WWW-Authenticate": "ApiKey"},
        )

    if not verify_api_key(x_api_key):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="无效的 API Key",
            headers={"WWW-Authenticate": "ApiKey"},
        )

    return x_api_key


# ============================================================================
# FastAPI应用
# ============================================================================

app = FastAPI(
    title="AI辅助开发责任契约生成器 API",
    description="""
为医院信息科提供与HIS厂商签订定制开发合同时的AI溯源契约工具的REST接口。

## 功能概述

- **契约生成**：生成AI辅助开发责任契约Word文档
- **溯源管理**：生成和验证机器可读溯源JSON文件
- **厂商登记**：Excel格式供应商AI使用登记

## 认证方式

所有 `/contracts/*` 和 `/provenance/*` 端点需要 `X-API-Key` 请求头。

## 响应格式

所有响应均为 JSON 格式，包含 `success`、`message` 等字段。
    """,
    version="1.0.0",
    contact={
        "name": "AI辅助开发责任契约生成器",
        "url": "https://github.com/your-repo/ai-development-liability-contractor",
    },
    license_info={
        "name": "MIT License",
        "url": "https://opensource.org/licenses/MIT",
    },
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json",
)

# 配置CORS（允许医院内网访问）
configure_cors(app)

# 配置限流（每分钟60次请求）
rate_limit_middleware(app, requests_per_minute=60)

# 全局计数器
_metrics = {
    "validation_count": 0,
    "generation_count": 0,
    "start_time": datetime.now(),
}


# ============================================================================
# 辅助函数
# ============================================================================

def _check_dependencies() -> dict:
    """检查依赖是否就绪"""
    deps = {
        "config": False,
        "contract_generator": False,
        "provenance_validator": False,
        "db": False,
    }

    # 检查配置
    try:
        config = get_config()
        deps["config"] = True
    except Exception:
        pass

    # 检查契约生成器
    try:
        gen = ContractGenerator(config={})
        gen.create_document()
        deps["contract_generator"] = True
    except Exception:
        pass

    # 检查验证器
    try:
        validator = ProvenanceValidator()
        deps["provenance_validator"] = True
    except Exception:
        pass

    # 检查数据库（如果存在）
    db_path = "provenance.db"
    if os.path.exists(db_path):
        try:
            store = ProvenanceStore(db_path=db_path)
            store.init_db()
            store.close()
            deps["db"] = True
        except Exception:
            pass
    else:
        # 数据库不存在也算就绪（只是尚未初始化）
        deps["db"] = True

    return deps


# ============================================================================
# 健康检查端点
# ============================================================================

@app.get("/health", response_model=HealthResponse, tags=["系统"])
def get_health():
    """
    获取服务健康状态

    返回服务状态、当前时间戳和版本号
    """
    return JSONResponse({
        "status": "healthy",
        "timestamp": datetime.now().isoformat(),
        "version": "1.0.0",
    })


@app.get("/ready", response_model=ReadyResponse, tags=["系统"])
def get_ready():
    """
    获取服务就绪状态

    检查所有依赖项（配置、契约生成器、验证器、数据库）是否可用
    """
    deps = _check_dependencies()
    all_ready = all(deps.values())

    return JSONResponse({
        "status": "ready" if all_ready else "not_ready",
        "ready": all_ready,
        "dependencies": deps,
    })


@app.get("/metrics", response_model=MetricsResponse, tags=["系统"])
def get_metrics():
    """
    获取基本度量

    返回验证次数、生成次数、厂商数量和运行时间
    """
    uptime = (datetime.now() - _metrics["start_time"]).total_seconds()

    # 统计厂商数量
    vendor_count = 0
    db_path = "provenance.db"
    if os.path.exists(db_path):
        try:
            store = ProvenanceStore(db_path=db_path)
            store.init_db()
            records = store.query_all()
            store.close()

            vendor_names = set()
            for rec in records:
                vname = rec.get("vendor_name") or rec.get("vendor_id")
                if vname:
                    vendor_names.add(vname)
            vendor_count = len(vendor_names)
        except Exception:
            pass

    return JSONResponse({
        "validation_count": _metrics["validation_count"],
        "generation_count": _metrics["generation_count"],
        "vendor_count": vendor_count,
        "uptime_seconds": round(uptime, 2),
    })


# ============================================================================
# 契约生成端点
# ============================================================================

@app.post("/contracts/generate", response_model=ContractGenerateResponse, tags=["契约"])
def generate_contract(request: ContractGenerateRequest, _api_key: str = Depends(get_current_api_key)):
    """
    生成AI辅助开发责任契约Word文档

    请求参数：
    - vendor: 厂商名称（必填）
    - project: 项目名称（可选）
    - hospital_name: 医院名称（可选，默认"某医院信息科"）
    - ai_tools: AI工具列表（可选）
    """
    try:
        config = get_config()

        # 确定输出路径
        output_dir = config.get("output_dir", "./output")
        os.makedirs(output_dir, exist_ok=True)

        vendor_safe = request.vendor.replace(" ", "_").replace("/", "_")
        project_suffix = f"_{request.project.replace(' ', '_').replace('/', '_')}" if request.project else ""
        output_path = os.path.join(output_dir, f"AI契约_{vendor_safe}{project_suffix}.docx")

        # 创建契约生成器
        generator = ContractGenerator(config=config)
        generator.create_document()
        generator.set_document_styles()

        # 添加标题
        generator.add_title("AI辅助开发责任契约")

        # 添加厂商信息（如果提供）
        if request.project or request.ai_tools:
            generator.add_section("厂商信息", level=1)
            generator.add_body_paragraph(f"供应商名称：{request.vendor}")
            if request.project:
                generator.add_body_paragraph(f"项目名称：{request.project}")
            if request.ai_tools:
                generator.add_body_paragraph(f"使用的AI工具：{', '.join(request.ai_tools)}")

        # 添加契约条款
        generator.add_section("契约条款", level=1)
        clauses = generator.define_clauses()
        for clause in clauses:
            generator.add_clause(clause)

        # 添加签署页
        generator.add_signature_page()

        # 添加附录（Schema说明）
        generator.add_appendix()

        # 保存文档
        generator.save(output_path)

        # 更新计数
        _metrics["generation_count"] += 1

        # 获取文件大小
        file_size = os.path.getsize(output_path) if os.path.exists(output_path) else None

        return JSONResponse({
            "success": True,
            "output_path": output_path,
            "message": f"契约文档已生成: {output_path}",
            "file_size": file_size,
        })

    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"契约生成失败: {str(e)}"
        )


# ============================================================================
# 溯源端点
# ============================================================================

@app.post("/provenance/init", response_model=ProvenanceInitResponse, tags=["溯源"])
def init_provenance(request: ProvenanceInitRequest = None, _api_key: str = Depends(get_current_api_key)):
    """
    生成溯源文件空白模板JSON

    请求参数：
    - with_example: 是否生成含示例值的模板（默认False）
    - output_path: 输出文件路径（可选）
    """
    try:
        # 生成模板JSON
        if request and request.with_example:
            template_json = create_example_template()
        else:
            template_json = create_blank_template()

        # 如果指定输出路径，写入文件
        output_path = None
        if request and request.output_path:
            output_path = request.output_path
            os.makedirs(os.path.dirname(output_path) or ".", exist_ok=True)
            with open(output_path, "w", encoding="utf-8") as f:
                f.write(template_json)

        return JSONResponse({
            "success": True,
            "output_path": output_path,
            "template_json": template_json,
            "message": "溯源模板已生成" if output_path else "溯源模板已返回",
        })

    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"溯源模板生成失败: {str(e)}"
        )


@app.post("/provenance/validate", response_model=ProvenanceValidateResponse, tags=["溯源"])
def validate_provenance(request: ProvenanceValidateRequest, _api_key: str = Depends(get_current_api_key)):
    """
    验证溯源JSON数据

    请求参数：
    - provenance_data: 溯源记录JSON数据（dict格式）
    """
    try:
        validator = ProvenanceValidator()
        result = validator.validate(request.provenance_data)

        # 更新计数
        _metrics["validation_count"] += 1

        return JSONResponse({
            "is_valid": result.is_valid,
            "error_count": len(result.errors),
            "warning_count": len(result.warnings),
            "errors": result.errors,
            "warnings": result.warnings,
        })

    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"溯源验证失败: {str(e)}"
        )


# ============================================================================
# 全局异常处理
# ============================================================================

from starlette.exceptions import HTTPException as StarletteHTTPException


@app.exception_handler(StarletteHTTPException)
async def http_exception_handler(request: Request, exc: StarletteHTTPException) -> JSONResponse:
    """
    HTTP异常全局处理器
    提供友好的错误返回格式

    Args:
        request: 请求对象
        exc: HTTP异常

    Returns:
        JSONResponse: 格式化错误响应
    """
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "detail": exc.detail,
            "error": f"http_error_{exc.status_code}",
            "status_code": exc.status_code,
        },
    )


@app.exception_handler(Exception)
async def general_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    """
    通用异常全局处理器
    捕获所有未处理的异常，返回友好错误信息

    Args:
        request: 请求对象
        exc: 异常对象

    Returns:
        JSONResponse: 格式化错误响应
    """
    # 判断是否为超时异常
    error_type = type(exc).__name__
    is_timeout = "Timeout" in error_type or "timeout" in str(exc).lower()

    if is_timeout:
        return JSONResponse(
            status_code=status.HTTP_504_GATEWAY_TIMEOUT,
            content={
                "detail": "请求超时，请稍后再试",
                "error": "request_timeout",
                "error_type": error_type,
            },
        )

    # 其他异常
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={
            "detail": f"服务内部错误: {str(exc)}",
            "error": "internal_server_error",
            "error_type": error_type,
        },
    )


# ============================================================================
# 主入口（用于直接运行）
# ============================================================================

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)