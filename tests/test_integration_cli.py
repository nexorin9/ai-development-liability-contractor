"""
CLI集成测试
测试CLI完整流程：契约生成 -> 溯源初始化 -> 溯源验证
"""

import os
import sys
import tempfile
import pytest
import json

# 确保src模块在路径中
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from typer.testing import CliRunner
from src.cli import app

runner = CliRunner()


class TestCLIFullWorkflow:
    """CLI完整工作流集成测试"""

    def test_generate_then_validate_workflow(self):
        """
        测试完整流程：生成契约 -> 初始化溯源模板 -> 验证溯源文件
        """
        with tempfile.TemporaryDirectory() as tmpdir:
            # Step 1: 生成契约
            contract_path = os.path.join(tmpdir, "contract.docx")
            result_generate = runner.invoke(app, [
                "contract", "generate-contract",
                "--vendor", "测试科技有限公司",
                "--project", "HIS系统升级项目",
                "--output", contract_path,
            ])

            assert result_generate.exit_code == 0, f"契约生成失败: {result_generate.stdout}"
            assert os.path.exists(contract_path), "契约文件未生成"
            assert "契约文档已生成" in result_generate.stdout

            # Step 2: 初始化溯源模板（空白）
            provenance_template_path = os.path.join(tmpdir, "provenance_template.json")
            result_init = runner.invoke(app, [
                "provenance", "init",
                "--output", provenance_template_path,
            ])

            assert result_init.exit_code == 0, f"溯源初始化失败: {result_init.stdout}"
            assert os.path.exists(provenance_template_path), "溯源模板未生成"

            # Step 3: 填充溯源数据并验证
            provenance_data = {
                "model_name": "GPT-4",
                "version": "2024.01.0",
                "generated_at": "2024-06-01T10:30:00Z",
                "developer_signoff": "李四",
                "audit_status": "pending",
                "files_changed": ["src/his_auth.py", "src/his_order.py"],
            }

            with open(provenance_template_path, 'r', encoding='utf-8') as f:
                template = json.load(f)
            template.update(provenance_data)

            with open(provenance_template_path, 'w', encoding='utf-8') as f:
                json.dump(template, f, ensure_ascii=False, indent=2)

            # Step 4: 验证溯源文件
            result_validate = runner.invoke(app, [
                "provenance", "validate",
                "--file", provenance_template_path,
            ])

            assert result_validate.exit_code == 0, f"溯源验证失败: {result_validate.stdout}"
            assert "验证通过" in result_validate.stdout

    def test_generate_contract_dry_run_then_validate(self):
        """
        测试 --dry-run 模式的完整流程
        """
        with tempfile.TemporaryDirectory() as tmpdir:
            # Step 1: 使用 dry-run 模式生成契约
            contract_path = os.path.join(tmpdir, "dry_run_contract.docx")
            result_generate = runner.invoke(app, [
                "contract", "generate-contract",
                "--vendor", "模拟测试公司",
                "--output", contract_path,
                "--dry-run",
            ])

            assert result_generate.exit_code == 0, f"契约生成失败: {result_generate.stdout}"
            assert os.path.exists(contract_path), "契约文件未生成"

            # Step 2: 使用 --with-example 生成溯源模板
            provenance_example_path = os.path.join(tmpdir, "provenance_example.json")
            result_init = runner.invoke(app, [
                "provenance", "init",
                "--output", provenance_example_path,
                "--with-example",
            ])

            assert result_init.exit_code == 0, f"溯源初始化失败: {result_init.stdout}"

            # Step 3: 验证溯源文件
            result_validate = runner.invoke(app, [
                "provenance", "validate",
                "--file", provenance_example_path,
            ])

            assert result_validate.exit_code == 0, f"溯源验证失败: {result_validate.stdout}"

    def test_batch_vendor_workflow(self):
        """
        测试批量厂商处理工作流
        """
        with tempfile.TemporaryDirectory() as tmpdir:
            # 创建CSV厂商列表
            csv_path = os.path.join(tmpdir, "vendors.csv")
            import csv
            with open(csv_path, 'w', encoding='utf-8', newline='') as f:
                writer = csv.writer(f)
                writer.writerow(["vendor_name", "project", "ai_tools"])
                writer.writerow(["科技公司A", "HIS升级", "GPT-4,Claude-3"])
                writer.writerow(["科技公司B", "EMR实施", "Gemini-Pro"])
                writer.writerow(["科技公司C", "LIS对接", "GPT-4"])

            # Step 1: 为每个厂商生成契约
            for vendor_name in ["科技公司A", "科技公司B", "科技公司C"]:
                contract_path = os.path.join(tmpdir, f"contract_{vendor_name}.docx")
                result = runner.invoke(app, [
                    "contract", "generate-contract",
                    "--vendor", vendor_name,
                    "--project", "信息科项目",
                    "--output", contract_path,
                ])
                assert result.exit_code == 0, f"厂商{vendor_name}契约生成失败"
                assert os.path.exists(contract_path)

            # Step 2: 为每个厂商生成溯源模板
            for vendor_name in ["科技公司A", "科技公司B", "科技公司C"]:
                provenance_path = os.path.join(tmpdir, f"provenance_{vendor_name}.json")
                result = runner.invoke(app, [
                    "provenance", "init",
                    "--output", provenance_path,
                ])
                assert result.exit_code == 0, f"厂商{vendor_name}溯源初始化失败"
                assert os.path.exists(provenance_path)

    def test_validate_provenance_with_output_report(self):
        """
        测试验证后生成报告的完整流程
        """
        with tempfile.TemporaryDirectory() as tmpdir:
            # 创建有效的溯源文件
            provenance_path = os.path.join(tmpdir, "valid_provenance.json")
            valid_data = {
                "model_name": "Claude-3",
                "version": "2024.02.0",
                "generated_at": "2024-06-01T15:00:00Z",
                "developer_signoff": "王五",
                "audit_status": "approved",
                "files_changed": ["src/clinic.py", "src/patient.py", "src/billing.py"],
            }

            with open(provenance_path, 'w', encoding='utf-8') as f:
                json.dump(valid_data, f, ensure_ascii=False, indent=2)

            # 验证并输出报告
            output_report = os.path.join(tmpdir, "validation_report.json")
            result = runner.invoke(app, [
                "provenance", "validate",
                "--file", provenance_path,
                "--output", output_report,
            ])

            assert result.exit_code == 0
            assert "验证通过" in result.stdout
            assert os.path.exists(output_report)

            # 验证报告内容
            with open(output_report, 'r', encoding='utf-8') as f:
                report = json.load(f)
                assert report["is_valid"] is True
                assert len(report["errors"]) == 0

    def test_vendor_list_with_provenance_records(self):
        """
        测试厂商列表在有溯源记录时的显示
        """
        import sqlite3

        with tempfile.TemporaryDirectory() as tmpdir:
            # 创建数据库并插入测试数据
            db_path = os.path.join(tmpdir, "provenance.db")
            conn = sqlite3.connect(db_path)
            cursor = conn.cursor()

            # 创建表结构（与 ProvenanceStore 一致）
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
                "V001", "华新科技有限公司", "P001", "HIS系统升级",
                "GPT-4", "2024.01.0", "2024-06-01T10:00:00Z",
                "张三", "approved", '["src/auth.py", "src/order.py"]'
            ))

            cursor.execute("""
                INSERT INTO provenance_records
                (vendor_id, vendor_name, project_id, project_name, model_name, version, generated_at, developer_signoff, audit_status, files_changed)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                "V002", "中科软信息公司", "P002", "EMR实施",
                "Claude-3", "2024.02.0", "2024-06-02T11:00:00Z",
                "李四", "pending", '["src/emr.py"]'
            ))

            conn.commit()
            conn.close()

            # 切换到临时目录以便 CLI 能找到 provenance.db
            original_dir = os.getcwd()
            os.chdir(tmpdir)

            try:
                result = runner.invoke(app, ["vendor", "list"])

                assert result.exit_code == 0
                assert "华新科技有限公司" in result.stdout
                assert "中科软信息公司" in result.stdout
                assert "溯源记录数" in result.stdout
            finally:
                os.chdir(original_dir)


class TestCLIErrorRecovery:
    """CLI错误恢复测试"""

    def test_invalid_provenance_then_valid(self):
        """
        测试无效溯源文件后的恢复：先验证失败，再修复后成功
        """
        with tempfile.TemporaryDirectory() as tmpdir:
            # Step 1: 创建无效的溯源文件
            invalid_provenance_path = os.path.join(tmpdir, "invalid_provenance.json")
            invalid_data = {
                "model_name": "",  # 必填字段为空
                "audit_status": "invalid_status",  # 非法枚举值
            }

            with open(invalid_provenance_path, 'w', encoding='utf-8') as f:
                json.dump(invalid_data, f, ensure_ascii=False, indent=2)

            # 验证失败
            result_invalid = runner.invoke(app, [
                "provenance", "validate",
                "--file", invalid_provenance_path,
            ])

            assert result_invalid.exit_code == 0  # CLI不因验证失败而退出码非0
            assert "验证失败" in result_invalid.stdout

            # Step 2: 修复溯源文件
            valid_data = {
                "model_name": "GPT-4",
                "version": "2024.01.0",
                "generated_at": "2024-06-01T10:30:00Z",
                "developer_signoff": "赵六",
                "audit_status": "pending",
                "files_changed": ["src/main.py"],
            }

            with open(invalid_provenance_path, 'w', encoding='utf-8') as f:
                json.dump(valid_data, f, ensure_ascii=False, indent=2)

            # 验证成功
            result_valid = runner.invoke(app, [
                "provenance", "validate",
                "--file", invalid_provenance_path,
            ])

            assert result_valid.exit_code == 0
            assert "验证通过" in result_valid.stdout

    def test_missing_file_then_exists(self):
        """
        测试文件不存在错误后的恢复
        """
        with tempfile.TemporaryDirectory() as tmpdir:
            nonexistent_path = os.path.join(tmpdir, "nonexistent.json")

            # 文件不存在时应该报错
            result = runner.invoke(app, [
                "provenance", "validate",
                "--file", nonexistent_path,
            ])

            assert result.exit_code == 1
            assert "文件不存在" in result.stdout

            # 创建文件后再验证
            valid_data = {
                "model_name": "GPT-4",
                "version": "2024.01.0",
                "generated_at": "2024-06-01T10:30:00Z",
                "developer_signoff": "赵六",
                "audit_status": "pending",
                "files_changed": ["src/main.py"],
            }

            with open(nonexistent_path, 'w', encoding='utf-8') as f:
                json.dump(valid_data, f, ensure_ascii=False, indent=2)

            result2 = runner.invoke(app, [
                "provenance", "validate",
                "--file", nonexistent_path,
            ])

            assert result2.exit_code == 0
            assert "验证通过" in result2.stdout


if __name__ == "__main__":
    pytest.main([__file__, "-v"])