"""
Excel供应商AI使用登记表生成器
使用openpyxl生成供应商AI使用登记Excel文件
"""

from typing import Any, Dict, List, Optional

from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.worksheet.worksheet import Worksheet


class ExcelVendorRegistry:
    """Excel供应商AI使用登记表生成器"""

    # 列标题
    COLUMN_HEADERS = [
        "供应商名称",
        "项目",
        "AI工具",
        "模型版本",
        "登记日期",
        "备注"
    ]

    # 表头样式
    HEADER_FONT = Font(name="微软雅黑", bold=True, size=11, color="FFFFFF")
    HEADER_FILL = PatternFill(start_color="366092", end_color="366092", fill_type="solid")
    HEADER_ALIGNMENT = Alignment(horizontal="center", vertical="center", wrap_text=True)

    # 数据样式
    DATA_FONT = Font(name="微软雅黑", size=10)
    DATA_ALIGNMENT = Alignment(horizontal="left", vertical="center")

    # 边框样式
    THIN_BORDER = Border(
        left=Side(style="thin"),
        right=Side(style="thin"),
        top=Side(style="thin"),
        bottom=Side(style="thin")
    )

    def __init__(self, config: Optional[Dict[str, Any]] = None):
        """
        初始化Excel供应商登记表生成器

        Args:
            config: 配置字典，包含output_dir等
        """
        self.config = config or {}
        self.workbook: Optional[Workbook] = None
        self.worksheet: Optional[Worksheet] = None

    def create_workbook(self) -> Workbook:
        """
        创建Excel工作簿

        Returns:
            Workbook对象
        """
        self.workbook = Workbook()
        # 默认创建时会有一个Sheet，删除它
        if "Sheet" in self.workbook.sheetnames:
            self.workbook.remove(self.workbook["Sheet"])
        return self.workbook

    def add_sheet(self, sheet_name: Optional[str] = None) -> Worksheet:
        """
        添加「供应商AI使用登记」工作表

        Args:
            sheet_name: 工作表名称，默认使用"供应商AI使用登记"

        Returns:
            Worksheet对象
        """
        if self.workbook is None:
            raise RuntimeError("Workbook not created. Call create_workbook() first.")

        name = sheet_name or "供应商AI使用登记"
        self.worksheet = self.workbook.create_sheet(title=name)
        return self.worksheet

    def set_header_styles(self) -> None:
        """定义表头样式（加粗、背景色）"""
        if self.worksheet is None:
            raise RuntimeError("Worksheet not created. Call add_sheet() first.")

        # 设置表头行高
        self.worksheet.row_dimensions[1].height = 30

    def add_column_headers(self) -> None:
        """添加列标题（供应商名称、项目、AI工具、模型版本、登记日期、备注）"""
        if self.worksheet is None:
            raise RuntimeError("Worksheet not created. Call add_sheet() first.")

        for col_idx, header in enumerate(self.COLUMN_HEADERS, start=1):
            cell = self.worksheet.cell(row=1, column=col_idx)
            cell.value = header
            cell.font = self.HEADER_FONT
            cell.fill = self.HEADER_FILL
            cell.alignment = self.HEADER_ALIGNMENT
            cell.border = self.THIN_BORDER

        # 设置列宽
        column_widths = {
            "A": 20,  # 供应商名称
            "B": 25,  # 项目
            "C": 30,  # AI工具
            "D": 15,  # 模型版本
            "E": 15,  # 登记日期
            "F": 25,  # 备注
        }
        for col_letter, width in column_widths.items():
            self.worksheet.column_dimensions[col_letter].width = width

    def get_worksheet(self) -> Worksheet:
        """获取当前工作表"""
        if self.worksheet is None:
            raise RuntimeError("Worksheet not created. Call add_sheet() first.")
        return self.worksheet

    def get_workbook(self) -> Workbook:
        """获取当前工作簿"""
        if self.workbook is None:
            raise RuntimeError("Workbook not created. Call create_workbook() first.")
        return self.workbook

    def import_from_csv(self, csv_path: str) -> list[dict[str, Any]]:
        """从CSV导入供应商数据到工作表

        CSV格式：供应商名称,项目,AI工具,模型版本,登记日期,备注

        Args:
            csv_path: CSV文件路径

        Returns:
            导入的供应商数据列表
        """
        import csv

        vendors = []
        with open(csv_path, "r", encoding="utf-8", newline="") as f:
            reader = csv.DictReader(f)
            for row in reader:
                vendor = {
                    "vendor_name": row.get("供应商名称", "").strip(),
                    "project": row.get("项目", "").strip(),
                    "ai_tools": row.get("AI工具", "").strip(),
                    "model_version": row.get("模型版本", "").strip(),
                    "register_date": row.get("登记日期", "").strip(),
                    "remarks": row.get("备注", "").strip(),
                }
                vendors.append(vendor)
        return vendors

    def import_from_excel(self, excel_path: str, sheet_name: str | None = None) -> list[dict[str, Any]]:
        """从已有Excel文件导入供应商数据

        Args:
            excel_path: Excel文件路径
            sheet_name: 工作表名称，默认使用"供应商AI使用登记"

        Returns:
            导入的供应商数据列表
        """
        from openpyxl import load_workbook

        wb = load_workbook(excel_path, data_only=True)
        ws = wb[sheet_name] if sheet_name else wb.active

        vendors = []
        # 跳过表头，从第2行开始读取
        for row_idx, row in enumerate(ws.iter_rows(min_row=2, values_only=True), start=2):
            # 检查是否为空行
            if not any(cell is not None for cell in row):
                continue

            vendor = {
                "vendor_name": str(row[0]) if row[0] is not None else "",
                "project": str(row[1]) if row[1] is not None else "",
                "ai_tools": str(row[2]) if row[2] is not None else "",
                "model_version": str(row[3]) if row[3] is not None else "",
                "register_date": str(row[4]) if row[4] is not None else "",
                "remarks": str(row[5]) if row[5] is not None else "",
            }
            vendors.append(vendor)
        return vendors

    def export_to_excel(
        self,
        provenance_records: list[dict[str, Any]],
        output_path: str
    ) -> None:
        """将溯源记录导出为格式化Excel

        Args:
            provenance_records: 溯源记录列表（来自ProvenanceStore）
            output_path: 输出Excel文件路径
        """
        from openpyxl import Workbook
        from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
        from openpyxl.utils import get_column_letter

        wb = Workbook()
        # 删除默认Sheet
        if "Sheet" in wb.sheetnames:
            wb.remove(wb["Sheet"])

        # 创建主表
        ws = wb.create_sheet(title="溯源记录汇总")

        # 表头
        headers = [
            "模型名称",
            "版本",
            "生成时间",
            "开发者签署",
            "审核状态",
            "变更文件数",
            "Commit Hash",
            "审查状态",
            "描述",
            "测试覆盖率"
        ]

        header_font = Font(name="微软雅黑", bold=True, size=11, color="FFFFFF")
        header_fill = PatternFill(start_color="366092", end_color="366092", fill_type="solid")
        header_alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        thin_border = Border(
            left=Side(style="thin"),
            right=Side(style="thin"),
            top=Side(style="thin"),
            bottom=Side(style="thin")
        )

        for col_idx, header in enumerate(headers, start=1):
            cell = ws.cell(row=1, column=col_idx)
            cell.value = header
            cell.font = header_font
            cell.fill = header_fill
            cell.alignment = header_alignment
            cell.border = thin_border

        # 填充数据
        data_font = Font(name="微软雅黑", size=10)
        data_alignment = Alignment(horizontal="left", vertical="center")

        for row_idx, record in enumerate(provenance_records, start=2):
            files_changed = record.get("files_changed", [])
            if isinstance(files_changed, str):
                import json
                try:
                    files_changed = json.loads(files_changed)
                except json.JSONDecodeError:
                    files_changed = []

            ws.cell(row=row_idx, column=1).value = record.get("model_name", "")
            ws.cell(row=row_idx, column=2).value = record.get("version", "")
            ws.cell(row=row_idx, column=3).value = record.get("generated_at", "")
            ws.cell(row=row_idx, column=4).value = record.get("developer_signoff", "")
            ws.cell(row=row_idx, column=5).value = record.get("audit_status", "")
            ws.cell(row=row_idx, column=6).value = len(files_changed)
            ws.cell(row=row_idx, column=7).value = record.get("commit_hash", "")
            ws.cell(row=row_idx, column=8).value = record.get("review_status", "")
            ws.cell(row=row_idx, column=9).value = record.get("description", "")
            ws.cell(row=row_idx, column=10).value = record.get("test_coverage", "")

            for col_idx in range(1, 11):
                cell = ws.cell(row=row_idx, column=col_idx)
                cell.font = data_font
                cell.alignment = data_alignment
                cell.border = thin_border

        # 设置列宽
        column_widths = {
            "A": 20,  # 模型名称
            "B": 12,  # 版本
            "C": 22,  # 生成时间
            "D": 15,  # 开发者签署
            "E": 12,  # 审核状态
            "F": 12,  # 变更文件数
            "G": 15,  # Commit Hash
            "H": 12,  # 审查状态
            "H": 30,  # 描述
            "J": 12,  # 测试覆盖率
        }
        for col_letter, width in column_widths.items():
            ws.column_dimensions[col_letter].width = width

        # 设置行高
        ws.row_dimensions[1].height = 30

        wb.save(output_path)

    def validate_excel_data(self, vendors: list[dict[str, Any]]) -> tuple[bool, list[str]]:
        """校验导入数据的字段完整性

        Args:
            vendors: 供应商数据列表

        Returns:
            (是否通过验证, 错误信息列表)
        """
        errors = []

        required_fields = ["vendor_name", "project", "ai_tools"]

        for idx, vendor in enumerate(vendors, start=1):
            for field in required_fields:
                if not vendor.get(field):
                    errors.append(f"第{idx}行: 必填字段 '{field}' 为空")

        return len(errors) == 0, errors

    def add_data_validation(self) -> None:
        """在Excel中添加下拉列表等数据验证

        在审核状态下拉列表（E列）和审查状态下拉列表（G列）添加数据验证
        """
        from openpyxl.worksheet.datavalidation import DataValidation

        if self.worksheet is None:
            raise RuntimeError("Worksheet not created. Call add_sheet() first.")

        # 审核状态下拉列表（第5列，E列）
        audit_dv = DataValidation(
            type="list",
            formula1='"pending,approved,rejected"',
            allow_blank=True,
            showErrorMessage=True,
            errorTitle="无效的值",
            error="请从下拉列表中选择审核状态"
        )
        audit_dv.add("E2:E1000")
        self.worksheet.add_data_validation(audit_dv)

        # 审查状态下拉列表（如果有第8列或更多列的话，根据实际情况添加）
        # 当前模板只有6列，这个功能为扩展预留

    def batch_generate_templates(
        self,
        vendors: list[dict[str, Any]],
        output_dir: str
    ) -> list[str]:
        """批量生成多个供应商Excel模板

        Args:
            vendors: 供应商数据列表
            output_dir: 输出目录路径

        Returns:
            生成的Excel文件路径列表
        """
        import os

        output_files = []
        for vendor in vendors:
            vendor_name = vendor.get("vendor_name", "unknown_vendor")
            output_path = os.path.join(
                output_dir,
                f"registry_{vendor_name}_{vendor.get('register_date', 'undated').replace('-', '')}.xlsx"
            )
            self.generate_template_for_vendor(vendor, output_path)
            output_files.append(output_path)

        return output_files

    def generate_template_for_vendor(
        self,
        vendor: dict[str, Any],
        output_path: str
    ) -> None:
        """单个供应商模板生成

        Args:
            vendor: 供应商数据字典
            output_path: 输出Excel文件路径
        """
        from openpyxl import Workbook
        from openpyxl.styles import Font, PatternFill, Alignment, Border, Side

        wb = Workbook()
        if "Sheet" in wb.sheetnames:
            wb.remove(wb["Sheet"])

        ws = wb.create_sheet(title="供应商AI使用登记")

        # 表头样式
        header_font = Font(name="微软雅黑", bold=True, size=11, color="FFFFFF")
        header_fill = PatternFill(start_color="366092", end_color="366092", fill_type="solid")
        header_alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        thin_border = Border(
            left=Side(style="thin"),
            right=Side(style="thin"),
            top=Side(style="thin"),
            bottom=Side(style="thin")
        )

        # 列标题
        headers = [
            "供应商名称",
            "项目",
            "AI工具",
            "模型版本",
            "登记日期",
            "备注"
        ]

        for col_idx, header in enumerate(headers, start=1):
            cell = ws.cell(row=1, column=col_idx)
            cell.value = header
            cell.font = header_font
            cell.fill = header_fill
            cell.alignment = header_alignment
            cell.border = thin_border

        # 数据行
        data_font = Font(name="微软雅黑", size=10)
        data_alignment = Alignment(horizontal="left", vertical="center")

        row_data = [
            vendor.get("vendor_name", ""),
            vendor.get("project", ""),
            vendor.get("ai_tools", ""),
            vendor.get("model_version", ""),
            vendor.get("register_date", ""),
            vendor.get("remarks", ""),
        ]

        for col_idx, value in enumerate(row_data, start=1):
            cell = ws.cell(row=2, column=col_idx)
            cell.value = value
            cell.font = data_font
            cell.alignment = data_alignment
            cell.border = thin_border

        # 设置列宽
        column_widths = {
            "A": 20,
            "B": 25,
            "C": 30,
            "D": 15,
            "E": 15,
            "F": 25,
        }
        for col_letter, width in column_widths.items():
            ws.column_dimensions[col_letter].width = width

        # 设置行高
        ws.row_dimensions[1].height = 30
        ws.row_dimensions[2].height = 25

        # 添加数据验证（下拉列表）
        self._add_data_validation_to_worksheet(ws)

        wb.save(output_path)

    def _add_data_validation_to_worksheet(self, ws: Worksheet) -> None:
        """为工作表添加数据验证

        Args:
            ws: Worksheet对象
        """
        from openpyxl.worksheet.datavalidation import DataValidation

        audit_dv = DataValidation(
            type="list",
            formula1='"pending,approved,rejected"',
            allow_blank=True,
            showErrorMessage=True,
            errorTitle="无效的值",
            error="请从下拉列表中选择审核状态"
        )
        audit_dv.add("E2:E1000")
        ws.add_data_validation(audit_dv)

    def add_conditional_formatting(self, worksheet: Optional[Worksheet] = None) -> None:
        """在金额/版本列添加条件格式化

        为模型版本列（D列）添加颜色标识：
        - 以 'v' 或 'V' 开头：绿色
        - 包含 'beta' 或 'alpha'：黄色
        - 其他：保持默认颜色

        Args:
            worksheet: 工作表对象，默认使用当前worksheet
        """
        from openpyxl.formatting.rule import FormulaRule
        from openpyxl.styles import PatternFill

        ws = worksheet or self.worksheet
        if ws is None:
            raise RuntimeError("Worksheet not created. Call add_sheet() first.")

        # 绿色填充（正式版本 v1.0.0格式）
        green_fill = PatternFill(start_color="C6EFCE", end_color="C6EFCE", fill_type="solid")
        green_rule = FormulaRule(
            formula=['AND(LEN(D2)>0, OR(LEFT(D2,1)="v", LEFT(D2,1)="V"))'],
            fill=green_fill
        )
        ws.conditional_formatting.add("D2:D1000", green_rule)

        # 黄色填充（测试版本 beta/alpha）
        yellow_fill = PatternFill(start_color="FFEB9C", end_color="FFEB9C", fill_type="solid")
        yellow_rule = FormulaRule(
            formula=['AND(LEN(D2)>0, OR(ISNUMBER(SEARCH("beta",D2)), ISNUMBER(SEARCH("alpha",D2))))'],
            fill=yellow_fill
        )
        ws.conditional_formatting.add("D2:D1000", yellow_rule)

    def add_summary_sheet(
        self,
        vendors: list[dict[str, Any]],
        sheet_name: str = "汇总统计"
    ) -> None:
        """添加汇总工作表（统计各供应商AI工具数量）

        在工作簿中添加一个汇总工作表，统计：
        - 各供应商登记的AI工具数量
        - 各供应商的项目数量
        - 总计

        Args:
            vendors: 供应商数据列表
            sheet_name: 汇总工作表名称
        """
        from openpyxl import Workbook
        from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
        from openpyxl.utils import get_column_letter

        if self.workbook is None:
            raise RuntimeError("Workbook not created. Call create_workbook() first.")

        # 创建汇总工作表
        summary_ws = self.workbook.create_sheet(title=sheet_name)

        # 样式定义
        header_font = Font(name="微软雅黑", bold=True, size=11, color="FFFFFF")
        header_fill = PatternFill(start_color="366092", end_color="366092", fill_type="solid")
        header_alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        thin_border = Border(
            left=Side(style="thin"),
            right=Side(style="thin"),
            top=Side(style="thin"),
            bottom=Side(style="thin")
        )
        data_font = Font(name="微软雅黑", size=10)
        data_alignment = Alignment(horizontal="center", vertical="center")

        # 表头
        headers = ["供应商名称", "项目数量", "AI工具数量", "状态"]
        for col_idx, header in enumerate(headers, start=1):
            cell = summary_ws.cell(row=1, column=col_idx)
            cell.value = header
            cell.font = header_font
            cell.fill = header_fill
            cell.alignment = header_alignment
            cell.border = thin_border

        # 统计每个供应商的数据
        vendor_stats: Dict[str, Dict[str, int]] = {}
        for vendor in vendors:
            vendor_name = vendor.get("vendor_name", "未知供应商")
            if vendor_name not in vendor_stats:
                vendor_stats[vendor_name] = {"projects": 0, "ai_tools": 0}

            if vendor.get("project"):
                vendor_stats[vendor_name]["projects"] += 1
            if vendor.get("ai_tools"):
                vendor_stats[vendor_name]["ai_tools"] += 1

        # 填充数据
        row_idx = 2
        total_projects = 0
        total_ai_tools = 0

        for vendor_name, stats in vendor_stats.items():
            summary_ws.cell(row=row_idx, column=1).value = vendor_name
            summary_ws.cell(row=row_idx, column=2).value = stats["projects"]
            summary_ws.cell(row=row_idx, column=3).value = stats["ai_tools"]
            summary_ws.cell(row=row_idx, column=4).value = "已登记"

            total_projects += stats["projects"]
            total_ai_tools += stats["ai_tools"]

            for col_idx in range(1, 5):
                cell = summary_ws.cell(row=row_idx, column=col_idx)
                cell.font = data_font
                cell.alignment = data_alignment
                cell.border = thin_border

            row_idx += 1

        # 添加合计行
        summary_ws.cell(row=row_idx, column=1).value = "合计"
        summary_ws.cell(row=row_idx, column=1).font = Font(name="微软雅黑", bold=True, size=10)
        summary_ws.cell(row=row_idx, column=2).value = total_projects
        summary_ws.cell(row=row_idx, column=2).font = Font(name="微软雅黑", bold=True, size=10)
        summary_ws.cell(row=row_idx, column=3).value = total_ai_tools
        summary_ws.cell(row=row_idx, column=3).font = Font(name="微软雅黑", bold=True, size=10)
        summary_ws.cell(row=row_idx, column=4).value = f"共{len(vendor_stats)}家供应商"
        summary_ws.cell(row=row_idx, column=4).font = Font(name="微软雅黑", bold=True, size=10)

        for col_idx in range(1, 5):
            cell = summary_ws.cell(row=row_idx, column=col_idx)
            cell.border = thin_border
            cell.alignment = data_alignment

        # 设置列宽
        summary_ws.column_dimensions["A"].width = 25
        summary_ws.column_dimensions["B"].width = 15
        summary_ws.column_dimensions["C"].width = 15
        summary_ws.column_dimensions["D"].width = 20

        # 设置行高
        summary_ws.row_dimensions[1].height = 30