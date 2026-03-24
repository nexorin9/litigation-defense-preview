"""
病历诉讼防御预检 (Medical Record Litigation Defense Preview)
核心数据模型
"""

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Optional


class RecordType(Enum):
    """病历类型枚举"""
    ADMISSION = "入院记录"
    COURSE = "病程记录"
    OPERATION = "手术记录"
    NURSING = "护理记录"
    DISCHARGE = "出院小结"
    OTHER = "其他"


class PatternType(Enum):
    """质疑模式类型枚举"""
    TIME_LOGIC = "时间逻辑矛盾"
    SIGNATURE_MISSING = "签名缺失"
    MODIFICATION_IRREGULAR = "修改不规范"
    CONSENT_DEFECT = "知情同意缺陷"
    DIAGNOSIS_INSUFFICIENT = "诊断依据不足"
    TREATMENT_IRREGULAR = "诊疗不规范"
    DOCUMENT_INCOMPLETE = "病历不完整"
    OTHER = "其他"


@dataclass
class TimestampInfo:
    """时间戳信息"""
    event_time: datetime
    record_time: datetime
    recorded_by: Optional[str] = None

    def to_dict(self) -> dict:
        return {
            "event_time": self.event_time.isoformat() if isinstance(self.event_time, datetime) else self.event_time,
            "record_time": self.record_time.isoformat() if isinstance(self.record_time, datetime) else self.record_time,
            "recorded_by": self.recorded_by
        }


@dataclass
class MedicalRecord:
    """
    病历数据模型

    Attributes:
        id: 病历唯一标识符
        patient_id: 患者ID
        record_type: 病历类型（入院记录/病程记录/手术记录/护理记录/出院小结）
        content: 病历文本内容
        timestamps: 时间戳信息列表
        metadata: 附加元数据（如科室、医生等）
    """
    id: str
    patient_id: str
    record_type: RecordType
    content: str
    timestamps: list[TimestampInfo] = field(default_factory=list)
    metadata: dict = field(default_factory=dict)

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "patient_id": self.patient_id,
            "record_type": self.record_type.value if isinstance(self.record_type, RecordType) else self.record_type,
            "content": self.content,
            "timestamps": [ts.to_dict() if isinstance(ts, TimestampInfo) else ts for ts in self.timestamps],
            "metadata": self.metadata
        }

    @classmethod
    def from_dict(cls, data: dict) -> "MedicalRecord":
        record_type = data.get("record_type")
        if isinstance(record_type, str):
            record_type = RecordType(record_type)
        timestamps = []
        for ts in data.get("timestamps", []):
            if isinstance(ts, dict):
                event_time = ts.get("event_time")
                if isinstance(event_time, str):
                    event_time = datetime.fromisoformat(event_time.replace("Z", "+00:00"))
                record_time = ts.get("record_time")
                if isinstance(record_time, str):
                    record_time = datetime.fromisoformat(record_time.replace("Z", "+00:00"))
                timestamps.append(TimestampInfo(
                    event_time=event_time,
                    record_time=record_time,
                    recorded_by=ts.get("recorded_by")
                ))
            else:
                timestamps.append(ts)
        return cls(
            id=data["id"],
            patient_id=data["patient_id"],
            record_type=record_type,
            content=data["content"],
            timestamps=timestamps,
            metadata=data.get("metadata", {})
        )


@dataclass
class QuestionPattern:
    """
    质疑模式数据模型

    Attributes:
        id: 模式唯一标识符
        pattern_type: 模式类型（时间逻辑矛盾/签名缺失/修改不规范/知情同意缺陷/诊断依据不足）
        description: 模式描述（对方律师可能提出的质疑角度）
        keywords: 触发关键词列表
        severity: 严重程度（1-5，5为最严重）
        defense_suggestion: 防御建议模板
    """
    id: str
    pattern_type: PatternType
    description: str
    keywords: list[str] = field(default_factory=list)
    severity: int = 3
    defense_suggestion: str = ""

    def __post_init__(self):
        if self.severity < 1 or self.severity > 5:
            raise ValueError("severity must be between 1 and 5")

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "pattern_type": self.pattern_type.value if isinstance(self.pattern_type, PatternType) else self.pattern_type,
            "description": self.description,
            "keywords": self.keywords,
            "severity": self.severity,
            "defense_suggestion": self.defense_suggestion
        }

    @classmethod
    def from_dict(cls, data: dict) -> "QuestionPattern":
        pattern_type = data.get("pattern_type")
        if isinstance(pattern_type, str):
            pattern_type = PatternType(pattern_type)
        return cls(
            id=data["id"],
            pattern_type=pattern_type,
            description=data["description"],
            keywords=data.get("keywords", []),
            severity=data.get("severity", 3),
            defense_suggestion=data.get("defense_suggestion", "")
        )


@dataclass
class DefenseFinding:
    """
    防御发现数据模型

    Attributes:
        pattern_id: 匹配的质疑模式ID
        matched_text: 病历中匹配到的文本片段
        question_angle: 对方律师可能的质疑角度
        defense_suggestion: 防御建议
        severity: 严重程度（1-5）
        location: 匹配位置（行号或字符偏移）
    """
    pattern_id: str
    matched_text: str
    question_angle: str
    defense_suggestion: str
    severity: int = 3
    location: Optional[str] = None

    def to_dict(self) -> dict:
        return {
            "pattern_id": self.pattern_id,
            "matched_text": self.matched_text,
            "question_angle": self.question_angle,
            "defense_suggestion": self.defense_suggestion,
            "severity": self.severity,
            "location": self.location
        }

    @classmethod
    def from_dict(cls, data: dict) -> "DefenseFinding":
        return cls(
            pattern_id=data["pattern_id"],
            matched_text=data["matched_text"],
            question_angle=data["question_angle"],
            defense_suggestion=data["defense_suggestion"],
            severity=data.get("severity", 3),
            location=data.get("location")
        )


@dataclass
class DefenseReport:
    """
    防御报告数据模型

    Attributes:
        record_id: 对应的病历ID
        findings: 防御发现列表
        overall_risk_score: 整体风险评分（0-100）
        summary: 报告摘要
        generated_at: 报告生成时间
        analysis_mode: 分析模式（"rule_only" 或 "rule_with_llm"）
    """
    record_id: str
    findings: list[DefenseFinding] = field(default_factory=list)
    overall_risk_score: float = 0.0
    summary: str = ""
    generated_at: datetime = field(default_factory=datetime.now)
    analysis_mode: str = "rule_only"

    def __post_init__(self):
        """初始化后重新计算风险评分"""
        if self.findings:
            self._recalculate_risk_score()

    def to_dict(self) -> dict:
        return {
            "record_id": self.record_id,
            "findings": [f.to_dict() if isinstance(f, DefenseFinding) else f for f in self.findings],
            "overall_risk_score": self.overall_risk_score,
            "summary": self.summary,
            "generated_at": self.generated_at.isoformat() if isinstance(self.generated_at, datetime) else self.generated_at,
            "analysis_mode": self.analysis_mode
        }

    @classmethod
    def from_dict(cls, data: dict) -> "DefenseReport":
        generated_at = data.get("generated_at")
        if isinstance(generated_at, str):
            generated_at = datetime.fromisoformat(generated_at.replace("Z", "+00:00"))
        findings = []
        for f in data.get("findings", []):
            if isinstance(f, dict):
                findings.append(DefenseFinding.from_dict(f))
            else:
                findings.append(f)
        return cls(
            record_id=data["record_id"],
            findings=findings,
            overall_risk_score=data.get("overall_risk_score", 0.0),
            summary=data.get("summary", ""),
            generated_at=generated_at or datetime.now(),
            analysis_mode=data.get("analysis_mode", "rule_only")
        )

    def add_finding(self, finding: DefenseFinding) -> None:
        """添加防御发现并重新计算风险评分"""
        self.findings.append(finding)
        self._recalculate_risk_score()

    def _recalculate_risk_score(self) -> None:
        """根据发现列表重新计算整体风险评分"""
        if not self.findings:
            self.overall_risk_score = 0.0
            return
        # 严重程度加权平均 × 20（最高5分 × 20 = 100分制）
        total_weight = sum(f.severity * 20 for f in self.findings)
        count = len(self.findings)
        self.overall_risk_score = round(total_weight / count, 1)

    def get_high_severity_findings(self, threshold: int = 4) -> list[DefenseFinding]:
        """获取高于阈值严重程度的发现"""
        return [f for f in self.findings if f.severity >= threshold]

    def sort_findings_by_severity(self, descending: bool = True) -> list[DefenseFinding]:
        """按严重程度排序发现列表（返回排序后的新列表，不修改原列表）"""
        return sorted(self.findings, key=lambda f: f.severity, reverse=descending)

    def get_top_findings(self, n: int = 3) -> list[DefenseFinding]:
        """获取前 N 个最严重的发现（按严重程度降序）"""
        sorted_findings = self.sort_findings_by_severity(descending=True)
        return sorted_findings[:n]


__all__ = [
    "RecordType",
    "PatternType",
    "TimestampInfo",
    "MedicalRecord",
    "QuestionPattern",
    "DefenseFinding",
    "DefenseReport",
    "DetectionEngine",
    "LLMQuestionGenerator",
    "LLMAPIError",
    "ValidationError",
    "validate_medical_record",
    "format_validation_errors",
    "BatchAnalyzer",
    "BatchReport",
    "BatchAnalysisResult",
]
