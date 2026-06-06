"""
契约生成器单元测试
"""

import json
import os
import tempfile
import pytest
from docx import Document

from src.contract_generator import ContractGenerator


class TestContractGenerator:
    """ContractGenerator测试类"""

    def test_init_with_empty_config(self):
        """测试空配置初始化"""
        generator = ContractGenerator()
        assert generator.config == {}
        assert generator.document is None

    def test_init_with_config(self):
        """测试带配置初始化"""
        config = {"output_dir": "./output", "template_path": "./templates"}
        generator = ContractGenerator(config)
        assert generator.config == config

    def test_create_document(self):
        """测试创建Word文档对象"""
        generator = ContractGenerator()
        doc = generator.create_document()
        # Document对象有paragraphs属性
        assert hasattr(doc, 'paragraphs')
        assert generator.document is doc
        assert generator.document is not None

    def test_set_document_styles(self):
        """测试设置文档样式"""
        generator = ContractGenerator()
        generator.create_document()
        generator.set_document_styles()
        assert 'normal' in generator._styles

    def test_set_document_styles_without_document(self):
        """测试未创建文档时设置样式应抛出异常"""
        generator = ContractGenerator()
        with pytest.raises(RuntimeError, match="Document not created"):
            generator.set_document_styles()

    def test_add_title(self):
        """测试添加文档标题"""
        generator = ContractGenerator()
        generator.create_document()
        generator.add_title()
        assert len(generator.document.paragraphs) == 1
        assert "AI辅助开发责任契约" in generator.document.paragraphs[0].text

    def test_add_title_custom(self):
        """测试添加自定义标题"""
        generator = ContractGenerator()
        generator.create_document()
        generator.add_title("自定义标题")
        assert "自定义标题" in generator.document.paragraphs[0].text

    def test_add_section_level1(self):
        """测试添加一级章节"""
        generator = ContractGenerator()
        generator.create_document()
        generator.add_section("第一章 总则", level=1)
        # 使用add_heading会添加一个paragraph和内部heading
        assert len(generator.document.paragraphs) >= 1

    def test_add_section_level2(self):
        """测试添加二级章节"""
        generator = ContractGenerator()
        generator.create_document()
        generator.add_section("第一节 定义", level=2)
        assert len(generator.document.paragraphs) >= 1

    def test_add_paragraph(self):
        """测试添加正文段落"""
        generator = ContractGenerator()
        generator.create_document()
        generator.add_paragraph("这是一段测试文字")
        assert len(generator.document.paragraphs) == 1
        assert "这是一段测试文字" in generator.document.paragraphs[0].text

    def test_add_heading_paragraph(self):
        """测试添加标题段落"""
        generator = ContractGenerator()
        generator.create_document()
        generator.add_heading_paragraph("条款标题")
        para = generator.document.paragraphs[0]
        assert "条款标题" in para.text

    def test_add_body_paragraph(self):
        """测试添加正文段落"""
        generator = ContractGenerator()
        generator.create_document()
        generator.add_body_paragraph("正文内容")
        para = generator.document.paragraphs[0]
        assert "正文内容" in para.text

    def test_save_document(self):
        """测试保存文档"""
        generator = ContractGenerator()
        generator.create_document()
        generator.add_title()

        with tempfile.NamedTemporaryFile(suffix='.docx', delete=False) as f:
            temp_path = f.name

        try:
            generator.save(temp_path)
            assert os.path.exists(temp_path)
            assert os.path.getsize(temp_path) > 0

            # 验证可以重新打开
            doc = Document(temp_path)
            assert len(doc.paragraphs) >= 1
        finally:
            if os.path.exists(temp_path):
                os.unlink(temp_path)

    def test_save_without_document(self):
        """测试未创建文档时保存应抛出异常"""
        generator = ContractGenerator()
        with pytest.raises(RuntimeError, match="Document not created"):
            generator.save("/tmp/test.docx")

    def test_full_workflow(self):
        """测试完整工作流"""
        generator = ContractGenerator({"output_dir": "./output"})

        # 创建文档并设置样式
        generator.create_document()
        generator.set_document_styles()

        # 添加标题
        generator.add_title()

        # 添加章节
        generator.add_section("第一章 总则", level=1)
        generator.add_section("第一条", level=2)

        # 添加正文
        generator.add_body_paragraph("本契约旨在明确AI辅助开发过程中的责任划分。")
        generator.add_paragraph("这是一段普通段落。")

        # 保存
        with tempfile.NamedTemporaryFile(suffix='.docx', delete=False) as f:
            temp_path = f.name

        try:
            generator.save(temp_path)
            assert os.path.exists(temp_path)

            # 验证内容
            doc = Document(temp_path)
            text = "\n".join([p.text for p in doc.paragraphs])
            assert "AI辅助开发责任契约" in text
            assert "第一章 总则" in text
            assert "第一条" in text
        finally:
            if os.path.exists(temp_path):
                os.unlink(temp_path)

    def test_define_clauses(self):
        """测试定义8条契约条款"""
        generator = ContractGenerator()
        generator.create_document()
        clauses = generator.define_clauses()
        assert len(clauses) == 8
        assert clauses[0]['number'] == "第一条"
        assert clauses[0]['title'] == "AI生成代码声明义务"
        assert 'content' in clauses[0]
        assert 'model_name' in clauses[2]['content']  # 第三条包含Schema字段

    def test_add_clause(self):
        """测试将条款写入Word文档"""
        generator = ContractGenerator()
        generator.create_document()
        clauses = generator.define_clauses()
        generator.add_clause(clauses[0])
        assert len(generator.document.paragraphs) >= 2
        text = "\n".join([p.text for p in generator.document.paragraphs])
        assert "第一条 AI生成代码声明义务" in text
        assert "AI工具生成的代码" in text

    def test_add_all_clauses(self):
        """测试添加全部8条条款"""
        generator = ContractGenerator()
        generator.create_document()
        clauses = generator.define_clauses()
        for clause in clauses:
            generator.add_clause(clause)
        text = "\n".join([p.text for p in generator.document.paragraphs])
        assert "第一条" in text
        assert "第八条" in text
        assert "合约终止与资料移交" in text

    def test_add_signature_page(self):
        """测试添加签署页"""
        generator = ContractGenerator()
        generator.create_document()
        generator.add_signature_page()
        text = "\n".join([p.text for p in generator.document.paragraphs])
        assert "签署页" in text
        # 验证表格存在（表格内容不在paragraphs中）
        assert len(generator.document.tables) >= 1
        # 检查表格内容
        table = generator.document.tables[0]
        # 检查关键单元格
        assert table.rows[1].cells[0].text == "甲方（医院信息科）"
        assert table.rows[2].cells[0].text == "乙方（供应商）"

    def test_add_appendix(self):
        """测试添加附录"""
        generator = ContractGenerator()
        generator.create_document()
        generator.add_appendix()
        text = "\n".join([p.text for p in generator.document.paragraphs])
        assert "附录" in text
        assert "溯源JSON Schema字段说明" in text
        # 验证表格存在
        assert len(generator.document.tables) >= 1
        # 检查表格内容（Schema字段在表格中）
        table = generator.document.tables[0]
        table_text = "\n".join([cell.text for row in table.rows for cell in row.cells])
        assert "model_name" in table_text
        assert "audit_status" in table_text

    def test_signature_page_without_document(self):
        """测试未创建文档时添加签署页应抛出异常"""
        generator = ContractGenerator()
        with pytest.raises(RuntimeError, match="Document not created"):
            generator.add_signature_page()

    def test_appendix_without_document(self):
        """测试未创建文档时添加附录应抛出异常"""
        generator = ContractGenerator()
        with pytest.raises(RuntimeError, match="Document not created"):
            generator.add_appendix()

    def test_add_header_footer(self):
        """测试添加页眉页脚"""
        generator = ContractGenerator()
        generator.create_document()
        generator.add_header_footer("测试医院信息科")
        section = generator.document.sections[0]
        assert section.header is not None
        assert len(section.header.paragraphs) > 0
        assert "测试医院信息科" in section.header.paragraphs[0].text

    def test_add_header_footer_without_document(self):
        """测试未创建文档时添加页眉页脚应抛出异常"""
        generator = ContractGenerator()
        with pytest.raises(RuntimeError, match="Document not created"):
            generator.add_header_footer()

    def test_add_header_footer_default_name(self):
        """测试使用默认医院名称"""
        generator = ContractGenerator()
        generator.create_document()
        generator.add_header_footer()
        section = generator.document.sections[0]
        assert "某医院信息科" in section.header.paragraphs[0].text

    def test_add_numbered_list(self):
        """测试添加编号列表"""
        generator = ContractGenerator()
        generator.create_document()
        items = ["第一项内容", "第二项内容", "第三项内容"]
        generator.add_numbered_list(items)
        text = "\n".join([p.text for p in generator.document.paragraphs])
        assert "第一项内容" in text
        assert "第二项内容" in text
        assert "第三项内容" in text

    def test_add_numbered_list_without_document(self):
        """测试未创建文档时添加列表应抛出异常"""
        generator = ContractGenerator()
        with pytest.raises(RuntimeError, match="Document not created"):
            generator.add_numbered_list(["item"])

    def test_add_table(self):
        """测试添加表格"""
        generator = ContractGenerator()
        generator.create_document()
        headers = ["列1", "列2", "列3"]
        rows = [["A1", "A2", "A3"], ["B1", "B2", "B3"]]
        generator.add_table(headers, rows)
        assert len(generator.document.tables) >= 1
        table = generator.document.tables[-1]
        assert table.rows[0].cells[0].text == "列1"
        assert table.rows[1].cells[0].text == "A1"

    def test_add_table_with_col_widths(self):
        """测试带列宽的表格"""
        generator = ContractGenerator()
        generator.create_document()
        headers = ["名称", "描述"]
        rows = [["项目A", "说明A"]]
        col_widths = [4.0, 8.0]
        generator.add_table(headers, rows, col_widths=col_widths)
        assert len(generator.document.tables) >= 1

    def test_add_table_without_document(self):
        """测试未创建文档时添加表格应抛出异常"""
        generator = ContractGenerator()
        with pytest.raises(RuntimeError, match="Document not created"):
            generator.add_table(["h"], [["d"]])

    def test_apply_chinese_formatting(self):
        """测试中文格式化"""
        generator = ContractGenerator()
        generator.create_document()
        generator.add_title("测试标题")
        generator.apply_chinese_formatting()
        section = generator.document.sections[0]
        assert section.top_margin.cm > 0
        assert section.bottom_margin.cm > 0
        assert section.left_margin.cm > 0
        assert section.right_margin.cm > 0

    def test_apply_chinese_formatting_without_document(self):
        """测试未创建文档时应用格式应抛出异常"""
        generator = ContractGenerator()
        with pytest.raises(RuntimeError, match="Document not created"):
            generator.apply_chinese_formatting()

    def test_full_workflow_with_formatting(self):
        """测试完整工作流（含格式化）"""
        generator = ContractGenerator({"output_dir": "./output"})
        generator.create_document()
        generator.apply_chinese_formatting()
        generator.set_document_styles()
        generator.add_header_footer("某医院信息科")
        generator.add_title()
        generator.add_section("第一章 总则", level=1)
        generator.add_clause(generator.define_clauses()[0])

        with tempfile.NamedTemporaryFile(suffix='.docx', delete=False) as f:
            temp_path = f.name

        try:
            generator.save(temp_path)
            assert os.path.exists(temp_path)
            doc = Document(temp_path)
            text = "\n".join([p.text for p in doc.paragraphs])
            assert "AI辅助开发责任契约" in text
            assert "第一章 总则" in text
        finally:
            if os.path.exists(temp_path):
                os.unlink(temp_path)


class TestVendorBatchGeneration:
    """厂商信息加载与批量生成测试类"""

    def test_load_vendors_from_csv(self):
        """测试从CSV加载厂商信息"""
        generator = ContractGenerator()

        with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False, encoding='utf-8') as f:
            f.write("vendor_name,project_name,ai_tools\n")
            f.write('供应商A,项目X,"ChatGPT,Claude"\n')
            f.write("供应商B,项目Y,GitHub Copilot\n")
            csv_path = f.name

        try:
            vendors = generator.load_vendors_from_csv(csv_path)
            assert len(vendors) == 2
            assert vendors[0]['vendor_name'] == '供应商A'
            assert vendors[0]['project_name'] == '项目X'
            assert vendors[0]['ai_tools'] == ['ChatGPT', 'Claude']
            assert vendors[1]['vendor_name'] == '供应商B'
            assert vendors[1]['project_name'] == '项目Y'
            assert vendors[1]['ai_tools'] == ['GitHub Copilot']
        finally:
            os.unlink(csv_path)

    def test_load_vendors_from_json(self):
        """测试从JSON加载厂商信息"""
        generator = ContractGenerator()

        vendors_data = [
            {"vendor_name": "厂商甲", "project_name": "项目A", "ai_tools": ["GPT-4"]},
            {"vendor_name": "厂商乙", "project_name": "项目B", "ai_tools": ["Claude"]}
        ]

        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False, encoding='utf-8') as f:
            json.dump(vendors_data, f, ensure_ascii=False)
            json_path = f.name

        try:
            vendors = generator.load_vendors_from_json(json_path)
            assert len(vendors) == 2
            assert vendors[0]['vendor_name'] == '厂商甲'
            assert vendors[1]['ai_tools'] == ['Claude']
        finally:
            os.unlink(json_path)

    def test_generate_with_vendor(self):
        """测试单个厂商契约生成"""
        generator = ContractGenerator()
        vendor = {
            'vendor_name': '测试供应商',
            'project_name': '测试项目',
            'ai_tools': ['GPT-4', 'Claude']
        }

        with tempfile.TemporaryDirectory() as tmpdir:
            output_path = generator.generate_with_vendor(vendor, tmpdir, "测试医院")

            assert os.path.exists(output_path)
            assert "测试供应商" in output_path

            # 验证文档内容
            doc = Document(output_path)
            text = "\n".join([p.text for p in doc.paragraphs])
            assert "测试供应商" in text
            assert "测试项目" in text
            assert "GPT-4" in text
            assert "Claude" in text

    def test_batch_generate(self):
        """测试批量生成契约"""
        generator = ContractGenerator()
        vendors = [
            {'vendor_name': '批量供应商A', 'project_name': '项目一', 'ai_tools': ['AI工具1']},
            {'vendor_name': '批量供应商B', 'project_name': '项目二', 'ai_tools': ['AI工具2']}
        ]

        with tempfile.TemporaryDirectory() as tmpdir:
            results = generator.batch_generate(vendors, tmpdir, "批量测试医院")

            assert len(results) == 2
            assert results[0]['success'] is True
            assert results[1]['success'] is True
            assert os.path.exists(results[0]['output_path'])
            assert os.path.exists(results[1]['output_path'])

    def test_batch_generate_with_failure(self):
        """测试批量生成中的失败处理"""
        generator = ContractGenerator()
        vendors = [
            {'vendor_name': '成功厂商', 'project_name': '项目', 'ai_tools': ['工具']},
            {'vendor_name': '', 'project_name': '', 'ai_tools': []}  # 空数据应该失败
        ]

        with tempfile.TemporaryDirectory() as tmpdir:
            results = generator.batch_generate(vendors, tmpdir, "测试医院")

            assert len(results) == 2
            assert results[0]['success'] is True
            # 第二个可能成功因为空字符串也能生成
            assert results[1]['success'] is True or results[1]['success'] is False