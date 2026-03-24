"""
数据验证和边界检查 (Data Validation and Boundary Checks)
对输入病历进行数据验证，检查必填字段、格式正确性、时间逻辑基本合规性
"""

from datetime import datetime
from typing import Optional

from . import MedicalRecord, RecordType, TimestampInfo


class ValidationError(Exception):
    """
    病历数据验证错误

    Attributes:
        field: 验证失败的字段名
        message: 错误描述
        suggestion: 修复建议
    """

    def __init__(
        self,
        message: str,
        field: Optional[str] = None,
        suggestion: Optional[str] = None,
    ):
        self.field = field
        self.suggestion = suggestion
        super().__init__(message)

    def __str__(self) -> str:
        """返回格式化的错误消息"""
        parts = [super().__str__()]
        if self.field:
            parts.insert(0, f"[{self.field}]")
        if self.suggestion:
            parts.append(f"建议: {self.suggestion}")
        return " - ".join(parts)

    def to_dict(self) -> dict:
        """转换为字典格式"""
        return {
            "error": super().__str__(),
            "field": self.field,
            "suggestion": self.suggestion,
        }


def validate_medical_record(record: MedicalRecord) -> list[ValidationError]:
    """
    验证病历数据的基本合规性

    检查项目：
    1. 必填字段检查（id、patient_id、record_type、content）
    2. 时间格式正确性
    3. 时间顺序基本合规（出院不早于入院等）

    Args:
        record: 病历对象

    Returns:
        list[ValidationError]: 验证错误列表（为空表示验证通过）
    """
    errors: list[ValidationError] = []

    # 1. 必填字段检查
    _check_required_fields(record, errors)

    # 2. 内容格式检查
    _check_content_format(record, errors)

    # 3. 时间戳格式检查
    _check_timestamp_formats(record, errors)

    # 4. 时间顺序逻辑检查
    _check_time_order_logic(record, errors)

    return errors


def _check_required_fields(record: MedicalRecord, errors: list[ValidationError]) -> None:
    """检查必填字段"""
    if not record.id or not record.id.strip():
        errors.append(
            ValidationError(
                message="病历 ID 不能为空",
                field="id",
                suggestion="请提供有效的病历唯一标识符",
            )
        )

    if not record.patient_id or not record.patient_id.strip():
        errors.append(
            ValidationError(
                message="患者 ID 不能为空",
                field="patient_id",
                suggestion="请提供有效的患者标识符",
            )
        )

    if record.record_type is None:
        errors.append(
            ValidationError(
                message="病历类型不能为空",
                field="record_type",
                suggestion="请指定病历类型（入院记录/病程记录/手术记录/护理记录/出院小结）",
            )
        )

    if not record.content or not record.content.strip():
        errors.append(
            ValidationError(
                message="病历内容不能为空",
                field="content",
                suggestion="请提供病历正文内容",
            )
        )


def _check_content_format(record: MedicalRecord, errors: list[ValidationError]) -> None:
    """检查内容格式"""
    # 内容长度检查
    if record.content and len(record.content.strip()) < 10:
        errors.append(
            ValidationError(
                message="病历内容过短，可能不完整",
                field="content",
                suggestion="病历内容应至少包含10个字符",
            )
        )

    # 内容长度上限（防止异常大数据）
    if record.content and len(record.content) > 1_000_000:
        errors.append(
            ValidationError(
                message="病历内容过长，可能存在异常",
                field="content",
                suggestion="病历内容不应超过1MB",
            )
        )


def _check_timestamp_formats(record: MedicalRecord, errors: list[ValidationError]) -> None:
    """检查时间戳格式"""
    if not record.timestamps:
        return

    for i, ts in enumerate(record.timestamps):
        # 检查 event_time
        if ts.event_time is None:
            errors.append(
                ValidationError(
                    message=f"第 {i + 1} 个时间戳的 event_time 不能为空",
                    field=f"timestamps[{i}].event_time",
                    suggestion="请提供有效的事件时间",
                )
            )

        # 检查 record_time
        if ts.record_time is None:
            errors.append(
                ValidationError(
                    message=f"第 {i + 1} 个时间戳的 record_time 不能为空",
                    field=f"timestamps[{i}].record_time",
                    suggestion="请提供有效的记录时间",
                )
            )

        # 检查时间是否为未来时间（允许少量误差）
        if ts.event_time and ts.event_time > datetime.now().replace(microsecond=0):
            errors.append(
                ValidationError(
                    message=f"第 {i + 1} 个时间戳的事件时间为未来时间",
                    field=f"timestamps[{i}].event_time",
                    suggestion="请检查时间是否正确",
                )
            )


def _check_time_order_logic(record: MedicalRecord, errors: list[ValidationError]) -> None:
    """检查时间顺序逻辑"""
    if not record.timestamps or len(record.timestamps) < 2:
        return

    # 按 event_time 排序
    sorted_timestamps = sorted(record.timestamps, key=lambda t: t.event_time or datetime.min)

    # 检查是否存在时间倒序（后一事件早于前一事件）
    for i in range(len(sorted_timestamps) - 1):
        current = sorted_timestamps[i]
        next_ts = sorted_timestamps[i + 1]

        if current.event_time and next_ts.event_time:
            # 如果下一个事件时间明显早于当前事件时间（超过1分钟）
            time_diff = (current.event_time - next_ts.event_time).total_seconds()
            if time_diff > 60:
                errors.append(
                    ValidationError(
                        message=f"时间顺序矛盾：'{_format_time(current.event_time)}' 晚于 '{_format_time(next_ts.event_time)}'",
                        field="timestamps",
                        suggestion="请检查事件时间顺序是否正确",
                    )
                )
                break

    # 特定病历类型的时间逻辑检查
    _check_record_type_time_logic(record, errors)


def _check_record_type_time_logic(record: MedicalRecord, errors: list[ValidationError]) -> None:
    """根据病历类型检查特定的时间逻辑"""
    if not record.timestamps:
        return

    # 出院小结：检查出院时间不早于入院时间
    if record.record_type == RecordType.DISCHARGE:
        event_times = [ts.event_time for ts in record.timestamps if ts.event_time]
        if len(event_times) >= 2:
            min_time = min(event_times)
            max_time = max(event_times)
            if (max_time - min_time).total_seconds() < 0:
                errors.append(
                    ValidationError(
                        message="出院时间早于入院时间",
                        field="timestamps",
                        suggestion="请检查入院和出院时间的顺序",
                    )
                )

    # 手术记录：检查手术时间不早于入院时间
    if record.record_type == RecordType.OPERATION:
        event_times = [ts.event_time for ts in record.timestamps if ts.event_time]
        if len(event_times) >= 1:
            admission_hint = None
            operation_time = None

            # 尝试从内容中提取入院和手术时间关键词
            content_lower = record.content.lower() if record.content else ""

            for ts in record.timestamps:
                if ts.event_time:
                    # 检查是否是入院相关时间
                    if "入院" in content_lower or "入院时间" in content_lower:
                        admission_hint = ts.event_time
                    # 检查是否是手术时间
                    if "手术" in content_lower or "术中" in content_lower:
                        operation_time = ts.event_time

            # 如果有明确的时间矛盾
            if admission_hint and operation_time:
                if operation_time < admission_hint:
                    errors.append(
                        ValidationError(
                            message="手术时间早于入院时间",
                            field="timestamps",
                            suggestion="请检查手术记录的时间顺序",
                        )
                    )


def _format_time(dt: datetime) -> str:
    """格式化时间用于错误消息"""
    if dt is None:
        return "未知时间"
    return dt.strftime("%Y-%m-%d %H:%M:%S")


def format_validation_errors(errors: list[ValidationError]) -> str:
    """
    格式化验证错误列表为友好的字符串

    Args:
        errors: 验证错误列表

    Returns:
        str: 格式化的错误消息
    """
    if not errors:
        return "验证通过"

    lines = [f"发现 {len(errors)} 个验证问题：\n"]

    for i, error in enumerate(errors, 1):
        lines.append(f"{i}. {error}")
        if error.suggestion:
            lines.append(f"   {error.suggestion}")
        lines.append("")

    return "\n".join(lines)


__all__ = [
    "ValidationError",
    "validate_medical_record",
    "format_validation_errors",
]