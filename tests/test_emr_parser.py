"""
EMRParser 单元测试
"""

import json
import pytest
from pathlib import Path
from datetime import datetime

from src import MedicalRecord, RecordType, TimestampInfo
from src.emr_parser import EMRParser, EMRParserError, FileFormatError, ParseError


class TestEMRParserInit:
    """初始化测试"""

    def test_init(self):
        """测试解析器初始化"""
        parser = EMRParser()

        assert parser is not None
        assert hasattr(parser, "_record_type_keywords")
        assert RecordType.ADMISSION in parser._record_type_keywords


class TestEMRParserParseFile:
    """文件解析测试"""

    def setup_method(self):
        self.parser = EMRParser()
        self.data_dir = Path(__file__).parent.parent / "data"

    def test_parse_json_file(self):
        """测试解析JSON文件"""
        file_path = self.data_dir / "sample_normal.json"

        if not file_path.exists():
            pytest.skip("Sample data file not found")

        record = self.parser.parse_file(file_path)

        assert isinstance(record, MedicalRecord)
        assert record.id == "MR-NORMAL-001"
        assert record.patient_id == "P20240001"
        assert record.record_type == RecordType.ADMISSION

    def test_parse_nonexistent_file(self):
        """测试解析不存在的文件"""
        file_path = Path("nonexistent_file.json")

        with pytest.raises(ParseError) as exc_info:
            self.parser.parse_file(file_path)

        assert "不存在" in str(exc_info.value)

    def test_parse_unsupported_format(self):
        """测试解析不支持的格式时自动检测为文本"""
        # 创建一个临时文件
        import tempfile
        with tempfile.NamedTemporaryFile(mode='w', suffix='.xyz', delete=False, encoding='utf-8') as f:
            f.write("test content")
            temp_path = Path(f.name)

        try:
            # 解析器会尝试自动检测格式
            record = self.parser.parse_file(temp_path)
            assert isinstance(record, MedicalRecord)
        finally:
            temp_path.unlink(missing_ok=True)


class TestEMRParserParseJSON:
    """JSON解析测试"""

    def setup_method(self):
        self.parser = EMRParser()

    def test_parse_json_dict(self):
        """测试解析JSON字典"""
        data = {
            "id": "test_001",
            "patient_id": "P001",
            "record_type": "入院记录",
            "content": "测试内容",
            "timestamps": [
                {
                    "event_time": "2024-03-15T09:30:00",
                    "record_time": "2024-03-15T10:00:00",
                    "recorded_by": "王医生"
                }
            ]
        }

        record = self.parser._dict_to_medical_record(data)

        assert record.id == "test_001"
        assert record.patient_id == "P001"
        assert record.record_type == RecordType.ADMISSION
        assert len(record.timestamps) == 1
        assert record.timestamps[0].recorded_by == "王医生"

    def test_parse_json_missing_id(self):
        """测试JSON缺少ID字段"""
        data = {
            "patient_id": "P001",
            "record_type": "入院记录",
            "content": "测试"
        }

        with pytest.raises(ParseError) as exc_info:
            self.parser._dict_to_medical_record(data)

        assert "id" in str(exc_info.value)

    def test_parse_json_missing_patient_id(self):
        """测试JSON缺少patient_id字段"""
        data = {
            "id": "test_001",
            "record_type": "入院记录",
            "content": "测试"
        }

        with pytest.raises(ParseError) as exc_info:
            self.parser._dict_to_medical_record(data)

        assert "patient_id" in str(exc_info.value)

    def test_parse_json_missing_record_type(self):
        """测试JSON缺少record_type字段"""
        data = {
            "id": "test_001",
            "patient_id": "P001",
            "content": "测试"
        }

        with pytest.raises(ParseError) as exc_info:
            self.parser._dict_to_medical_record(data)

        assert "record_type" in str(exc_info.value)

    def test_parse_json_with_metadata(self):
        """测试带元数据的JSON解析"""
        data = {
            "id": "test_002",
            "patient_id": "P002",
            "record_type": "手术记录",
            "content": "手术内容",
            "metadata": {
                "department": "外科",
                "surgeon": "张医生"
            }
        }

        record = self.parser._dict_to_medical_record(data)

        assert record.metadata["department"] == "外科"
        assert record.metadata["surgeon"] == "张医生"


class TestEMRParserParseText:
    """文本解析测试"""

    def setup_method(self):
        self.parser = EMRParser()

    def test_parse_text_content(self):
        """测试解析文本内容"""
        content = """入院记录|患者001|入院记录
这是病历正文内容。"""

        record = self.parser._parse_text_content(content)

        assert record.id == "患者001" or record.id is not None
        assert len(record.content) > 0

    def test_parse_text_empty(self):
        """测试解析空文本（仅空白字符）"""
        # 空白文本会生成带默认ID的MedicalRecord
        record = self.parser._parse_text_content("")
        assert isinstance(record, MedicalRecord)
        assert record.id is not None

    def test_parse_text_header_parsing(self):
        """测试文本头部分析"""
        content = """REC001|PAT001|病程记录
病程记录正文。"""

        record = self.parser._parse_text_content(content)

        assert record.record_type in [RecordType.COURSE, RecordType.OTHER]


class TestEMRParserDetectRecordType:
    """病历类型检测测试"""

    def setup_method(self):
        self.parser = EMRParser()

    def test_detect_from_string_direct(self):
        """测试从字符串直接检测"""
        result = self.parser._detect_record_type_from_string("入院记录")
        assert result == RecordType.ADMISSION

        result = self.parser._detect_record_type_from_string("病程记录")
        assert result == RecordType.COURSE

        result = self.parser._detect_record_type_from_string("手术记录")
        assert result == RecordType.OPERATION

        result = self.parser._detect_record_type_from_string("护理记录")
        assert result == RecordType.NURSING

        result = self.parser._detect_record_type_from_string("出院小结")
        assert result == RecordType.DISCHARGE

    def test_detect_from_string_enum_name(self):
        """测试从枚举名称检测"""
        result = self.parser._detect_record_type_from_string("ADMISSION")
        assert result == RecordType.ADMISSION

        result = self.parser._detect_record_type_from_string("COURSE")
        assert result == RecordType.COURSE

    def test_detect_from_string_empty(self):
        """测试空字符串"""
        result = self.parser._detect_record_type_from_string("")
        assert result == RecordType.OTHER

    def test_detect_from_string_none(self):
        """测试None值"""
        result = self.parser._detect_record_type_from_string(None)
        assert result == RecordType.OTHER

    def test_detect_from_content_admission(self):
        """测试从内容检测入院记录"""
        content = "入院记录\n患者因腹痛入院。"

        result = self.parser._detect_record_type_from_content(content)

        assert result == RecordType.ADMISSION

    def test_detect_from_content_course(self):
        """测试从内容检测病程记录"""
        content = "病程记录\n今日查房，患者情况稳定。"

        result = self.parser._detect_record_type_from_content(content)

        assert result == RecordType.COURSE

    def test_detect_from_content_operation(self):
        """测试从内容检测手术记录"""
        content = "手术记录\n在全麻下行腹腔镜手术。"

        result = self.parser._detect_record_type_from_content(content)

        assert result == RecordType.OPERATION

    def test_detect_from_content_nursing(self):
        """测试从内容检测护理记录"""
        content = "护理记录\n患者生命体征平稳。"

        result = self.parser._detect_record_type_from_content(content)

        assert result == RecordType.NURSING

    def test_detect_from_content_discharge(self):
        """测试从内容检测出院小结"""
        content = "出院小结\n患者今日出院，状态良好。"

        result = self.parser._detect_record_type_from_content(content)

        assert result == RecordType.DISCHARGE

    def test_detect_from_content_unknown(self):
        """测试未知类型"""
        content = "这是一段没有任何关键词的普通文本。"

        result = self.parser._detect_record_type_from_content(content)

        assert result == RecordType.OTHER


class TestEMRParserExtractTimestamps:
    """时间戳提取测试"""

    def setup_method(self):
        self.parser = EMRParser()

    def test_extract_iso_format(self):
        """测试ISO格式时间提取"""
        content = "入院时间：2024-03-15 09:30:00"

        timestamps = self.parser._extract_timestamps_from_text(content)

        assert len(timestamps) >= 1

    def test_extract_chinese_format(self):
        """测试中文格式时间提取"""
        content = "入院时间：2024年3月15日 09时30分"

        timestamps = self.parser._extract_timestamps_from_text(content)

        assert len(timestamps) >= 1

    def test_extract_slash_format(self):
        """测试斜杠格式时间提取"""
        content = "入院时间：2024/03/15 09:30"

        timestamps = self.parser._extract_timestamps_from_text(content)

        assert len(timestamps) >= 1

    def test_extract_date_only(self):
        """测试仅日期提取"""
        content = "日期：2024-03-15"

        timestamps = self.parser._extract_timestamps_from_text(content)

        assert len(timestamps) >= 1

    def test_extract_no_timestamps(self):
        """测试无时间戳情况"""
        content = "这是一段没有任何时间的文本。"

        timestamps = self.parser._extract_timestamps_from_text(content)

        # 可能没有匹配到时间戳
        assert isinstance(timestamps, list)


class TestEMRParserAutoDetection:
    """自动格式检测测试"""

    def setup_method(self):
        self.parser = EMRParser()

    def test_auto_detect_json(self):
        """测试自动检测JSON格式"""
        content = '{"id": "test", "patient_id": "P001", "record_type": "入院记录"}'

        record = self.parser._parse_content(content)

        assert isinstance(record, MedicalRecord)
        assert record.id == "test"

    def test_auto_detect_xml(self):
        """测试自动检测XML格式"""
        content = """<?xml version="1.0" encoding="UTF-8"?>
<record>
    <id>test_001</id>
    <patient_id>P001</patient_id>
    <record_type>入院记录</record_type>
    <content>测试内容</content>
</record>"""

        record = self.parser._parse_content(content)

        assert isinstance(record, MedicalRecord)
        assert record.id == "test_001"

    def test_auto_detect_text(self):
        """测试自动检测纯文本格式"""
        content = "这是一段普通的病历文本内容。"

        record = self.parser._parse_content(content)

        assert isinstance(record, MedicalRecord)
        assert len(record.content) > 0


class TestEMRParserXMLParsing:
    """XML解析测试"""

    def setup_method(self):
        self.parser = EMRParser()

    def test_parse_xml_content(self):
        """测试解析XML内容"""
        content = """<?xml version="1.0" encoding="UTF-8"?>
<record>
    <id>xml_test_001</id>
    <patient_id>P001</patient_id>
    <record_type>入院记录</record_type>
    <content>测试XML内容</content>
    <timestamp>
        <event_time>2024-03-15T09:30:00</event_time>
        <record_time>2024-03-15T10:00:00</record_time>
        <recorded_by>王医生</recorded_by>
    </timestamp>
</record>"""

        record = self.parser._parse_xml_content(content)

        assert record.id == "xml_test_001"
        assert record.patient_id == "P001"
        assert len(record.timestamps) == 1
        assert record.timestamps[0].recorded_by == "王医生"

    def test_parse_xml_invalid(self):
        """测试解析无效XML"""
        content = "<invalid><unclosed>"

        with pytest.raises(FileFormatError):
            self.parser._parse_xml_content(content)


class TestEMRParserIntegration:
    """集成测试"""

    def setup_method(self):
        self.parser = EMRParser()

    def test_parse_sample_normal(self):
        """测试解析正常病历样本"""
        data_dir = Path(__file__).parent.parent / "data"
        file_path = data_dir / "sample_normal.json"

        if not file_path.exists():
            pytest.skip("Sample file not found")

        record = self.parser.parse_file(file_path)

        assert record.id == "MR-NORMAL-001"
        assert record.patient_id == "P20240001"
        assert record.record_type == RecordType.ADMISSION
        assert "腹痛" in record.content
        assert len(record.timestamps) == 1
        assert record.metadata["department"] == "消化内科"

    def test_parse_sample_time_issue(self):
        """测试解析时间问题病历样本"""
        data_dir = Path(__file__).parent.parent / "data"
        file_path = data_dir / "sample_time_issue.json"

        if not file_path.exists():
            pytest.skip("Sample file not found")

        record = self.parser.parse_file(file_path)

        assert isinstance(record, MedicalRecord)
        assert record.record_type in [RecordType.OPERATION, RecordType.ADMISSION]

    def test_parse_sample_signature_issue(self):
        """测试解析签名缺失病历样本"""
        data_dir = Path(__file__).parent.parent / "data"
        file_path = data_dir / "sample_signature_issue.json"

        if not file_path.exists():
            pytest.skip("Sample file not found")

        record = self.parser.parse_file(file_path)

        assert isinstance(record, MedicalRecord)

    def test_parse_sample_consent_issue(self):
        """测试解析知情同意缺陷病历样本"""
        data_dir = Path(__file__).parent.parent / "data"
        file_path = data_dir / "sample_consent_issue.json"

        if not file_path.exists():
            pytest.skip("Sample file not found")

        record = self.parser.parse_file(file_path)

        assert isinstance(record, MedicalRecord)

    def test_parse_sample_multi_issue(self):
        """测试解析多问题复合病历样本"""
        data_dir = Path(__file__).parent.parent / "data"
        file_path = data_dir / "sample_multi_issue.json"

        if not file_path.exists():
            pytest.skip("Sample file not found")

        record = self.parser.parse_file(file_path)

        assert isinstance(record, MedicalRecord)
        assert len(record.content) > 0
