"""Excel供应商登记表生成器测试"""
import os
import tempfile
from openpyxl import load_workbook

from src.excel_helper import ExcelVendorRegistry


class TestExcelVendorRegistry:
    """ExcelVendorRegistry测试类"""

    def test_create_workbook(self):
        """测试创建Excel工作簿"""
        registry = ExcelVendorRegistry()
        workbook = registry.create_workbook()
        assert workbook is not None
        assert workbook.active is None  # 默认没有活跃工作表，因为我们删除了Sheet

    def test_add_sheet(self):
        """测试添加工作表"""
        registry = ExcelVendorRegistry()
        registry.create_workbook()
        worksheet = registry.add_sheet()
        assert worksheet is not None
        assert worksheet.title == "供应商AI使用登记"

    def test_add_sheet_custom_name(self):
        """测试添加自定义名称的工作表"""
        registry = ExcelVendorRegistry()
        registry.create_workbook()
        worksheet = registry.add_sheet("自定义工作表")
        assert worksheet.title == "自定义工作表"

    def test_set_header_styles(self):
        """测试设置表头样式"""
        registry = ExcelVendorRegistry()
        registry.create_workbook()
        registry.add_sheet()
        registry.set_header_styles()
        # 验证行高已设置
        assert registry.worksheet.row_dimensions[1].height == 30

    def test_add_column_headers(self):
        """测试添加列标题"""
        registry = ExcelVendorRegistry()
        registry.create_workbook()
        registry.add_sheet()
        registry.set_header_styles()
        registry.add_column_headers()

        # 验证列标题
        for col_idx, expected_header in enumerate(ExcelVendorRegistry.COLUMN_HEADERS, start=1):
            cell = registry.worksheet.cell(row=1, column=col_idx)
            assert cell.value == expected_header
            assert cell.font.bold is True
            assert cell.fill.start_color.rgb in ("366092", "00366092")

    def test_column_widths(self):
        """测试列宽设置"""
        registry = ExcelVendorRegistry()
        registry.create_workbook()
        registry.add_sheet()
        registry.add_column_headers()

        # 验证列宽
        expected_widths = {
            "A": 20,
            "B": 25,
            "C": 30,
            "D": 15,
            "E": 15,
            "F": 25,
        }
        for col_letter, expected_width in expected_widths.items():
            assert registry.worksheet.column_dimensions[col_letter].width == expected_width

    def test_full_workflow(self):
        """测试完整工作流程"""
        registry = ExcelVendorRegistry()
        workbook = registry.create_workbook()
        worksheet = registry.add_sheet()
        registry.set_header_styles()
        registry.add_column_headers()

        # 验证工作簿结构
        assert "供应商AI使用登记" in workbook.sheetnames
        assert registry.get_worksheet() == worksheet
        assert registry.get_workbook() == workbook

    def test_sheet_removed_default(self):
        """测试默认Sheet被删除"""
        registry = ExcelVendorRegistry()
        registry.create_workbook()
        # 默认的Sheet应该被删除
        assert "Sheet" not in registry.workbook.sheetnames

    def test_config_loading(self):
        """测试配置加载"""
        config = {"output_dir": "/tmp/test"}
        registry = ExcelVendorRegistry(config=config)
        assert registry.config == config

    def test_multiple_sheets(self):
        """测试添加多个工作表"""
        registry = ExcelVendorRegistry()
        registry.create_workbook()
        ws1 = registry.add_sheet("工作表1")
        ws2 = registry.add_sheet("工作表2")
        assert ws1.title == "工作表1"
        assert ws2.title == "工作表2"
        assert len(registry.workbook.sheetnames) == 2


class TestExcelImportExport:
    """Excel导入导出测试类"""

    def test_import_from_csv(self, tmp_path):
        """测试从CSV导入供应商数据"""
        csv_file = tmp_path / "vendors.csv"
        csv_file.write_text(
            "供应商名称,项目,AI工具,模型版本,登记日期,备注\n"
            "北京科技有限公司,HIS系统升级,ChatGPT-4,1.0.0,2024-01-15,测试供应商\n"
            "上海数据公司,电子病历模块,Claude-3,2.1.0,2024-02-20,生产供应商\n",
            encoding="utf-8"
        )

        registry = ExcelVendorRegistry()
        vendors = registry.import_from_csv(str(csv_file))

        assert len(vendors) == 2
        assert vendors[0]["vendor_name"] == "北京科技有限公司"
        assert vendors[0]["project"] == "HIS系统升级"
        assert vendors[0]["ai_tools"] == "ChatGPT-4"
        assert vendors[1]["vendor_name"] == "上海数据公司"

    def test_import_from_excel(self, tmp_path):
        """测试从Excel导入供应商数据"""
        from openpyxl import Workbook

        excel_file = tmp_path / "vendors.xlsx"
        wb = Workbook()
        ws = wb.active
        ws.title = "供应商AI使用登记"

        # 写入表头
        headers = ["供应商名称", "项目", "AI工具", "模型版本", "登记日期", "备注"]
        for col_idx, header in enumerate(headers, start=1):
            ws.cell(row=1, column=col_idx).value = header

        # 写入数据
        ws.cell(row=2, column=1).value = "测试厂商A"
        ws.cell(row=2, column=2).value = "PACS系统"
        ws.cell(row=2, column=3).value = "GPT-4"
        ws.cell(row=2, column=4).value = "1.0.0"
        ws.cell(row=2, column=5).value = "2024-03-01"
        ws.cell(row=2, column=6).value = "测试"

        ws.cell(row=3, column=1).value = "测试厂商B"
        ws.cell(row=3, column=2).value = "LIS系统"
        ws.cell(row=3, column=3).value = "Claude-2"
        ws.cell(row=3, column=4).value = "2.0.0"
        ws.cell(row=3, column=5).value = "2024-03-15"
        ws.cell(row=3, column=6).value = ""

        wb.save(str(excel_file))

        registry = ExcelVendorRegistry()
        vendors = registry.import_from_excel(str(excel_file))

        assert len(vendors) == 2
        assert vendors[0]["vendor_name"] == "测试厂商A"
        assert vendors[0]["ai_tools"] == "GPT-4"
        assert vendors[1]["vendor_name"] == "测试厂商B"

    def test_export_to_excel(self, tmp_path):
        """测试导出溯源记录到Excel"""
        output_file = tmp_path / "provenance_export.xlsx"

        registry = ExcelVendorRegistry()

        provenance_records = [
            {
                "model_name": "gpt-4",
                "version": "1.0.0",
                "generated_at": "2024-01-15T10:30:00",
                "developer_signoff": "张工",
                "audit_status": "approved",
                "files_changed": ["src/a.py", "src/b.py"],
                "commit_hash": "a1b2c3d",
                "review_status": "internal",
                "description": "测试记录",
                "test_coverage": 85.5
            },
            {
                "model_name": "claude-3",
                "version": "2.0.0",
                "generated_at": "2024-02-20T14:00:00",
                "developer_signoff": "李工",
                "audit_status": "pending",
                "files_changed": ["src/c.py"],
                "commit_hash": "e4f5g6h",
                "review_status": "none",
                "description": "",
                "test_coverage": 70.0
            }
        ]

        registry.export_to_excel(provenance_records, str(output_file))

        assert output_file.exists()

        from openpyxl import load_workbook
        wb = load_workbook(str(output_file))
        ws = wb["溯源记录汇总"]

        # 验证表头
        assert ws.cell(row=1, column=1).value == "模型名称"
        assert ws.cell(row=1, column=5).value == "审核状态"

        # 验证数据行数
        assert ws.max_row == 3  # 1行表头 + 2行数据

        # 验证第一行数据
        assert ws.cell(row=2, column=1).value == "gpt-4"
        assert ws.cell(row=2, column=6).value == 2  # 变更文件数
        assert ws.cell(row=2, column=10).value == 85.5

    def test_validate_excel_data_valid(self):
        """测试数据校验 - 有效数据"""
        registry = ExcelVendorRegistry()
        vendors = [
            {"vendor_name": "厂商A", "project": "项目A", "ai_tools": "GPT-4"},
            {"vendor_name": "厂商B", "project": "项目B", "ai_tools": "Claude"},
        ]

        is_valid, errors = registry.validate_excel_data(vendors)
        assert is_valid is True
        assert len(errors) == 0

    def test_validate_excel_data_invalid(self):
        """测试数据校验 - 无效数据"""
        registry = ExcelVendorRegistry()
        vendors = [
            {"vendor_name": "", "project": "项目A", "ai_tools": "GPT-4"},
            {"vendor_name": "厂商B", "project": "", "ai_tools": ""},
        ]

        is_valid, errors = registry.validate_excel_data(vendors)
        assert is_valid is False
        assert len(errors) == 3  # 3个必填字段缺失

    def test_add_data_validation(self):
        """测试添加下拉数据验证"""
        registry = ExcelVendorRegistry()
        registry.create_workbook()
        registry.add_sheet()
        registry.set_header_styles()
        registry.add_column_headers()

        # 添加数据验证
        registry.add_data_validation()

        # 验证数据验证已添加
        assert len(registry.worksheet.data_validations.dataValidation) > 0


class TestBatchTemplateGeneration:
    """批量模板生成测试类"""

    def test_generate_template_for_vendor(self, tmp_path):
        """测试单个供应商模板生成"""
        registry = ExcelVendorRegistry()

        vendor = {
            "vendor_name": "测试科技有限公司",
            "project": "HIS系统升级",
            "ai_tools": "GPT-4, Claude-3",
            "model_version": "v2.1.0",
            "register_date": "2024-06-01",
            "remarks": "正式供应商"
        }

        output_file = tmp_path / "test_vendor_template.xlsx"
        registry.generate_template_for_vendor(vendor, str(output_file))

        assert output_file.exists()

        from openpyxl import load_workbook
        wb = load_workbook(str(output_file))
        ws = wb["供应商AI使用登记"]

        # 验证表头
        assert ws.cell(row=1, column=1).value == "供应商名称"
        assert ws.cell(row=1, column=3).value == "AI工具"

        # 验证数据
        assert ws.cell(row=2, column=1).value == "测试科技有限公司"
        assert ws.cell(row=2, column=2).value == "HIS系统升级"
        assert ws.cell(row=2, column=3).value == "GPT-4, Claude-3"
        assert ws.cell(row=2, column=4).value == "v2.1.0"

        # 验证数据验证已添加
        assert len(ws.data_validations.dataValidation) > 0

    def test_batch_generate_templates(self, tmp_path):
        """测试批量生成多个供应商Excel模板"""
        registry = ExcelVendorRegistry()

        vendors = [
            {
                "vendor_name": "厂商A",
                "project": "项目A",
                "ai_tools": "GPT-4",
                "model_version": "v1.0.0",
                "register_date": "2024-01-15",
                "remarks": ""
            },
            {
                "vendor_name": "厂商B",
                "project": "项目B",
                "ai_tools": "Claude-2",
                "model_version": "v2.0.0",
                "register_date": "2024-02-20",
                "remarks": ""
            },
            {
                "vendor_name": "厂商C",
                "project": "项目C",
                "ai_tools": "Gemini-Pro",
                "model_version": "beta",
                "register_date": "2024-03-10",
                "remarks": "测试阶段"
            }
        ]

        output_dir = str(tmp_path)
        output_files = registry.batch_generate_templates(vendors, output_dir)

        assert len(output_files) == 3
        for file_path in output_files:
            assert os.path.exists(file_path)

    def test_add_conditional_formatting(self, tmp_path):
        """测试添加条件格式化"""
        registry = ExcelVendorRegistry()
        registry.create_workbook()
        registry.add_sheet()
        registry.set_header_styles()
        registry.add_column_headers()

        # 添加条件格式化
        registry.add_conditional_formatting()

        # 验证条件格式化规则已添加
        assert len(registry.worksheet.conditional_formatting._cf_rules) > 0

    def test_add_summary_sheet(self):
        """测试添加汇总工作表"""
        registry = ExcelVendorRegistry()
        registry.create_workbook()
        registry.add_sheet()
        registry.set_header_styles()
        registry.add_column_headers()

        vendors = [
            {"vendor_name": "厂商A", "project": "项目A", "ai_tools": "GPT-4"},
            {"vendor_name": "厂商A", "project": "项目B", "ai_tools": "Claude-2"},
            {"vendor_name": "厂商B", "project": "项目C", "ai_tools": "Gemini"},
            {"vendor_name": "厂商B", "project": "项目D", "ai_tools": "PaLM"},
            {"vendor_name": "厂商B", "project": "项目E", "ai_tools": ""},
        ]

        registry.add_summary_sheet(vendors)

        # 验证汇总工作表已创建
        assert "汇总统计" in registry.workbook.sheetnames

        summary_ws = registry.workbook["汇总统计"]

        # 验证表头
        assert summary_ws.cell(row=1, column=1).value == "供应商名称"
        assert summary_ws.cell(row=1, column=2).value == "项目数量"
        assert summary_ws.cell(row=1, column=3).value == "AI工具数量"
        assert summary_ws.cell(row=1, column=4).value == "状态"

        # 验证数据行数（2个供应商 + 1个合计行）
        # 厂商A: 2个项目, 2个AI工具
        # 厂商B: 3个项目, 2个AI工具 (第5个没有ai_tools)
        assert summary_ws.cell(row=2, column=1).value in ["厂商A", "厂商B"]
        assert summary_ws.cell(row=4, column=1).value == "合计"
        assert summary_ws.cell(row=4, column=2).value == 5  # 总项目数
        assert summary_ws.cell(row=4, column=3).value == 4  # 总AI工具数 (第5个为空)
        assert summary_ws.cell(row=4, column=4).value == "共2家供应商"