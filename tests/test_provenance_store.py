"""测试溯源记录存储与查询功能"""
import pytest
import os
import json
import tempfile
from src.schema_def import ProvenanceStore


class TestProvenanceStore:
    """ProvenanceStore测试类"""

    @pytest.fixture
    def temp_db(self):
        """创建临时数据库"""
        fd, path = tempfile.mkstemp(suffix=".db")
        os.close(fd)
        yield path
        if os.path.exists(path):
            os.unlink(path)

    @pytest.fixture
    def store(self, temp_db):
        """创建ProvenanceStore实例"""
        store = ProvenanceStore(temp_db)
        store.init_db()
        yield store
        store.close()

    def test_init_db(self, temp_db):
        """测试数据库初始化"""
        store = ProvenanceStore(temp_db)
        assert store.conn is None
        store.init_db()
        assert store.conn is not None
        store.close()

    def test_save_record_basic(self, store):
        """测试基本记录保存"""
        record_id = store.save_record(
            vendor_id="V001",
            vendor_name="测试厂商",
            project_id="P001",
            project_name="HIS系统升级",
            model_name="gpt-4",
            version="1.0.0",
            generated_at="2024-01-15T10:30:00",
            developer_signoff="张三",
            audit_status="pending",
            files_changed=["src/his_adapter.py", "src/patient_repo.py"]
        )
        assert record_id == 1

    def test_save_record_all_fields(self, store):
        """测试完整字段记录保存"""
        record_id = store.save_record(
            vendor_id="V002",
            vendor_name="另一家厂商",
            project_id="P002",
            project_name="EMR系统",
            model_name="claude-3",
            version="2.1.0",
            generated_at="2024-02-20T14:00:00",
            developer_signoff="李四",
            audit_status="approved",
            files_changed=["src/emr_adapter.py"],
            commit_hash="a1b2c3d4e5f6",
            review_status="external",
            description="EMR模块升级",
            test_coverage=85.5
        )
        assert record_id == 1

        # 查询验证
        records = store.query_by_vendor("V002")
        assert len(records) == 1
        record = records[0]
        assert record["vendor_name"] == "另一家厂商"
        assert record["model_name"] == "claude-3"
        assert record["test_coverage"] == 85.5
        assert record["files_changed"] == ["src/emr_adapter.py"]

    def test_query_by_vendor(self, store):
        """测试按厂商查询"""
        # 添加多条记录
        store.save_record(
            vendor_id="V001", vendor_name="厂商A", model_name="gpt-4",
            version="1.0.0", generated_at="2024-01-01T00:00:00",
            developer_signoff="张三", audit_status="pending",
            files_changed=["file1.py"]
        )
        store.save_record(
            vendor_id="V001", vendor_name="厂商A", model_name="gpt-4",
            version="2.0.0", generated_at="2024-02-01T00:00:00",
            developer_signoff="李四", audit_status="approved",
            files_changed=["file2.py"]
        )
        store.save_record(
            vendor_id="V002", vendor_name="厂商B", model_name="claude-2",
            version="1.0.0", generated_at="2024-03-01T00:00:00",
            developer_signoff="王五", audit_status="pending",
            files_changed=["file3.py"]
        )

        # 查询V001
        v001_records = store.query_by_vendor("V001")
        assert len(v001_records) == 2
        assert all(r["vendor_id"] == "V001" for r in v001_records)

        # 查询V002
        v002_records = store.query_by_vendor("V002")
        assert len(v002_records) == 1
        assert v002_records[0]["vendor_id"] == "V002"

    def test_query_by_project(self, store):
        """测试按项目查询"""
        store.save_record(
            vendor_id="V001", project_id="P001", model_name="gpt-4",
            version="1.0.0", generated_at="2024-01-01T00:00:00",
            developer_signoff="张三", audit_status="pending",
            files_changed=["file1.py"]
        )
        store.save_record(
            vendor_id="V001", project_id="P002", model_name="gpt-4",
            version="1.0.0", generated_at="2024-02-01T00:00:00",
            developer_signoff="李四", audit_status="pending",
            files_changed=["file2.py"]
        )

        p001_records = store.query_by_project("P001")
        assert len(p001_records) == 1
        assert p001_records[0]["project_id"] == "P001"

        p002_records = store.query_by_project("P002")
        assert len(p002_records) == 1
        assert p002_records[0]["project_id"] == "P002"

    def test_query_by_date_range(self, store):
        """测试按时间范围查询"""
        store.save_record(
            model_name="gpt-4", version="1.0.0",
            generated_at="2024-01-15T10:00:00",
            developer_signoff="张三", audit_status="pending",
            files_changed=["file1.py"]
        )
        store.save_record(
            model_name="gpt-4", version="2.0.0",
            generated_at="2024-02-15T10:00:00",
            developer_signoff="李四", audit_status="approved",
            files_changed=["file2.py"]
        )
        store.save_record(
            model_name="gpt-4", version="3.0.0",
            generated_at="2024-03-15T10:00:00",
            developer_signoff="王五", audit_status="rejected",
            files_changed=["file3.py"]
        )

        # 查询2024年1月到2月
        jan_feb = store.query_by_date_range("2024-01-01T00:00:00", "2024-02-29T23:59:59")
        assert len(jan_feb) == 2

        # 查询2024年2月到3月
        feb_mar = store.query_by_date_range("2024-02-01T00:00:00", "2024-03-31T23:59:59")
        assert len(feb_mar) == 2

    def test_export_records_to_string(self, store):
        """测试导出记录为JSONL字符串"""
        store.save_record(
            model_name="gpt-4", version="1.0.0",
            generated_at="2024-01-15T10:00:00",
            developer_signoff="张三", audit_status="pending",
            files_changed=["file1.py", "file2.py"]
        )

        jsonl = store.export_records()
        assert jsonl
        lines = jsonl.strip().split("\n")
        assert len(lines) == 1

        record = json.loads(lines[0])
        assert record["model_name"] == "gpt-4"
        assert record["files_changed"] == ["file1.py", "file2.py"]

    def test_export_records_to_file(self, store, temp_db):
        """测试导出记录到文件"""
        store.save_record(
            model_name="gpt-4", version="1.0.0",
            generated_at="2024-01-15T10:00:00",
            developer_signoff="张三", audit_status="pending",
            files_changed=["file1.py"]
        )

        output_path = temp_db + ".jsonl"
        result = store.export_records(output_path)
        assert result == ""

        with open(output_path, "r", encoding="utf-8") as f:
            content = f.read()
        assert content

        if os.path.exists(output_path):
            os.unlink(output_path)

    def test_files_changed_json_serialization(self, store):
        """测试files_changed字段JSON序列化"""
        files_list = ["src/module1.py", "src/module2.py", "tests/test_module.py"]
        store.save_record(
            model_name="gpt-4", version="1.0.0",
            generated_at="2024-01-15T10:00:00",
            developer_signoff="张三", audit_status="pending",
            files_changed=files_list
        )

        records = store.query_all()  # 查询全部记录
        assert len(records) == 1
        assert records[0]["files_changed"] == files_list

    def test_close(self, store):
        """测试关闭数据库连接"""
        store.close()
        assert store.conn is None

    def test_empty_query(self, store):
        """测试空查询结果"""
        records = store.query_by_vendor("NONEXISTENT")
        assert records == []

        records = store.query_by_project("NONEXISTENT")
        assert records == []

        records = store.query_by_date_range("2020-01-01T00:00:00", "2020-12-31T23:59:59")
        assert records == []

    def test_multiple_vendor_query(self, store):
        """测试多厂商混合查询"""
        vendors = ["V001", "V002", "V003"]
        for i, v in enumerate(vendors):
            store.save_record(
                vendor_id=v, vendor_name=f"厂商{i}",
                model_name="gpt-4", version=f"1.0.{i}",
                generated_at=f"2024-0{i+1}-01T00:00:00",
                developer_signoff=f"开发{i}", audit_status="pending",
                files_changed=[f"file{i}.py"]
            )

        for i, v in enumerate(vendors):
            records = store.query_by_vendor(v)
            assert len(records) == 1
            assert records[0]["vendor_id"] == v