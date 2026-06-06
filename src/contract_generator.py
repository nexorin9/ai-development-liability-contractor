"""
Word契约模板生成器
使用python-docx生成AI辅助开发责任契约Word文档
"""

import csv
import json
import os
from typing import Any, Dict, List, Optional

from docx import Document
from docx.shared import Pt, Cm, RGBColor, Twips
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_LINE_SPACING
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn
from docx.oxml import OxmlElement


class ContractGenerator:
    """Word契约生成器"""

    def __init__(self, config: Optional[Dict[str, Any]] = None):
        """
        初始化契约生成器

        Args:
            config: 配置字典，包含output_dir、template_path等
        """
        self.config = config or {}
        self.document: Optional[Document] = None
        self._styles: Dict[str, Any] = {}

    def create_document(self) -> Document:
        """
        创建Word文档对象

        Returns:
            Document对象
        """
        self.document = Document()
        return self.document

    def set_document_styles(self) -> None:
        """定义文档样式：标题/正文字体（中文字体支持）"""
        if self.document is None:
            raise RuntimeError("Document not created. Call create_document() first.")

        # 获取文档的style集合
        styles = self.document.styles

        # 设置默认段落字体为宋体
        style = styles['Normal']
        style.font.name = '宋体'
        style._element.rPr.rFonts.set(qn('w:eastAsia'), '宋体')
        style.font.size = Pt(12)

        # 为Heading 1设置黑体
        h1_style = None
        try:
            h1_style = styles['Heading 1']
            h1_style.font.name = '黑体'
            h1_style._element.rPr.rFonts.set(qn('w:eastAsia'), '黑体')
            h1_style.font.size = Pt(16)
            h1_style.font.bold = True
        except KeyError:
            pass

        # 为Heading 2设置黑体
        h2_style = None
        try:
            h2_style = styles['Heading 2']
            h2_style.font.name = '黑体'
            h2_style._element.rPr.rFonts.set(qn('w:eastAsia'), '黑体')
            h2_style.font.size = Pt(14)
            h2_style.font.bold = True
        except KeyError:
            pass

        self._styles = {
            'normal': style,
            'heading1': h1_style,
            'heading2': h2_style,
        }

    def add_title(self, title: str = "AI辅助开发责任契约") -> None:
        """
        添加文档标题

        Args:
            title: 标题文本
        """
        if self.document is None:
            raise RuntimeError("Document not created. Call create_document() first.")

        # 添加居中加粗标题
        paragraph = self.document.add_paragraph()
        paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = paragraph.add_run(title)
        run.font.name = '黑体'
        run._element.rPr.rFonts.set(qn('w:eastAsia'), '黑体')
        run.font.size = Pt(22)
        run.font.bold = True

    def add_section(self, text: str, level: int = 1) -> None:
        """
        添加章节标题

        Args:
            text: 章节标题文本
            level: 标题级别（1或2）
        """
        if self.document is None:
            raise RuntimeError("Document not created. Call create_document() first.")

        if level == 1:
            self.document.add_heading(text, level=1)
        else:
            self.document.add_heading(text, level=2)

    def add_paragraph(self, text: str, style: Optional[str] = None) -> None:
        """
        添加正文段落

        Args:
            text: 段落文本
            style: 样式名称，默认为Normal
        """
        if self.document is None:
            raise RuntimeError("Document not created. Call create_document() first.")

        if style:
            self.document.add_paragraph(text, style=style)
        else:
            self.document.add_paragraph(text)

    def add_heading_paragraph(self, text: str) -> None:
        """
        添加带样式的标题段落（用于契约条款标题）

        Args:
            text: 标题文本
        """
        if self.document is None:
            raise RuntimeError("Document not created. Call create_document() first.")

        paragraph = self.document.add_paragraph()
        run = paragraph.add_run(text)
        run.font.name = '黑体'
        run._element.rPr.rFonts.set(qn('w:eastAsia'), '黑体')
        run.font.size = Pt(12)
        run.font.bold = True

    def add_body_paragraph(self, text: str) -> None:
        """
        添加正文段落（宋体12pt）

        Args:
            text: 正文文本
        """
        if self.document is None:
            raise RuntimeError("Document not created. Call create_document() first.")

        paragraph = self.document.add_paragraph()
        run = paragraph.add_run(text)
        run.font.name = '宋体'
        run._element.rPr.rFonts.set(qn('w:eastAsia'), '宋体')
        run.font.size = Pt(12)

    def save(self, path: str) -> None:
        """
        保存文档到文件

        Args:
            path: 保存路径
        """
        if self.document is None:
            raise RuntimeError("Document not created. Call create_document() first.")

        self.document.save(path)

    def define_clauses(self) -> list:
        """
        定义8条契约条款

        Returns:
            条款列表，每条包含编号和内容
        """
        self._clauses = [
            {
                "number": "第一条",
                "title": "AI生成代码声明义务",
                "content": "乙方在合同期内使用AI工具生成的代码，须在代码文件头部注释中明确标注AI工具名称、版本、生成时间及开发者姓名。标注格式应符合甲方信息科发布的《AI辅助开发代码标注规范》。"
            },
            {
                "number": "第二条",
                "title": "模型版本记录要求",
                "content": "乙方须建立AI模型版本台账，记录每次代码生成所使用的模型名称、版本号、调用时间、Prompt版本等信息。该台账须每月提交给甲方信息科备案。"
            },
            {
                "number": "第三条",
                "title": "溯源文件格式约定",
                "content": "乙方交付的AI生成代码须同时提交符合JSON Schema规范的溯源文件（provenance.json），溯源文件须包含model_name、version、generated_at、developer_signoff、audit_status、files_changed等字段，具体Schema定义见本契约附件。"
            },
            {
                "number": "第四条",
                "title": "审计与追溯机制",
                "content": "甲方有权对乙方提交的AI生成代码进行审计。乙方须配合提供代码审查所需的溯源文件、模型日志、Prompt记录等材料。审计结果将作为项目验收的参考依据。"
            },
            {
                "number": "第五条",
                "title": "数据安全与保密",
                "content": "乙方在使用AI工具时，不得将甲方的业务数据、患者信息、系统架构等敏感信息上传至第三方AI平台。因违反此条款造成的数据泄露，由乙方承担全部责任。"
            },
            {
                "number": "第六条",
                "title": "质量保证与缺陷责任",
                "content": "乙方对AI生成的代码负有质量保证义务。AI生成的代码须经过乙方开发人员的充分测试和审核，确保符合甲方的功能要求和安全标准。因AI生成代码缺陷导致的系统故障，由甲乙双方共同承担相应责任。"
            },
            {
                "number": "第七条",
                "title": "违约责任条款",
                "content": "若乙方未按本契约规定进行AI代码标注、提交溯源文件或配合审计，甲方有权要求乙方限期整改。逾期未整改的，甲方有权扣除相应的合同款项，并保留进一步追究责任的权利。"
            },
            {
                "number": "第八条",
                "title": "合约终止与资料移交",
                "content": "合同终止时，乙方须将全部AI生成代码及其对应的溯源文件完整移交给甲方，并确保移交的资料能够支持后续的代码审计和追溯工作。资料移交清单须经双方签字确认。"
            }
        ]
        return self._clauses

    def add_clause(self, clause: dict) -> None:
        """
        将条款写入Word文档

        Args:
            clause: 条款字典，包含number、title、content
        """
        if self.document is None:
            raise RuntimeError("Document not created. Call create_document() first.")

        # 添加条款标题（如"第一条 AI生成代码声明义务"）
        clause_title = f"{clause['number']} {clause['title']}"
        paragraph = self.document.add_paragraph()
        run = paragraph.add_run(clause_title)
        run.font.name = '黑体'
        run._element.rPr.rFonts.set(qn('w:eastAsia'), '黑体')
        run.font.size = Pt(12)
        run.font.bold = True

        # 添加条款内容
        paragraph = self.document.add_paragraph()
        run = paragraph.add_run(clause['content'])
        run.font.name = '宋体'
        run._element.rPr.rFonts.set(qn('w:eastAsia'), '宋体')
        run.font.size = Pt(12)

    def add_signature_page(self) -> None:
        """
        添加签署页（甲方/乙方签字栏、日期栏）
        """
        if self.document is None:
            raise RuntimeError("Document not created. Call create_document() first.")

        # 添加分页
        self.document.add_page_break()

        # 添加签署页标题
        paragraph = self.document.add_paragraph()
        paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = paragraph.add_run("签署页")
        run.font.name = '黑体'
        run._element.rPr.rFonts.set(qn('w:eastAsia'), '黑体')
        run.font.size = Pt(16)
        run.font.bold = True

        # 添加空行
        self.document.add_paragraph()

        # 添加签署说明
        paragraph = self.document.add_paragraph()
        run = paragraph.add_run("甲乙双方确认已充分理解本契约全部条款，并自愿遵守。")
        run.font.name = '宋体'
        run._element.rPr.rFonts.set(qn('w:eastAsia'), '宋体')
        run.font.size = Pt(12)

        self.document.add_paragraph()

        # 创建签署表格（甲方/乙方/日期三列）
        table = self.document.add_table(rows=6, cols=3)
        table.style = 'Table Grid'

        # 表头
        headers = ['签署方', '签字', '日期']
        for i, header in enumerate(headers):
            cell = table.rows[0].cells[i]
            cell.text = header
            for paragraph in cell.paragraphs:
                for run in paragraph.runs:
                    run.font.name = '黑体'
                    run._element.rPr.rFonts.set(qn('w:eastAsia'), '黑体')
                    run.font.size = Pt(11)
                    run.font.bold = True

        # 填写甲方、乙方行
        rows_data = [
            ['甲方（医院信息科）', '', ''],
            ['乙方（供应商）', '', ''],
        ]

        for row_idx, row_data in enumerate(rows_data, start=1):
            for col_idx, cell_text in enumerate(row_data):
                cell = table.rows[row_idx].cells[col_idx]
                cell.text = cell_text
                for paragraph in cell.paragraphs:
                    for run in paragraph.runs:
                        run.font.name = '宋体'
                        run._element.rPr.rFonts.set(qn('w:eastAsia'), '宋体')
                        run.font.size = Pt(11)

        #补充说明行
        for row_idx in range(3, 6):
            for col_idx in range(3):
                cell = table.rows[row_idx].cells[col_idx]
                for paragraph in cell.paragraphs:
                    for run in paragraph.runs:
                        run.font.name = '宋体'
                        run._element.rPr.rFonts.set(qn('w:eastAsia'), '宋体')
                        run.font.size = Pt(11)

    def add_appendix(self) -> None:
        """
        添加附录说明（Schema字段说明）
        """
        if self.document is None:
            raise RuntimeError("Document not created. Call create_document() first.")

        # 添加分页
        self.document.add_page_break()

        # 添加附录标题
        paragraph = self.document.add_paragraph()
        paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = paragraph.add_run("附录：溯源JSON Schema字段说明")
        run.font.name = '黑体'
        run._element.rPr.rFonts.set(qn('w:eastAsia'), '黑体')
        run.font.size = Pt(14)
        run.font.bold = True

        self.document.add_paragraph()

        # Schema字段说明
        schema_fields = [
            ("model_name", "string", "必填", "AI模型的名称，如GPT-4、Claude-3等"),
            ("version", "string", "必填", "模型版本号，如2024-01、v2.1等"),
            ("generated_at", "string (ISO8601)", "必填", "代码生成时间，格式为ISO8601标准"),
            ("developer_signoff", "string", "必填", "开发人员签字确认姓名"),
            ("audit_status", "enum", "必填", "审核状态：pending/approved/rejected"),
            ("files_changed", "array", "必填", "本次生成所涉及的文件列表"),
            ("commit_hash", "string", "可选", "对应的Git commit哈希值"),
            ("review_status", "enum", "可选", "代码审查状态：none/reviewed/failed"),
            ("prompt_version", "string", "可选", "所使用的Prompt模板版本"),
            ("additional_notes", "string", "可选", "其他补充说明")
        ]

        # 添加字段表格
        table = self.document.add_table(rows=len(schema_fields) + 1, cols=4)
        table.style = 'Table Grid'

        # 表头
        headers = ['字段名', '类型', '必填', '说明']
        for i, header in enumerate(headers):
            cell = table.rows[0].cells[i]
            cell.text = header
            for paragraph in cell.paragraphs:
                for run in paragraph.runs:
                    run.font.name = '黑体'
                    run._element.rPr.rFonts.set(qn('w:eastAsia'), '黑体')
                    run.font.size = Pt(10)
                    run.font.bold = True

        # 填写字段说明
        for row_idx, (field_name, field_type, required, description) in enumerate(schema_fields, start=1):
            values = [field_name, field_type, required, description]
            for col_idx, cell_text in enumerate(values):
                cell = table.rows[row_idx].cells[col_idx]
                cell.text = cell_text
                for paragraph in cell.paragraphs:
                    for run in paragraph.runs:
                        run.font.name = '宋体'
                        run._element.rPr.rFonts.set(qn('w:eastAsia'), '宋体')
                        run.font.size = Pt(9)

    def add_header_footer(self, hospital_name: str = "某医院信息科") -> None:
        """
        添加页眉（医院名称可配置）和页脚（页码）

        Args:
            hospital_name: 页眉中显示的医院名称
        """
        if self.document is None:
            raise RuntimeError("Document not created. Call create_document() first.")

        # 设置页眉
        section = self.document.sections[0]
        header = section.header
        header.is_linked_to_previous = False
        header_para = header.paragraphs[0]
        header_para.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        run = header_para.add_run(hospital_name)
        run.font.name = '宋体'
        run._element.rPr.rFonts.set(qn('w:eastAsia'), '宋体')
        run.font.size = Pt(9)
        run.font.color.rgb = RGBColor(128, 128, 128)

        # 设置页脚（页码）
        footer = section.footer
        footer.is_linked_to_previous = False
        footer_para = footer.paragraphs[0]
        footer_para.alignment = WD_ALIGN_PARAGRAPH.CENTER

        # 添加"第 X 页"格式的页脚
        run = footer_para.add_run("第 ")
        run.font.name = '宋体'
        run._element.rPr.rFonts.set(qn('w:eastAsia'), '宋体')
        run.font.size = Pt(9)

        # 页码域
        fldChar1 = OxmlElement('w:fldChar')
        fldChar1.set(qn('w:fldCharType'), 'begin')
        instrText = OxmlElement('w:instrText')
        instrText.set(qn('xml:space'), 'preserve')
        instrText.text = "PAGE"
        fldChar2 = OxmlElement('w:fldChar')
        fldChar2.set(qn('w:fldCharType'), 'end')

        run_page = footer_para.add_run()
        run_page._r.append(fldChar1)
        run_page._r.append(instrText)
        run_page._r.append(fldChar2)
        run_page.font.name = '宋体'
        run_page._element.rPr.rFonts.set(qn('w:eastAsia'), '宋体')
        run_page.font.size = Pt(9)

        run2 = footer_para.add_run(" 页")
        run2.font.name = '宋体'
        run2._element.rPr.rFonts.set(qn('w:eastAsia'), '宋体')
        run2.font.size = Pt(9)

    def add_numbered_list(self, items: list) -> None:
        """
        添加条款编号列表样式

        Args:
            items: 要添加的列表项文本列表
        """
        if self.document is None:
            raise RuntimeError("Document not created. Call create_document() first.")

        for item in items:
            paragraph = self.document.add_paragraph()
            paragraph.paragraph_format.left_indent = Cm(0.74)
            paragraph.paragraph_format.first_line_indent = Cm(-0.74)
            paragraph.paragraph_format.line_spacing_rule = WD_LINE_SPACING.MULTIPLE
            paragraph.paragraph_format.line_spacing = 1.5

            run_num = paragraph.add_run("• ")
            run_num.font.name = '宋体'
            run_num._element.rPr.rFonts.set(qn('w:eastAsia'), '宋体')
            run_num.font.size = Pt(12)

            run_text = paragraph.add_run(item)
            run_text.font.name = '宋体'
            run_text._element.rPr.rFonts.set(qn('w:eastAsia'), '宋体')
            run_text.font.size = Pt(12)

    def add_table(self, headers: list, rows_data: list, col_widths: list = None) -> None:
        """
        添加签署栏表格（通用方法）

        Args:
            headers: 表头文本列表
            rows_data: 行数据列表（每个元素为列表）
            col_widths: 列宽列表（单位cm），可选
        """
        if self.document is None:
            raise RuntimeError("Document not created. Call create_document() first.")

        num_rows = len(rows_data) + 1
        num_cols = len(headers)
        table = self.document.add_table(rows=num_rows, cols=num_cols)
        table.style = 'Table Grid'
        table.alignment = WD_TABLE_ALIGNMENT.CENTER

        # 设置列宽
        if col_widths:
            for row in table.rows:
                for idx, cell in enumerate(row.cells):
                    if idx < len(col_widths):
                        cell.width = Cm(col_widths[idx])

        # 填写表头
        for col_idx, header_text in enumerate(headers):
            cell = table.rows[0].cells[col_idx]
            cell.text = header_text
            for paragraph in cell.paragraphs:
                paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
                for run in paragraph.runs:
                    run.font.name = '黑体'
                    run._element.rPr.rFonts.set(qn('w:eastAsia'), '黑体')
                    run.font.size = Pt(11)
                    run.font.bold = True

        # 填写数据行
        for row_idx, row_data in enumerate(rows_data, start=1):
            for col_idx, cell_text in enumerate(row_data):
                if col_idx < num_cols:
                    cell = table.rows[row_idx].cells[col_idx]
                    cell.text = cell_text
                    for paragraph in cell.paragraphs:
                        for run in paragraph.runs:
                            run.font.name = '宋体'
                            run._element.rPr.rFonts.set(qn('w:eastAsia'), '宋体')
                            run.font.size = Pt(11)

    def apply_chinese_formatting(self) -> None:
        """确保中文字体（宋体/黑体）和段落间距符合中文公文规范"""
        if self.document is None:
            raise RuntimeError("Document not created. Call create_document() first.")

        # 页面设置：上下边距 2.54cm，左右边距 3.17cm（符合公文标准）
        section = self.document.sections[0]
        section.top_margin = Cm(2.54)
        section.bottom_margin = Cm(2.54)
        section.left_margin = Cm(3.17)
        section.right_margin = Cm(3.17)

        # 设置文档默认样式
        styles = self.document.styles
        normal_style = styles['Normal']
        normal_style.font.name = '宋体'
        normal_style._element.rPr.rFonts.set(qn('w:eastAsia'), '宋体')
        normal_style.font.size = Pt(12)
        normal_style.paragraph_format.line_spacing_rule = WD_LINE_SPACING.MULTIPLE
        normal_style.paragraph_format.line_spacing = 1.5
        normal_style.paragraph_format.first_line_indent = Cm(0.85)
        normal_style.paragraph_format.space_before = Pt(0)
        normal_style.paragraph_format.space_after = Pt(6)

        # 设置 Heading 1 为黑体
        if 'Heading 1' in styles:
            h1 = styles['Heading 1']
            h1.font.name = '黑体'
            h1._element.rPr.rFonts.set(qn('w:eastAsia'), '黑体')
            h1.font.size = Pt(16)
            h1.font.bold = True
            h1.paragraph_format.line_spacing_rule = WD_LINE_SPACING.MULTIPLE
            h1.paragraph_format.line_spacing = 1.5
            h1.paragraph_format.space_before = Pt(12)
            h1.paragraph_format.space_after = Pt(6)

        # 设置 Heading 2 为黑体
        if 'Heading 2' in styles:
            h2 = styles['Heading 2']
            h2.font.name = '黑体'
            h2._element.rPr.rFonts.set(qn('w:eastAsia'), '黑体')
            h2.font.size = Pt(14)
            h2.font.bold = True
            h2.paragraph_format.line_spacing_rule = WD_LINE_SPACING.MULTIPLE
            h2.paragraph_format.line_spacing = 1.5
            h2.paragraph_format.space_before = Pt(10)
            h2.paragraph_format.space_after = Pt(4)

    def load_vendors_from_csv(self, csv_path: str) -> List[Dict[str, Any]]:
        """
        从CSV文件解析厂商信息

        Args:
            csv_path: CSV文件路径，格式：vendor_name,project_name,ai_tools

        Returns:
            厂商信息列表，每项包含vendor_name、project_name、ai_tools字段
        """
        vendors = []
        with open(csv_path, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            for row in reader:
                ai_tools_str = row.get('ai_tools', '')
                # 使用csv模块解析逗号分隔的AI工具列表（支持引号包裹的字段）
                ai_tools = []
                if ai_tools_str:
                    import io
                    reader = csv.reader(io.StringIO(ai_tools_str))
                    for parts in reader:
                        ai_tools = [t.strip() for t in parts if t.strip()]
                        break
                vendors.append({
                    'vendor_name': row.get('vendor_name', ''),
                    'project_name': row.get('project_name', ''),
                    'ai_tools': ai_tools
                })
        return vendors

    def load_vendors_from_json(self, json_path: str) -> List[Dict[str, Any]]:
        """
        从JSON文件解析厂商信息

        Args:
            json_path: JSON文件路径，格式：[{"vendor_name":"", "project_name":"", "ai_tools":[]}]

        Returns:
            厂商信息列表
        """
        with open(json_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        if isinstance(data, list):
            return data
        elif isinstance(data, dict):
            return [data]
        return []

    def batch_generate(self, vendors: List[Dict[str, Any]], output_dir: str,
                       hospital_name: str = "某医院信息科") -> List[Dict[str, Any]]:
        """
        批量生成多个厂商的契约Word文件

        Args:
            vendors: 厂商信息列表
            output_dir: 输出目录
            hospital_name: 医院名称（用于页眉）

        Returns:
            生成结果列表，每项包含vendor_name、output_path、success字段
        """
        results = []
        os.makedirs(output_dir, exist_ok=True)

        for vendor in vendors:
            try:
                output_path = self.generate_with_vendor(
                    vendor, output_dir, hospital_name
                )
                results.append({
                    'vendor_name': vendor.get('vendor_name', ''),
                    'output_path': output_path,
                    'success': True,
                    'error': None
                })
            except Exception as e:
                results.append({
                    'vendor_name': vendor.get('vendor_name', ''),
                    'output_path': None,
                    'success': False,
                    'error': str(e)
                })

        return results

    def generate_with_vendor(self, vendor: Dict[str, Any], output_dir: str,
                              hospital_name: str = "某医院信息科") -> str:
        """
        单个厂商契约生成并填充变量

        Args:
            vendor: 厂商信息字典，包含vendor_name、project_name、ai_tools
            output_dir: 输出目录
            hospital_name: 医院名称

        Returns:
            生成的Word文件路径
        """
        vendor_name = vendor.get('vendor_name', '未知厂商')
        project_name = vendor.get('project_name', '')
        ai_tools = vendor.get('ai_tools', [])

        # 创建新文档
        self.create_document()
        self.apply_chinese_formatting()
        self.set_document_styles()
        self.add_header_footer(hospital_name)
        self.add_title()

        # 添加厂商信息章节
        self.add_section("厂商信息", level=1)
        self.add_body_paragraph(f"供应商名称：{vendor_name}")
        if project_name:
            self.add_body_paragraph(f"项目名称：{project_name}")
        if ai_tools:
            self.add_body_paragraph(f"使用的AI工具：{', '.join(ai_tools)}")

        # 添加条款
        self.add_section("契约条款", level=1)
        clauses = self.define_clauses()
        for clause in clauses:
            self.add_clause(clause)

        # 添加签署页
        self.add_signature_page()

        # 添加附录
        self.add_appendix()

        # 保存
        os.makedirs(output_dir, exist_ok=True)
        safe_name = vendor_name.replace('/', '_').replace('\\', '_')
        output_path = os.path.join(output_dir, f"契约_{safe_name}.docx")
        self.save(output_path)

        return output_path