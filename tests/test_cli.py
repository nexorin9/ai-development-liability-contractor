"""
CLI命令测试
"""

import os
import tempfile
from typer.testing import CliRunner

from src.cli import app

runner = CliRunner()


def test_generate_contract_command():
    """测试 contract generate-contract 命令基本功能"""
    with tempfile.TemporaryDirectory() as tmpdir:
        output_path = os.path.join(tmpdir, "test_contract.docx")

        result = runner.invoke(app, [
            "contract", "generate-contract",
            "--vendor", "测试科技有限公司",
            "--project", "测试项目",
            "--output", output_path,
        ])

        assert result.exit_code == 0
        assert "契约文档已生成" in result.stdout
        assert os.path.exists(output_path)


def test_generate_contract_dry_run():
    """测试 contract generate-contract --dry-run 模式"""
    with tempfile.TemporaryDirectory() as tmpdir:
        output_path = os.path.join(tmpdir, "dry_run_contract.docx")

        result = runner.invoke(app, [
            "contract", "generate-contract",
            "--vendor", "测试公司",
            "--output", output_path,
            "--dry-run",
        ])

        assert result.exit_code == 0
        assert "dry-run" in result.stdout or "模拟" in result.stdout
        assert os.path.exists(output_path)


def test_init_provenance_command():
    """测试 provenance init 命令"""
    with tempfile.TemporaryDirectory() as tmpdir:
        output_path = os.path.join(tmpdir, "provenance_template.json")

        result = runner.invoke(app, [
            "provenance", "init",
            "--output", output_path,
        ])

        assert result.exit_code == 0
        assert "溯源模板已生成" in result.stdout
        assert os.path.exists(output_path)


def test_init_provenance_with_example():
    """测试 provenance init --with-example 命令"""
    with tempfile.TemporaryDirectory() as tmpdir:
        output_path = os.path.join(tmpdir, "provenance_example.json")

        result = runner.invoke(app, [
            "provenance", "init",
            "--output", output_path,
            "--with-example",
        ])

        assert result.exit_code == 0
        assert os.path.exists(output_path)

        import json
        with open(output_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
            assert data["model_name"] == "GPT-4"
            assert data["developer_signoff"] == "张三"


def test_validate_provenance_valid():
    """测试 provenance validate 验证通过"""
    with tempfile.TemporaryDirectory() as tmpdir:
        provenance_file = os.path.join(tmpdir, "valid_provenance.json")

        import json
        valid_data = {
            "model_name": "GPT-4",
            "version": "2024.01.0",
            "generated_at": "2024-01-15T10:30:00Z",
            "developer_signoff": "张三",
            "audit_status": "pending",
            "files_changed": ["src/auth.py"],
        }
        with open(provenance_file, 'w', encoding='utf-8') as f:
            json.dump(valid_data, f, ensure_ascii=False, indent=2)

        result = runner.invoke(app, [
            "provenance", "validate",
            "--file", provenance_file,
        ])

        assert result.exit_code == 0
        assert "验证通过" in result.stdout


def test_validate_provenance_invalid():
    """测试 provenance validate 验证失败"""
    with tempfile.TemporaryDirectory() as tmpdir:
        provenance_file = os.path.join(tmpdir, "invalid_provenance.json")

        import json
        invalid_data = {
            "model_name": "GPT-4",
            #缺少必填字段
            "audit_status": "invalid_status",
        }
        with open(provenance_file, 'w', encoding='utf-8') as f:
            json.dump(invalid_data, f, ensure_ascii=False, indent=2)

        result = runner.invoke(app, [
            "provenance", "validate",
            "--file", provenance_file,
        ])

        assert result.exit_code == 0
        assert "验证失败" in result.stdout
        assert "错误数" in result.stdout


def test_validate_provenance_file_not_found():
    """测试 provenance validate 文件不存在"""
    result = runner.invoke(app, [
        "provenance", "validate",
        "--file", "/nonexistent/file.json",
    ])

    assert result.exit_code == 1
    assert "文件不存在" in result.stdout


def test_list_vendors():
    """测试 vendor list 命令"""
    result = runner.invoke(app, ["vendor", "list"])

    assert result.exit_code == 0
    # 无数据库时显示提示
    assert "尚未登记" in result.stdout or "暂无厂商记录" in result.stdout or "厂商列表" in result.stdout


def test_global_options_help():
    """测试全局选项 --help 显示所有命令组"""
    result = runner.invoke(app, ["--help"])

    assert result.exit_code == 0
    assert "contract" in result.stdout
    assert "provenance" in result.stdout
    assert "vendor" in result.stdout
    assert "completion" in result.stdout
    assert "--config" in result.stdout
    assert "--verbose" in result.stdout


def test_completion_install_bash():
    """测试 completion install --shell bash 命令"""
    result = runner.invoke(app, ["completion", "install", "--shell", "bash"])

    assert result.exit_code == 0
    assert "补全" in result.stdout or "completion" in result.stdout


def test_completion_install_zsh():
    """测试 completion install --shell zsh 命令"""
    result = runner.invoke(app, ["completion", "install", "--shell", "zsh"])

    assert result.exit_code == 0
    assert "补全" in result.stdout or "completion" in result.stdout


def test_completion_install_powershell():
    """测试 completion install --shell powershell 命令"""
    result = runner.invoke(app, ["completion", "install", "--shell", "powershell"])

    assert result.exit_code == 0
    assert "PowerShell" in result.stdout


def test_completion_install_unsupported_shell():
    """测试 completion install 不支持的shell类型"""
    result = runner.invoke(app, ["completion", "install", "--shell", "unsupported"])

    assert result.exit_code == 1
    assert "不支持" in result.stdout or "unsupported" in result.stdout


def test_completion_show_bash():
    """测试 completion show --shell bash 命令"""
    result = runner.invoke(app, ["completion", "show", "--shell", "bash"])

    assert result.exit_code == 0
    assert "Bash" in result.stdout or "bash" in result.stdout


def test_completion_show_zsh():
    """测试 completion show --shell zsh 命令"""
    result = runner.invoke(app, ["completion", "show", "--shell", "zsh"])

    assert result.exit_code == 0
    assert "Zsh" in result.stdout or "zsh" in result.stdout


def test_completion_show_powershell():
    """测试 completion show --shell powershell 命令"""
    result = runner.invoke(app, ["completion", "show", "--shell", "powershell"])

    assert result.exit_code == 0
    assert "PowerShell" in result.stdout


def test_excel_create_registry():
    """测试 excel create-registry 命令"""
    with tempfile.TemporaryDirectory() as tmpdir:
        output_path = os.path.join(tmpdir, "registry.xlsx")

        result = runner.invoke(app, [
            "excel", "create-registry",
            "--vendors", "某科技公司,某信息公司",
            "--output", output_path,
        ])

        assert result.exit_code == 0
        assert "登记表已生成" in result.stdout or "registry" in result.stdout
        assert os.path.exists(output_path)


def test_excel_create_registry_empty():
    """测试 excel create-registry 不带供应商参数"""
    with tempfile.TemporaryDirectory() as tmpdir:
        output_path = os.path.join(tmpdir, "registry_empty.xlsx")

        result = runner.invoke(app, [
            "excel", "create-registry",
            "--output", output_path,
        ])

        assert result.exit_code == 0
        assert os.path.exists(output_path)


def test_excel_import_vendors_csv():
    """测试 excel import-vendors 从CSV导入"""
    with tempfile.TemporaryDirectory() as tmpdir:
        csv_path = os.path.join(tmpdir, "vendors.csv")

        # 写入测试CSV
        import csv
        with open(csv_path, "w", encoding="utf-8", newline="") as f:
            writer = csv.writer(f)
            writer.writerow(["供应商名称", "项目", "AI工具", "模型版本", "登记日期", "备注"])
            writer.writerow(["测试科技公司", "HIS项目", "GPT-4", "2024-01", "2024-06-01", "测试"])
            writer.writerow(["另一家公司", "EMR项目", "Claude-3", "2024-02", "2024-06-02", ""])

        result = runner.invoke(app, [
            "excel", "import-vendors",
            "--input", csv_path,
        ])

        assert result.exit_code == 0
        assert "导入完成" in result.stdout
        assert "成功" in result.stdout


def test_excel_import_vendors_file_not_found():
    """测试 excel import-vendors 文件不存在"""
    result = runner.invoke(app, [
        "excel", "import-vendors",
        "--input", "/nonexistent/vendors.csv",
    ])

    assert result.exit_code == 1
    assert "文件不存在" in result.stdout


def test_excel_export_report_no_db():
    """测试 excel export-report 数据库不存在"""
    result = runner.invoke(app, [
        "excel", "export-report",
        "--output", "/tmp/report.xlsx",
        "--db", "/nonexistent/provenance.db",
    ])

    assert result.exit_code == 1
    assert "不存在" in result.stdout or "数据库" in result.stdout


def test_excel_global_help():
    """测试 excel 命令组在全局帮助中显示"""
    result = runner.invoke(app, ["--help"])

    assert result.exit_code == 0
    assert "excel" in result.stdout


def test_generate_contract_verbose():
    """测试 contract generate-contract --verbose 模式"""
    with tempfile.TemporaryDirectory() as tmpdir:
        output_path = os.path.join(tmpdir, "verbose_contract.docx")

        result = runner.invoke(app, [
            "contract", "generate-contract",
            "--vendor", "测试科技公司",
            "--project", "测试项目",
            "--output", output_path,
            "--verbose",
        ])

        assert result.exit_code == 0
        assert "厂商:" in result.stdout
        assert "项目:" in result.stdout
        assert "输出:" in result.stdout


def test_validate_provenance_dry_run():
    """测试 provenance validate --dry-run 模式"""
    result = runner.invoke(app, [
        "provenance", "validate",
        "--dry-run",
    ])

    assert result.exit_code == 0
    # dry-run 模式使用样例数据验证
    assert "dry-run" in result.stdout or "样例" in result.stdout or "验证" in result.stdout


def test_validate_provenance_with_output():
    """测试 provenance validate --output 保存验证报告"""
    with tempfile.TemporaryDirectory() as tmpdir:
        provenance_file = os.path.join(tmpdir, "provenance.json")
        output_report = os.path.join(tmpdir, "report.json")

        import json
        valid_data = {
            "model_name": "GPT-4",
            "version": "2024.01.0",
            "generated_at": "2024-01-15T10:30:00Z",
            "developer_signoff": "张三",
            "audit_status": "pending",
            "files_changed": ["src/auth.py"],
        }
        with open(provenance_file, 'w', encoding='utf-8') as f:
            json.dump(valid_data, f, ensure_ascii=False, indent=2)

        result = runner.invoke(app, [
            "provenance", "validate",
            "--file", provenance_file,
            "--output", output_report,
        ])

        assert result.exit_code == 0
        assert "验证报告已保存" in result.stdout
        assert os.path.exists(output_report)


def test_validate_provenance_verbose_with_errors():
    """测试 provenance validate --verbose 显示详细错误"""
    with tempfile.TemporaryDirectory() as tmpdir:
        provenance_file = os.path.join(tmpdir, "invalid_provenance.json")

        import json
        invalid_data = {
            "model_name": "GPT-4",
            "version": "2024.01.0",
            "generated_at": "invalid-date",
            "developer_signoff": "张三",
            "audit_status": "invalid_status",
            "files_changed": ["src/auth.py"],
        }
        with open(provenance_file, 'w', encoding='utf-8') as f:
            json.dump(invalid_data, f, ensure_ascii=False, indent=2)

        result = runner.invoke(app, [
            "provenance", "validate",
            "--file", provenance_file,
            "--verbose",
        ])

        assert result.exit_code == 0
        # verbose 模式应该显示详细错误信息
        assert "详细字段级错误" in result.stdout or "错误" in result.stdout


def test_init_provenance_verbose():
    """测试 provenance init --verbose 显示Schema说明"""
    with tempfile.TemporaryDirectory() as tmpdir:
        output_path = os.path.join(tmpdir, "template.json")

        result = runner.invoke(app, [
            "provenance", "init",
            "--output", output_path,
            "--verbose",
        ])

        assert result.exit_code == 0
        # verbose 模式应该显示 Schema 字段说明
        assert "Schema字段说明" in result.stdout or "model_name" in result.stdout


def test_list_vendors_with_db():
    """测试 vendor list 从真实数据库读取厂商列表"""
    import sqlite3
    import shutil

    # 保存原始目录
    original_dir = os.getcwd()

    with tempfile.TemporaryDirectory() as tmpdir:
        # 创建测试数据库（命名为 provenance.db 以便被 CLI 找到）
        db_path = os.path.join(tmpdir, "provenance.db")
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS provenance_records (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                vendor_id TEXT,
                vendor_name TEXT,
                project_id TEXT,
                project_name TEXT,
                model_name TEXT,
                version TEXT,
                generated_at TEXT,
                developer_signoff TEXT,
                audit_status TEXT,
                files_changed TEXT,
                commit_hash TEXT,
                review_status TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        # 插入测试数据
        cursor.execute("""
            INSERT INTO provenance_records
            (vendor_id, vendor_name, project_id, project_name, model_name, version, generated_at, developer_signoff, audit_status, files_changed)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            "V001", "测试科技有限公司", "P001", "HIS升级项目",
            "GPT-4", "2024.01.0", "2024-01-15T10:30:00Z",
            "张三", "pending", '["src/auth.py", "src/role.py"]'
        ))
        conn.commit()
        conn.close()

        # 切换到临时目录以便 CLI 能找到 provenance.db
        os.chdir(tmpdir)

        try:
            result = runner.invoke(app, ["vendor", "list"])

            assert result.exit_code == 0
            assert "测试科技有限公司" in result.stdout
            assert "溯源记录数" in result.stdout
        finally:
            os.chdir(original_dir)


def test_validate_provenance_unknown_fields():
    """测试 provenance validate 检测未知字段（verbose模式）"""
    with tempfile.TemporaryDirectory() as tmpdir:
        provenance_file = os.path.join(tmpdir, "unknown_fields.json")

        import json
        data_with_unknown = {
            "model_name": "GPT-4",
            "version": "2024.01.0",
            "generated_at": "2024-01-15T10:30:00Z",
            "developer_signoff": "张三",
            "audit_status": "pending",
            "files_changed": ["src/auth.py"],
            "unknown_field": "should be warned",
            "another_unknown": 123,
        }
        with open(provenance_file, 'w', encoding='utf-8') as f:
            json.dump(data_with_unknown, f, ensure_ascii=False, indent=2)

        result = runner.invoke(app, [
            "provenance", "validate",
            "--file", provenance_file,
            "--verbose",
        ])

        assert result.exit_code == 0
        # verbose 模式应该检测未知字段
        assert "未知字段" in result.stdout or "unknown_field" in result.stdout


def test_validate_provenance_warnings():
    """测试 provenance validate 显示警告列表"""
    with tempfile.TemporaryDirectory() as tmpdir:
        provenance_file = os.path.join(tmpdir, "warnings_data.json")

        import json
        data_with_warnings = {
            "model_name": "GPT-4",
            "version": "2024.01.0",
            "generated_at": "2024-01-15T10:30:00Z",
            "developer_signoff": "张三",
            "audit_status": "pending",
            "files_changed": [],  # 空文件列表可能产生警告
        }
        with open(provenance_file, 'w', encoding='utf-8') as f:
            json.dump(data_with_warnings, f, ensure_ascii=False, indent=2)

        result = runner.invoke(app, [
            "provenance", "validate",
            "--file", provenance_file,
            "--verbose",
        ])

        # 验证应该通过，但可能有警告
        assert result.exit_code == 0


def test_excel_import_vendors_verbose():
    """测试 excel import-vendors --verbose 显示导入列表"""
    with tempfile.TemporaryDirectory() as tmpdir:
        csv_path = os.path.join(tmpdir, "vendors.csv")

        import csv
        with open(csv_path, "w", encoding="utf-8", newline="") as f:
            writer = csv.writer(f)
            writer.writerow(["供应商名称", "项目", "AI工具", "模型版本", "登记日期", "备注"])
            writer.writerow(["科技公司A", "HIS项目", "GPT-4", "2024-01", "2024-06-01", "测试"])
            writer.writerow(["科技公司B", "EMR项目", "Claude-3", "2024-02", "2024-06-02", ""])
            writer.writerow(["科技公司C", "LIS项目", "Gemini", "2024-03", "2024-06-03", ""])

        result = runner.invoke(app, [
            "excel", "import-vendors",
            "--input", csv_path,
            "--verbose",
        ])

        assert result.exit_code == 0
        assert "导入的供应商列表" in result.stdout


def test_excel_export_report_verbose():
    """测试 excel export-report --verbose 显示报告内容"""
    import sqlite3
    with tempfile.TemporaryDirectory() as tmpdir:
        # 创建测试数据库
        db_path = os.path.join(tmpdir, "test_provenance.db")
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS provenance_records (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                vendor_id TEXT,
                vendor_name TEXT,
                project_id TEXT,
                project_name TEXT,
                model_name TEXT,
                version TEXT,
                generated_at TEXT,
                developer_signoff TEXT,
                audit_status TEXT,
                files_changed TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        cursor.execute("""
            INSERT INTO provenance_records
            (vendor_id, vendor_name, project_id, project_name, model_name, version, generated_at, developer_signoff, audit_status, files_changed)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            "V001", "测试公司", "P001", "项目A",
            "GPT-4", "2024.01.0", "2024-01-15T10:30:00Z",
            "张三", "approved", '["src/auth.py"]'
        ))
        conn.commit()
        conn.close()

        output_path = os.path.join(tmpdir, "report.xlsx")

        result = runner.invoke(app, [
            "excel", "export-report",
            "--output", output_path,
            "--db", db_path,
            "--verbose",
        ])

        assert result.exit_code == 0
        assert "报告内容概览" in result.stdout


def test_excel_import_vendors_unsupported_format():
    """测试 excel import-vendors 不支持的格式"""
    with tempfile.TemporaryDirectory() as tmpdir:
        # 创建一个非 CSV/Excel 的文件
        unsupported_file = os.path.join(tmpdir, "data.txt")
        with open(unsupported_file, 'w', encoding='utf-8') as f:
            f.write("这不是 CSV 或 Excel 文件")

        result = runner.invoke(app, [
            "excel", "import-vendors",
            "--input", unsupported_file,
        ])

        assert result.exit_code == 1
        assert "不支持的文件格式" in result.stdout or ".txt" in result.stdout


def test_list_vendors_empty_db():
    """测试 vendor list 数据库为空"""
    import shutil

    original_dir = os.getcwd()

    with tempfile.TemporaryDirectory() as tmpdir:
        # 创建空的 provenance.db
        db_path = os.path.join(tmpdir, "provenance.db")
        import sqlite3
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS provenance_records (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                vendor_id TEXT,
                vendor_name TEXT,
                project_id TEXT,
                project_name TEXT,
                model_name TEXT,
                version TEXT,
                generated_at TEXT,
                developer_signoff TEXT,
                audit_status TEXT,
                files_changed TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        # 不插入任何数据
        conn.commit()
        conn.close()

        # 切换到临时目录以便 CLI 能找到 provenance.db
        os.chdir(tmpdir)

        try:
            result = runner.invoke(app, ["vendor", "list"])

            assert result.exit_code == 0
            assert "暂无厂商记录" in result.stdout
        finally:
            os.chdir(original_dir)


def test_excel_create_registry_exception():
    """测试 excel create-registry 异常处理"""
    from unittest.mock import patch, MagicMock

    with tempfile.TemporaryDirectory() as tmpdir:
        output_path = os.path.join(tmpdir, "error_registry.xlsx")

        # Mock ExcelVendorRegistry to raise an exception
        with patch('src.cli.ExcelVendorRegistry') as mock_registry:
            mock_instance = MagicMock()
            mock_instance.create_workbook.side_effect = Exception("模拟创建失败")
            mock_registry.return_value = mock_instance

            result = runner.invoke(app, [
                "excel", "create-registry",
                "--vendors", "某科技公司",
                "--output", output_path,
            ])

            assert result.exit_code == 1
            assert "错误" in result.stdout
            assert "模拟创建失败" in result.stdout


def test_generate_contract_exception():
    """测试 contract generate-contract 异常处理"""
    from unittest.mock import patch, MagicMock

    with tempfile.TemporaryDirectory() as tmpdir:
        output_path = os.path.join(tmpdir, "error_contract.docx")

        # Mock ContractGenerator to raise an exception
        with patch('src.cli.ContractGenerator') as mock_generator:
            mock_instance = MagicMock()
            mock_instance.create_document.side_effect = Exception("模拟文档创建失败")
            mock_generator.return_value = mock_instance

            result = runner.invoke(app, [
                "contract", "generate-contract",
                "--vendor", "测试公司",
                "--output", output_path,
            ])

            assert result.exit_code == 1
            assert "错误" in result.stdout
            assert "模拟文档创建失败" in result.stdout


