"""
病历文本解析器 (EMR Parser)
支持从文本、JSON、XML 格式的病历文件中提取结构化数据
"""

import json
import sys
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Optional, Union

from . import MedicalRecord, RecordType, TimestampInfo


class EMRParserError(Exception):
    """病历解析器异常基类"""
    pass


class FileFormatError(EMRParserError):
    """文件格式错误"""
    pass


class ParseError(EMRParserError):
    """解析过程错误"""
    pass


class EMRParser:
    """
    病历文本解析器

    支持的输入格式：
    - JSON: 结构化病历数据
    - TXT: 纯文本病历（按行解析结构）
    - XML: XML 格式病历

    支持的病历类型：
    - 入院记录 (ADMISSION)
    - 病程记录 (COURSE)
    - 手术记录 (OPERATION)
    - 护理记录 (NURSING)
    - 出院小结 (DISCHARGE)
    """

    def __init__(self):
        """初始化解析器"""
        self._record_type_keywords = {
            RecordType.ADMISSION: ["入院记录", "入院", "入院时", "入院情况"],
            RecordType.COURSE: ["病程记录", "病程", "日常病程", "查房", "记录"],
            RecordType.OPERATION: ["手术记录", "手术", "术中", "手术过程", "手术名称"],
            RecordType.NURSING: ["护理记录", "护理", "护理措施", "护理查房"],
            RecordType.DISCHARGE: ["出院小结", "出院", "出院情况", "出院医嘱"],
        }

    def parse_file(self, file_path: Union[str, Path]) -> MedicalRecord:
        """
        从文件解析病历数据

        Args:
            file_path: 文件路径

        Returns:
            MedicalRecord: 解析后的病历对象

        Raises:
            FileFormatError: 文件格式不支持或无法识别
            ParseError: 解析失败
        """
        path = Path(file_path)

        if not path.exists():
            raise ParseError(f"文件不存在: {file_path}")

        suffix = path.suffix.lower()

        try:
            if suffix == ".json":
                return self._parse_json(path)
            elif suffix == ".txt":
                return self._parse_txt(path)
            elif suffix == ".xml":
                return self._parse_xml(path)
            else:
                # 尝试自动检测格式
                return self._parse_auto(path)
        except Exception as e:
            raise ParseError(f"解析文件失败: {file_path}, 错误: {str(e)}")

    def parse_stdin(self) -> MedicalRecord:
        """
        从标准输入解析病历数据（支持管道输入）

        Returns:
            MedicalRecord: 解析后的病历对象

        Raises:
            ParseError: 解析失败
        """
        try:
            content = sys.stdin.read()
            if not content.strip():
                raise ParseError("标准输入为空")

            # 尝试自动检测格式
            return self._parse_content(content)
        except Exception as e:
            raise ParseError(f"从标准输入解析失败: {str(e)}")

    def _parse_auto(self, path: Path) -> MedicalRecord:
        """自动检测文件格式并解析"""
        try:
            content = path.read_text(encoding="utf-8")
            return self._parse_content(content)
        except Exception as e:
            raise FileFormatError(f"无法自动检测文件格式: {path}, 错误: {str(e)}")

    def _parse_content(self, content: str) -> MedicalRecord:
        """根据内容自动检测格式并解析"""
        content = content.strip()

        if not content:
            raise ParseError("病历内容为空")

        # 检测 JSON
        if content.startswith("{") or content.startswith("["):
            try:
                data = json.loads(content)
                return self._dict_to_medical_record(data)
            except json.JSONDecodeError:
                pass

        # 检测 XML
        if content.startswith("<"):
            try:
                return self._parse_xml_content(content)
            except Exception:
                pass

        # 默认按纯文本处理
        return self._parse_text_content(content)

    def _parse_json(self, path: Path) -> MedicalRecord:
        """解析 JSON 格式病历文件"""
        try:
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)
            return self._dict_to_medical_record(data)
        except json.JSONDecodeError as e:
            raise FileFormatError(f"JSON 格式错误: {path}, 错误: {str(e)}")

    def _dict_to_medical_record(self, data: dict) -> MedicalRecord:
        """将字典转换为 MedicalRecord 对象"""
        if "id" not in data:
            raise ParseError("病历数据缺少必填字段: id")
        if "patient_id" not in data:
            raise ParseError("病历数据缺少必填字段: patient_id")
        if "record_type" not in data:
            raise ParseError("病历数据缺少必填字段: record_type")

        # 解析 record_type
        record_type_value = data.get("record_type")
        record_type = self._detect_record_type_from_string(record_type_value)

        # 解析时间戳
        timestamps = []
        for ts_data in data.get("timestamps", []):
            if isinstance(ts_data, dict):
                event_time = ts_data.get("event_time")
                record_time = ts_data.get("record_time")
                if isinstance(event_time, str):
                    from datetime import datetime
                    event_time = datetime.fromisoformat(event_time.replace("Z", "+00:00"))
                if isinstance(record_time, str):
                    from datetime import datetime
                    record_time = datetime.fromisoformat(record_time.replace("Z", "+00:00"))
                timestamps.append(TimestampInfo(
                    event_time=event_time,
                    record_time=record_time,
                    recorded_by=ts_data.get("recorded_by")
                ))

        return MedicalRecord(
            id=data["id"],
            patient_id=data["patient_id"],
            record_type=record_type,
            content=data.get("content", ""),
            timestamps=timestamps,
            metadata=data.get("metadata", {})
        )

    def _parse_txt(self, path: Path) -> MedicalRecord:
        """解析纯文本格式病历文件"""
        try:
            content = path.read_text(encoding="utf-8")
            return self._parse_text_content(content)
        except Exception as e:
            raise ParseError(f"解析文本文件失败: {path}, 错误: {str(e)}")

    def _parse_text_content(self, content: str) -> MedicalRecord:
        """
        解析纯文本病历内容

        文本格式约定：
        - 第一行：病历ID|患者ID|病历类型
        - 空行后为正文内容
        - 时间戳可通过特定标记识别
        """
        lines = content.strip().split("\n")

        if not lines:
            raise ParseError("文本病历内容为空")

        # 尝试解析第一行元数据
        header_parts = lines[0].split("|")
        record_id = None
        patient_id = None
        record_type = RecordType.OTHER

        if len(header_parts) >= 1:
            record_id = header_parts[0].strip()
        if len(header_parts) >= 2:
            patient_id = header_parts[1].strip()
        if len(header_parts) >= 3:
            record_type = self._detect_record_type_from_string(header_parts[2].strip())

        # 如果第一行没有完整元数据，尝试从内容推断
        if not record_id:
            record_id = f"txt_{hash(content) % 100000:05d}"
        if not patient_id:
            patient_id = "UNKNOWN"

        # 提取正文内容
        body_content = content

        # 尝试检测病历类型
        record_type = self._detect_record_type_from_content(content)

        # 尝试提取时间戳
        timestamps = self._extract_timestamps_from_text(content)

        return MedicalRecord(
            id=record_id,
            patient_id=patient_id,
            record_type=record_type,
            content=body_content,
            timestamps=timestamps,
            metadata={}
        )

    def _parse_xml(self, path: Path) -> MedicalRecord:
        """解析 XML 格式病历文件"""
        try:
            content = path.read_text(encoding="utf-8")
            return self._parse_xml_content(content)
        except Exception as e:
            raise ParseError(f"解析 XML 文件失败: {path}, 错误: {str(e)}")

    def _parse_xml_content(self, content: str) -> MedicalRecord:
        """解析 XML 内容"""
        try:
            root = ET.fromstring(content)

            # 提取元素
            record_id = root.findtext("id", "UNKNOWN")
            patient_id = root.findtext("patient_id", "UNKNOWN")
            record_type_str = root.findtext("record_type", "")
            record_type = self._detect_record_type_from_string(record_type_str)

            content_elem = root.find("content")
            body_content = content_elem.text if content_elem is not None else ET.tostring(root, encoding="unicode")

            # 提取时间戳
            timestamps = []
            for ts_elem in root.findall(".//timestamp"):
                event_time_str = ts_elem.findtext("event_time")
                record_time_str = ts_elem.findtext("record_time")
                recorded_by = ts_elem.findtext("recorded_by")

                from datetime import datetime
                event_time = datetime.now()
                record_time = datetime.now()

                if event_time_str:
                    try:
                        event_time = datetime.fromisoformat(event_time_str.replace("Z", "+00:00"))
                    except ValueError:
                        pass
                if record_time_str:
                    try:
                        record_time = datetime.fromisoformat(record_time_str.replace("Z", "+00:00"))
                    except ValueError:
                        pass

                timestamps.append(TimestampInfo(
                    event_time=event_time,
                    record_time=record_time,
                    recorded_by=recorded_by
                ))

            # 提取元数据
            metadata = {}
            for meta_elem in root.findall(".//metadata/*"):
                metadata[meta_elem.tag] = meta_elem.text

            return MedicalRecord(
                id=record_id,
                patient_id=patient_id,
                record_type=record_type,
                content=body_content,
                timestamps=timestamps,
                metadata=metadata
            )
        except ET.ParseError as e:
            raise FileFormatError(f"XML 格式错误: {str(e)}")

    def _detect_record_type_from_string(self, type_str: str) -> RecordType:
        """根据字符串检测病历类型"""
        if not type_str:
            return RecordType.OTHER

        type_str = str(type_str).strip()

        # 直接匹配枚举值
        for record_type in RecordType:
            if record_type.value == type_str or record_type.name == type_str:
                return record_type

        # 关键词匹配
        return self._detect_record_type_from_content(type_str)

    def _detect_record_type_from_content(self, content: str) -> RecordType:
        """根据内容关键词检测病历类型"""
        content = content[:500] if len(content) > 500 else content  # 只看前500字

        type_scores = {}
        for record_type, keywords in self._record_type_keywords.items():
            score = 0
            for keyword in keywords:
                if keyword in content:
                    score += 1
            if score > 0:
                type_scores[record_type] = score

        if type_scores:
            return max(type_scores, key=type_scores.get)
        return RecordType.OTHER

    def _extract_timestamps_from_text(self, content: str) -> list[TimestampInfo]:
        """从文本内容中提取时间戳"""
        import re
        from datetime import datetime

        timestamps = []

        # 匹配常见时间格式
        # 格式1: 2024-01-01 10:00:00
        # 格式2: 2024年1月1日 10时00分
        # 格式3: 2024/01/01 10:00

        patterns = [
            (r"(\d{4}-\d{2}-\d{2}\s+\d{2}:\d{2}:\d{2})", "%Y-%m-%d %H:%M:%S"),
            (r"(\d{4}年\d{1,2}月\d{1,2}日\s+\d{1,2}时\d{1,2}分)", "%Y年%m月%d日 %H时%M分"),
            (r"(\d{4}/\d{2}/\d{2}\s+\d{2}:\d{2})", "%Y/%m/%d %H:%M"),
            (r"(\d{4}-\d{2}-\d{2})", "%Y-%m-%d"),
        ]

        for pattern, _ in patterns:
            matches = re.finditer(pattern, content)
            for match in matches:
                time_str = match.group(1)
                try:
                    if "年" in time_str:
                        dt = datetime.strptime(time_str, "%Y年%m月%d日 %H时%M分")
                    elif "/" in time_str:
                        dt = datetime.strptime(time_str, "%Y/%m/%d %H:%M")
                    elif "-" in time_str and ":" in time_str:
                        dt = datetime.strptime(time_str, "%Y-%m-%d %H:%M:%S")
                    else:
                        dt = datetime.strptime(time_str, "%Y-%m-%d")
                    timestamps.append(TimestampInfo(
                        event_time=dt,
                        record_time=dt
                    ))
                except ValueError:
                    pass

        return timestamps


__all__ = ["EMRParser", "EMRParserError", "FileFormatError", "ParseError"]