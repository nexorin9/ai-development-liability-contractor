"""
CLI命令行入口
使用Typer构建医院信息科AI契约工具命令行界面

支持命令组：
- contract: 契约相关命令（generate-contract）
- provenance: 溯源相关命令（init-provenance, validate-provenance）
- vendor: 厂商相关命令（list-vendors）
"""

import os
import sys
import tempfile
from pathlib import Path
from typing import Optional, Annotated

import typer
from rich.console import Console
from rich.table import Table

from .config_loader import get_config
from .contract_generator import ContractGenerator
from .schema_def import ProvenanceValidator, ValidationResult, ProvenanceStore
from .excel_helper import ExcelVendorRegistry

# 全局选项类型（所有子命令共享）
GlobalConfigPath = Annotated[Optional[str], typer.Option("--config", help="配置文件路径")]
GlobalVerbose = Annotated[bool, typer.Option("--verbose", "-vv", help="详细输出")]

# 主应用（命令组）
app = typer.Typer(
    name="ai-liability",
    help="AI辅助开发责任契约生成器 - 为医院信息科提供与HIS厂商签订定制开发合同时的AI溯源契约工具",
    add_completion=False,
    rich_markup_mode="rich",
)

# 子应用：契约命令组
contract_app = typer.Typer(
    name="contract",
    help="契约生成相关命令",
    add_completion=False,
)

# 子应用：溯源命令组
provenance_app = typer.Typer(
    name="provenance",
    help="溯源文件相关命令",
    add_completion=False,
)

# 子应用：厂商命令组
vendor_app = typer.Typer(
    name="vendor",
    help="厂商管理相关命令",
    add_completion=False,
)

# 子应用：补全命令组
completion_app = typer.Typer(
    name="completion",
    help="Shell自动补全安装命令",
    add_completion=False,
)

# 子应用：Excel命令组
excel_app = typer.Typer(
    name="excel",
    help="Excel供应商登记表相关命令",
    add_completion=False,
)

# 将子应用注册到主应用
app.add_typer(contract_app, name="contract")
app.add_typer(provenance_app, name="provenance")
app.add_typer(vendor_app, name="vendor")
app.add_typer(completion_app, name="completion")
app.add_typer(excel_app, name="excel")

console = Console()


# ============================================================================
# 契约命令组
# ============================================================================

@contract_app.command("generate-contract")
def generate_contract(
    vendor: str = typer.Option(..., "--vendor", "-v", help="厂商名称（必填）", prompt=True),
    project: Optional[str] = typer.Option(None, "--project", "-p", help="项目名称（可选）"),
    output: Optional[str] = typer.Option(None, "--output", "-o", help="输出文件路径（可选）"),
    dry_run: bool = typer.Option(False, "--dry-run", help="使用模拟数据生成契约"),
    config_path: GlobalConfigPath = None,
    verbose: GlobalVerbose = False,
) -> None:
    """
    生成AI辅助开发责任契约Word文档

    示例：
      ai-liability contract generate-contract --vendor "某科技公司"
      ai-liability contract generate-contract --vendor "某科技公司" --project "HIS升级项目"
      ai-liability contract generate-contract --vendor "某科技公司" --output ./contract.docx --dry-run
    """
    try:
        # 加载配置
        config = get_config(config_path=config_path)

        # 确定输出路径
        if not output:
            output_dir = config.get("output_dir", "./output")
            os.makedirs(output_dir, exist_ok=True)
            vendor_safe = vendor.replace(" ", "_").replace("/", "_")
            project_suffix = f"_{project.replace(' ', '_').replace('/', '_')}" if project else ""
            output = os.path.join(output_dir, f"AI契约_{vendor_safe}{project_suffix}.docx")

        # 如果是dry_run模式，尝试使用样例数据
        if dry_run:
            console.print("[yellow]--dry-run 模式：使用样例数据生成契约[/yellow]")
            # 尝试从 samples/vendors.csv 读取第一个厂商数据
            sample_vendors_csv = Path(__file__).parent.parent / "samples" / "vendors.csv"
            if sample_vendors_csv.exists():
                import csv
                with open(sample_vendors_csv, 'r', encoding='utf-8') as f:
                    reader = csv.DictReader(f)
                    first_row = next(reader, None)
                    if first_row:
                        vendor_display = first_row.get("vendor_name", "模拟科技有限公司")
                        project_display = first_row.get("project", "模拟HIS系统升级项目")
                        ai_tools_str = first_row.get("ai_tools", "GPT-4,Claude-3,Cursor")
                        ai_tools = [t.strip() for t in ai_tools_str.split(",")]
                        console.print(f"[dim]从 samples/vendors.csv 加载: {vendor_display}[/dim]")
                    else:
                        vendor_display = "模拟科技有限公司"
                        project_display = "模拟HIS系统升级项目"
                        ai_tools = ["GPT-4", "Claude-3", "Cursor"]
            else:
                vendor_display = "模拟科技有限公司"
                project_display = "模拟HIS系统升级项目"
                ai_tools = ["GPT-4", "Claude-3", "Cursor"]
        else:
            vendor_display = vendor
            project_display = project or "未指定项目"
            ai_tools = []

        if verbose:
            console.print(f"[dim]厂商: {vendor_display}[/dim]")
            console.print(f"[dim]项目: {project_display}[/dim]")
            console.print(f"[dim]输出: {output}[/dim]")

        # 创建契约生成器
        generator = ContractGenerator(config=config)

        # 创建文档
        generator.create_document()
        generator.set_document_styles()

        # 添加标题
        generator.add_title("AI辅助开发责任契约")

        # 添加契约条款
        clauses = generator.define_clauses()
        for clause in clauses:
            generator.add_clause(clause)

        # 添加签署页
        generator.add_signature_page()

        # 添加附录（Schema说明）
        generator.add_appendix()

        # 保存文档
        generator.save(output)

        console.print(f"[green]✓[/green] 契约文档已生成: {output}")

        # 输出签署说明
        console.print()
        console.print("[bold]签署说明：[/bold]")
        console.print(" 1. 请将生成的契约文档打印")
        console.print("  2. 甲乙双方在签署页签字盖章")
        console.print("  3. 各执一份保存备查")
        console.print()
        console.print("[bold]后续步骤：[/bold]")
        console.print("  - 使用 [cyan]init-provenance[/cyan] 命令生成溯源文件模板")
        console.print("  -厂商填写溯源文件后，使用 [cyan]validate-provenance[/cyan] 命令验证")

    except Exception as e:
        console.print(f"[red]错误: {e}[/red]")
        if verbose:
            import traceback
            console.print(f"[dim]{traceback.format_exc()}[/dim]")
        raise typer.Exit(1)


# ============================================================================
# 溯源命令组
# ============================================================================

@provenance_app.command("init")
def init_provenance(
    output: str = typer.Option("provenance_template.json", "--output", "-o", help="模板输出路径"),
    with_example: bool = typer.Option(False, "--with-example", help="生成含示例值的模板"),
    config_path: GlobalConfigPath = None,
    verbose: GlobalVerbose = False,
) -> None:
    """
    生成溯源文件空白模板（供厂商下载填写）

    示例：
      ai-liability provenance init
      ai-liability provenance init --output ./provenance.json --with-example
    """
    import json
    from datetime import datetime

    if with_example:
        template = {
            "model_name": "GPT-4",
            "version": "2024-01",
            "generated_at": datetime.now().isoformat(),
            "developer_signoff": "张三",
            "audit_status": "pending",
            "files_changed": ["src/auth.py", "src/role.py"],
            "commit_hash": "abc123def456",
            "review_status": "none",
            "prompt_version": "v1.0",
            "additional_notes": "首次生成溯源记录"
        }
    else:
        template = {
            "model_name": "",
            "version": "",
            "generated_at": "",
            "developer_signoff": "",
            "audit_status": "pending",
            "files_changed": [],
            "commit_hash": "",
            "review_status": "none",
            "prompt_version": "",
            "additional_notes": ""
        }

    try:
        with open(output, 'w', encoding='utf-8') as f:
            json.dump(template, f, ensure_ascii=False, indent=2)

        console.print(f"[green]✓[/green] 溯源模板已生成: {output}")

        if verbose or with_example:
            console.print("[dim]Schema字段说明：[/dim]")
            console.print("  - model_name: AI模型名称（如 GPT-4、Claude-3）")
            console.print("  - version: 模型版本号")
            console.print("  - generated_at: 代码生成时间（ISO8601格式）")
            console.print("  - developer_signoff: 开发人员签字确认")
            console.print("  - audit_status: 审核状态（pending/approved/rejected）")
            console.print("  - files_changed: 本次生成所涉及的文件列表")

    except Exception as e:
        console.print(f"[red]错误: {e}[/red]")
        raise typer.Exit(1)


@provenance_app.command("validate")
def validate_provenance(
    file: Optional[str] = typer.Option(None, "--file", "-f", help="溯源JSON文件路径"),
    config_path: GlobalConfigPath = None,
    verbose: GlobalVerbose = False,
    output: Optional[str] = typer.Option(None, "--output", "-o", help="验证报告输出路径"),
    dry_run: bool = typer.Option(False, "--dry-run", help="使用样例数据验证Schema"),
) -> None:
    """
    验证厂商提交的溯源JSON文件

    示例：
      ai-liability provenance validate --file ./provenance.json
      ai-liability provenance validate --file ./provenance.json --verbose --output report.json
      ai-liability provenance validate --dry-run
    """
    import json

    try:
        # 如果是dry_run模式，使用样例数据
        if dry_run:
            if file:
                console.print("[yellow]忽略 --file 参数，--dry-run 模式下使用样例数据[/yellow]")
            sample_provenance = Path(__file__).parent.parent / "samples" / "provenance_example.json"
            if sample_provenance.exists():
                with open(sample_provenance, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                console.print(f"[yellow]--dry-run 模式：使用 {sample_provenance.name} 验证Schema[/yellow]")
            else:
                console.print("[red]错误: 样例文件 samples/provenance_example.json 不存在[/red]")
                raise typer.Exit(1)
        elif file:
            with open(file, 'r', encoding='utf-8') as f:
                data = json.load(f)
        else:
            console.print("[red]错误: 必须提供 --file 参数或使用 --dry-run[/red]")
            console.print("[dim]示例：ai-liability provenance validate --file ./provenance.json[/dim]")
            console.print("[dim]       ai-liability provenance validate --dry-run[/dim]")
            raise typer.Exit(1)

        # 使用 ProvenanceValidator 进行验证
        validator = ProvenanceValidator()
        result = validator.validate(data)

        if result.is_valid:
            console.print(f"[green]✓[/green] 验证通过: {file}")
            console.print(f"  - 错误数: {len(result.errors)}")
            console.print(f"  - 警告数: {len(result.warnings)}")
        else:
            console.print(f"[red]✗[/red] 验证失败: {file}")
            console.print(f"  - 错误数: {len(result.errors)}")
            console.print(f"  - 警告数: {len(result.warnings)}")
            console.print()
            console.print("[bold red]错误列表：[/bold red]")
            for err in result.errors:
                console.print(f"  - [red][{err['field']}] {err['message']}[/red]")

        # --verbose 时输出详细字段级错误和格式化报告
        if verbose and result.errors:
            console.print()
            console.print("[bold]详细字段级错误：[/bold]")
            for err in result.errors:
                field = err.get('field', '$')
                message = err.get('message', '')
                console.print(f"  字段 [{field}]: {message}")
                # 尝试给出修正建议
                suggestion = validator.suggest_correction(field, data.get(field))
                if suggestion:
                    console.print(f"    建议: {suggestion}")

        if verbose and result.warnings:
            console.print()
            console.print("[bold yellow]警告列表：[/bold yellow]")
            for warn in result.warnings:
                console.print(f"  - [yellow][{warn['field']}] {warn['message']}[/yellow]")

        # 检测未知字段（verbose模式）
        if verbose:
            unknown_fields = validator.handle_unknown_fields(data)
            if unknown_fields:
                console.print()
                console.print("[bold yellow]未知字段提示：[/bold yellow]")
                for uf in unknown_fields:
                    console.print(f"  - [yellow]{uf['message']}[/yellow]")

        # 输出到文件
        if output:
            report = {
                "file": file,
                "is_valid": result.is_valid,
                "errors": result.errors,
                "warnings": result.warnings
            }
            with open(output, 'w', encoding='utf-8') as f:
                json.dump(report, f, ensure_ascii=False, indent=2)
            console.print(f"[green]✓[/green] 验证报告已保存: {output}")

    except FileNotFoundError:
        console.print(f"[red]错误: 文件不存在 {file}[/red]")
        raise typer.Exit(1)
    except json.JSONDecodeError as e:
        console.print(f"[red]错误: JSON格式不正确 {e}[/red]")
        raise typer.Exit(1)
    except Exception as e:
        console.print(f"[red]错误: {e}[/red]")
        if verbose:
            import traceback
            console.print(f"[dim]{traceback.format_exc()}[/dim]")
        raise typer.Exit(1)


# ============================================================================
# 厂商命令组
# ============================================================================

@vendor_app.command("list")
def list_vendors(
    config_path: GlobalConfigPath = None,
    verbose: GlobalVerbose = False,
) -> None:
    """
    列出已登记的厂商列表（从本地SQLite数据库读取）

    示例：
      ai-liability vendor list
    """
    try:
        # 尝试从数据库读取已登记的厂商
        db_path = "provenance.db"
        if not os.path.exists(db_path):
            console.print("[yellow]提示：尚未登记任何厂商记录[/yellow]")
            console.print("[dim]请先使用 contract generate-contract 生成契约，再通过 API登记溯源记录[/dim]")
            return

        store = ProvenanceStore(db_path=db_path)
        store.init_db()
        records = store.query_all()
        store.close()

        if not records:
            console.print("[yellow]提示：数据库中暂无厂商记录[/yellow]")
            console.print("[dim]请先通过 API 登记溯源记录[/dim]")
            return

        # 按厂商名聚合
        vendor_map: dict[str, dict] = {}
        for rec in records:
            vname = rec.get("vendor_name") or rec.get("vendor_id") or "未知厂商"
            if vname not in vendor_map:
                vendor_map[vname] = {
                    "name": vname,
                    "project_count": 0,
                    "record_count": 0,
                    "latest_at": None,
                }
            vendor_map[vname]["record_count"] += 1
            if rec.get("project_name"):
                vendor_map[vname]["project_count"] += 1
            generated = rec.get("generated_at") or rec.get("created_at")
            if generated:
                if not vendor_map[vname]["latest_at"] or generated > vendor_map[vname]["latest_at"]:
                    vendor_map[vname]["latest_at"] = generated

        #渲染表格
        table = Table(title="已登记厂商列表")
        table.add_column("厂商名称", style="cyan")
        table.add_column("溯源记录数", justify="right", style="green")
        table.add_column("项目数", justify="right", style="blue")
        table.add_column("最新登记时间", style="dim")

        vendors_sorted = sorted(vendor_map.values(), key=lambda x: x["record_count"], reverse=True)
        for v in vendors_sorted:
            latest = v["latest_at"] or "-"
            table.add_row(
                v["name"],
                str(v["record_count"]),
                str(v["project_count"]),
                latest[:19] if latest and len(latest) >= 19 else (latest or "-"),
            )

        console.print(table)
        console.print(f"\n[dim]共 {len(vendors_sorted)} 家厂商，{sum(v['record_count'] for v in vendors_sorted)} 条记录[/dim]")

    except Exception as e:
        console.print(f"[red]错误: {e}[/red]")
        if verbose:
            import traceback
            console.print(f"[dim]{traceback.format_exc()}[/dim]")
        raise typer.Exit(1)


# ============================================================================
# Excel命令组
# ============================================================================

@excel_app.command("create-registry")
def create_registry(
    vendors: Optional[str] = typer.Option(None, "--vendors", "-v", help="逗号分隔的供应商名称列表"),
    output: Optional[str] = typer.Option(None, "--output", "-o", help="输出Excel文件路径"),
    config_path: GlobalConfigPath = None,
    verbose: GlobalVerbose = False,
) -> None:
    """
    创建供应商AI使用登记表Excel文件

    示例：
      ai-liability excel create-registry
      ai-liability excel create-registry --vendors "某科技公司,某信息公司" --output ./registry.xlsx
    """
    try:
        config = get_config(config_path=config_path)

        # 确定输出路径
        if not output:
            output_dir = config.get("output_dir", "./output")
            os.makedirs(output_dir, exist_ok=True)
            output = os.path.join(output_dir, "供应商AI使用登记表.xlsx")

        # 解析供应商列表
        vendor_list = []
        if vendors:
            vendor_list = [v.strip() for v in vendors.split(",") if v.strip()]

        # 创建Excel登记表
        registry = ExcelVendorRegistry(config=config)
        registry.create_workbook()
        registry.add_sheet()
        registry.set_header_styles()
        registry.add_column_headers()
        registry.add_data_validation()

        # 如果有供应商数据，添加数据行
        if vendor_list:
            for idx, vendor_name in enumerate(vendor_list, start=2):
                ws = registry.get_worksheet()
                ws.cell(row=idx, column=1).value = vendor_name
                ws.cell(row=idx, column=4).value = "pending"

        # 保存文件
        wb = registry.get_workbook()
        wb.save(output)

        console.print(f"[green]✓[/green] 供应商登记表已生成: {output}")
        console.print(f"  - 供应商数量: {len(vendor_list) if vendor_list else 0}")
        console.print("[dim]提示：请在Excel中填写AI工具、模型版本等信息[/dim]")

    except Exception as e:
        console.print(f"[red]错误: {e}[/red]")
        if verbose:
            import traceback
            console.print(f"[dim]{traceback.format_exc()}[/dim]")
        raise typer.Exit(1)


@excel_app.command("import-vendors")
def import_vendors(
    input: str = typer.Option(..., "--input", "-i", help="CSV或Excel文件路径", prompt="请输入CSV或Excel文件路径"),
    config_path: GlobalConfigPath = None,
    verbose: GlobalVerbose = False,
) -> None:
    """
    从CSV或Excel文件导入供应商信息

    示例：
      ai-liability excel import-vendors --input ./vendors.csv
      ai-liability excel import-vendors --input ./vendors.xlsx
    """
    try:
        from pathlib import Path

        file_path = Path(input)

        if not file_path.exists():
            console.print(f"[red]错误: 文件不存在 {input}[/red]")
            raise typer.Exit(1)

        registry = ExcelVendorRegistry()
        suffix = file_path.suffix.lower()

        if suffix == ".csv":
            vendors = registry.import_from_csv(str(file_path))
        elif suffix in (".xlsx", ".xls"):
            vendors = registry.import_from_excel(str(file_path))
        else:
            console.print(f"[red]错误: 不支持的文件格式 {suffix}[/red]")
            console.print("支持的格式: .csv, .xlsx, .xls")
            raise typer.Exit(1)

        # 校验数据
        is_valid, errors = registry.validate_excel_data(vendors)

        success_count = len(vendors)
        error_count = len(errors)

        console.print(f"[green]✓[/green] 导入完成")
        console.print(f"  - 成功: {success_count} 条")
        if error_count > 0:
            console.print(f"  -失败: {error_count} 条")

        if errors:
            console.print()
            console.print("[bold red]错误列表：[/bold red]")
            for err in errors[:20]:  # 最多显示20条
                console.print(f"  - [red]{err}[/red]")
            if error_count > 20:
                console.print(f"  [dim]... 还有 {error_count - 20} 条错误未显示[/dim]")

        if verbose and vendors:
            console.print()
            console.print("[bold]导入的供应商列表：[/bold]")
            for v in vendors[:10]:
                console.print(f"  - {v.get('vendor_name', '')} | {v.get('project', '')} | {v.get('ai_tools', '')}")
            if len(vendors) > 10:
                console.print(f"  [dim]... 还有 {len(vendors) - 10} 家供应商[/dim]")

    except Exception as e:
        console.print(f"[red]错误: {e}[/red]")
        if verbose:
            import traceback
            console.print(f"[dim]{traceback.format_exc()}[/dim]")
        raise typer.Exit(1)


@excel_app.command("export-report")
def export_report(
    output: str = typer.Option(..., "--output", "-o", help="Excel输出路径", prompt="请输入输出Excel文件路径"),
    db_path: Optional[str] = typer.Option(None, "--db", help="SQLite数据库路径"),
    config_path: GlobalConfigPath = None,
    verbose: GlobalVerbose = False,
) -> None:
    """
    将溯源记录导出为Excel格式报告

    示例：
      ai-liability excel export-report --output ./report.xlsx
      ai-liability excel export-report --output ./report.xlsx --db ./provenance.db
    """
    try:
        from .schema_def import ProvenanceStore

        # 确定数据库路径
        if not db_path:
            db_path = "provenance.db"

        if not os.path.exists(db_path):
            console.print(f"[yellow]提示：数据库文件不存在 {db_path}[/yellow]")
            console.print("[dim]请先通过API登记溯源记录后再导出报告[/dim]")
            raise typer.Exit(1)

        # 从数据库读取记录
        store = ProvenanceStore(db_path=db_path)
        store.init_db()
        records = store.query_all()
        store.close()

        if not records:
            console.print("[yellow]提示：数据库中暂无溯源记录[/yellow]")
            raise typer.Exit(0)

        # 导出为Excel
        registry = ExcelVendorRegistry()
        registry.export_to_excel(records, output)

        console.print(f"[green]✓[/green] 报告已导出: {output}")
        console.print(f"  - 导出记录数: {len(records)}")

        if verbose:
            console.print()
            console.print("[bold]报告内容概览：[/bold]")
            console.print("  - 溯源记录汇总表（含模型名称、版本、生成时间、审核状态等）")

    except Exception as e:
        console.print(f"[red]错误: {e}[/red]")
        if verbose:
            import traceback
            console.print(f"[dim]{traceback.format_exc()}[/dim]")
        raise typer.Exit(1)


# ============================================================================
# Shell自动补全命令组
# ============================================================================

def get_bash_completion_script(app_name: str = "ai-liability") -> str:
    """生成 Bash 补全脚本"""
    return f'''
# Bash completion for {app_name}
# 自动生成，请勿手动修改

{app_name}_completion() {{
    local cur prev opts
    COMPREPLY=()
    cur="${{COMP_WORDS[COMP_CWORD]}}"
    prev="${{COMP_WORDS[COMP_CWORD-1]}}"

    opts="contract provenance vendor completion --help --verbose --config"

    if [[ ${{cur}} == -* ]] ; then
        COMPREPLY=( $(compgen -W "$opts" -- ${{cur}}) )
        return 0
    fi

    # 子命令补全
    case "${{prev}}" in
        contract)
            COMPREPLY=( $(compgen -W "generate-contract" -- ${{cur}}) )
            ;;
        provenance)
            COMPREPLY=( $(compgen -W "init validate" -- ${{cur}}) )
            ;;
        vendor)
            COMPREPLY=( $(compgen -W "list" -- ${{cur}}) )
            ;;
        completion)
            COMPREPLY=( $(compgen -W "install show" -- ${{cur}}) )
            ;;
    esac
    return 0
}}

complete -F {app_name}_completion {app_name}
'''


def get_zsh_completion_script(app_name: str = "ai-liability") -> str:
    """生成 Zsh 补全脚本"""
    return f'''
# Zsh completion for {app_name}
# 自动生成，请勿手动修改

_{app_name}_completion() {{
    local -a main_commands
    main_commands=(
        "contract:契约生成相关命令"
        "provenance:溯源文件相关命令"
        "vendor:厂商管理相关命令"
        "completion:Shell补全安装"
    )

    local -a contract_commands
    contract_commands=(
        "generate-contract:生成AI契约文档"
    )

    local -a provenance_commands
    provenance_commands=(
        "init:生成溯源文件模板"
        "validate:验证溯源文件"
    )

    local -a vendor_commands
    vendor_commands=(
        "list:列出已登记厂商"
    )

    local -a global_opts
    global_opts=(
        "--config:配置文件路径"
        "--verbose:详细输出"
        "--help:显示帮助"
    )

    _describe 'main_commands' main_commands
    _describe 'contract_commands' contract_commands
    _describe 'provenance_commands' provenance_commands
    _describe 'vendor_commands' vendor_commands
    _describe 'global_opts' global_opts
}}

compdef _{app_name}_completion {app_name}
'''


def get_powershell_completion_script(app_name: str = "ai-liability") -> str:
    """生成 PowerShell 补全脚本"""
    return f'''
# PowerShell completion for {app_name}
# 自动生成，请勿手动修改

Register-ArgumentCompleter -Native -CommandName {app_name} -ScriptBlock {{
    param($wordToComplete, $commandAst, $cursorPosition)

    $commands = @(
        @{{
            Command = "contract"
            Description = "契约生成相关命令"
        }}
        @{{
            Command = "contract generate-contract"
            Description = "生成AI契约文档"
        }}
        @{{
            Command = "provenance"
            Description = "溯源文件相关命令"
        }}
        @{{
            Command = "provenance init"
            Description = "生成溯源文件模板"
        }}
        @{{
            Command = "provenance validate"
            Description = "验证溯源文件"
        }}
        @{{
            Command = "vendor"
            Description = "厂商管理相关命令"
        }}
        @{{
            Command = "vendor list"
            Description = "列出已登记厂商"
        }}
        @{{
            Command = "completion"
            Description = "Shell补全安装"
        }}
        @{{
            Command = "completion install"
            Description = "安装Shell补全"
        }}
        @{{
            Command = "completion show"
            Description = "显示补全脚本"
        }}
    )

    $globalOpts = @(
        "--config",
        "--verbose",
        "--help"
    )

    $completions = @()
    foreach ($cmd in $commands) {{
        if ($cmd.Command -like "$wordToComplete*") {{
            $completions += [System.Management.Automation.CompletionResult]::new(
                $cmd.Command,
                $cmd.Command,
                "ParameterValue",
                $cmd.Description
            )
        }}
    }}

    foreach ($opt in $globalOpts) {{
        if ($opt -like "$wordToComplete*") {{
            $completions += [System.Management.Automation.CompletionResult]::new(
                $opt,
                $opt,
                "ParameterValue",
                "全局选项"
            )
        }}
    }}

    return $completions
}}
'''


@completion_app.command("install")
def install_completion(
    shell: str = typer.Option("bash", "--shell", "-s", help="Shell类型: bash, zsh, powershell"),
    config_path: GlobalConfigPath = None,
    verbose: GlobalVerbose = False,
) -> None:
    """
    安装Shell自动补全脚本

    示例：
      ai-liability completion install --shell bash
      ai-liability completion install --shell zsh
      ai-liability completion install --shell powershell
    """
    import shutil

    app_name = "ai-liability"

    if shell == "bash":
        script = get_bash_completion_script(app_name)
        # 写入临时文件并提示用户添加到 ~/.bashrc
        completion_dir = os.path.expanduser("~/.local/share/bash-completion/completions")
        os.makedirs(completion_dir, exist_ok=True)
        completion_file = os.path.join(completion_dir, app_name)

        try:
            with open(completion_file, 'w', encoding='utf-8') as f:
                f.write(script)
            os.chmod(completion_file, 0o644)
            console.print(f"[green]✓[/green] Bash补全已安装到: {completion_file}")
            console.print("[dim]下次打开新终端即可自动加载，或运行: source ~/.bashrc[/dim]")
        except PermissionError:
            # 尝试备用位置
            alt_file = os.path.expanduser(f"~/.{app_name}_completion.bash")
            with open(alt_file, 'w', encoding='utf-8') as f:
                f.write(script)
            console.print(f"[green]✓[/green] Bash补全脚本已生成: {alt_file}")
            console.print("[yellow]请手动添加以下内容到 ~/.bashrc：[/yellow]")
            console.print(f"  source {alt_file}")

    elif shell == "zsh":
        script = get_zsh_completion_script(app_name)
        completion_dir = os.path.expanduser("~/.zsh/completion")
        os.makedirs(completion_dir, exist_ok=True)
        completion_file = os.path.join(completion_dir, f"_{app_name}")

        try:
            with open(completion_file, 'w', encoding='utf-8') as f:
                f.write(script)
            os.chmod(completion_file, 0o644)
            console.print(f"[green]✓[/green] Zsh补全已安装到: {completion_file}")
            console.print("[dim]确保 ~/.zshrc 中有: fpath+=(~/.zsh/completion)[/dim]")
            console.print("[dim]然后运行: autoload -Uz compinit && compinit[/dim]")
        except PermissionError:
            alt_file = os.path.expanduser(f"~/.{app_name}_completion.zsh")
            with open(alt_file, 'w', encoding='utf-8') as f:
                f.write(script)
            console.print(f"[green]✓[/green] Zsh补全脚本已生成: {alt_file}")
            console.print("[yellow]请手动添加以下内容到 ~/.zshrc：[/yellow]")
            console.print(f"  source {alt_file}")
            console.print(f"  fpath+=(~/.zsh/completion)")

    elif shell == "powershell":
        script = get_powershell_completion_script(app_name)
        # PowerShell 补全通常放在 profile 中
        ps_profile_dir = os.path.expanduser("~/Documents/PowerShell")
        if not os.path.exists(ps_profile_dir):
            ps_profile_dir = os.path.expanduser("~/.config/powershell")

        completion_file = os.path.join(tempfile.gettempdir(), f"{app_name}_completion.ps1")

        with open(completion_file, 'w', encoding='utf-8') as f:
            f.write(script)

        console.print(f"[green]✓[/green] PowerShell补全脚本已生成: {completion_file}")
        console.print("[yellow]请在PowerShell中运行以下命令添加到profile：[/yellow]")
        console.print(f"  echo '. {completion_file}' >> $PROFILE")
        console.print("[dim]或者手动将脚本内容添加到 $PROFILE 文件中[/dim]")

    else:
        console.print(f"[red]不支持的Shell类型: {shell}[/red]")
        console.print("支持的类型: bash, zsh, powershell")
        raise typer.Exit(1)


@completion_app.command("show")
def show_completion(
    shell: str = typer.Option("bash", "--shell", "-s", help="Shell类型: bash, zsh, powershell"),
    config_path: GlobalConfigPath = None,
    verbose: GlobalVerbose = False,
) -> None:
    """
    显示Shell补全脚本内容

    示例：
      ai-liability completion show --shell bash
      ai-liability completion show --shell zsh
      ai-liability completion show --shell powershell
    """
    app_name = "ai-liability"

    if shell == "bash":
        console.print("[dim]# Bash 补全脚本[/dim]")
        console.print(get_bash_completion_script(app_name))
    elif shell == "zsh":
        console.print("[dim]# Zsh 补全脚本[/dim]")
        console.print(get_zsh_completion_script(app_name))
    elif shell == "powershell":
        console.print("[dim]# PowerShell 补全脚本[/dim]")
        console.print(get_powershell_completion_script(app_name))
    else:
        console.print(f"[red]不支持的Shell类型: {shell}[/red]")
        console.print("支持的类型: bash, zsh, powershell")
        raise typer.Exit(1)


# ============================================================================
# 主入口回调（用于显示全局帮助）
# ============================================================================

@app.callback()
def main_callback(
    ctx: typer.Context,
    config: GlobalConfigPath = None,
    verbose: GlobalVerbose = False,
) -> None:
    """
    AI辅助开发责任契约生成器

    为医院信息科提供与HIS厂商签订定制开发合同时的AI溯源契约工具

    子命令组：
      contract  契约生成相关命令（generate-contract）
      provenance 溯源文件相关命令（init、validate）
      vendor 厂商管理相关命令（list）
      excel Excel供应商登记表相关命令（create-registry、import-vendors、export-report）
      completion Shell自动补全安装命令（install、show）
    """
    # 全局选项目前通过 ctx 传递，不需要在此处执行特殊逻辑
    pass


if __name__ == "__main__":
    app()