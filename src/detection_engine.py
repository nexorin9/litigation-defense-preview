"""
质疑检测引擎 (Detection Engine)
将病历文本与质疑模式库匹配，输出防御发现列表
"""

import re
from datetime import datetime
from typing import Optional

from . import (
    MedicalRecord,
    DefenseFinding,
    DefenseReport,
    PatternType,
    QuestionPattern,
)
from .pattern_library import PatternLibrary
from .logging_config import get_logger


class DetectionEngine:
    """
    质疑检测引擎

    提供两层匹配：
    1. 规则匹配（关键词精确匹配）
    2. 语义匹配（正则+上下文匹配）
    3. 时间逻辑矛盾检测

    Attributes:
        pattern_library: 质疑模式库
        enable_semantic: 是否启用语义匹配
        enable_time_logic: 是否启用时间逻辑检测
    """

    def __init__(self, pattern_library: Optional[PatternLibrary] = None):
        """
        初始化检测引擎

        Args:
            pattern_library: 质疑模式库，默认创建新实例
        """
        self.pattern_library = pattern_library or PatternLibrary()
        self.enable_semantic = True
        self.enable_time_logic = True
        self.logger = get_logger("detection_engine")

    def keyword_match(self, text: str, pattern: QuestionPattern) -> Optional[tuple[str, int]]:
        """
        关键词精确匹配

        Args:
            text: 待匹配的病历文本
            pattern: 质疑模式

        Returns:
            (匹配的文本片段, 起始位置) 或 None
        """
        text_lower = text.lower()
        for keyword in pattern.keywords:
            keyword_lower = keyword.lower()
            if keyword_lower in text_lower:
                pos = text_lower.find(keyword_lower)
                # 提取包含关键词的完整句子或段落
                matched_text = self._extract_sentence_context(text, pos, len(keyword))
                return (matched_text, pos)
        return None

    def semantic_match(self, text: str, pattern: QuestionPattern) -> list[tuple[str, int]]:
        """
        语义匹配（正则+上下文匹配）

        对于不同类型的质疑模式，使用更复杂的正则表达式进行匹配

        Args:
            text: 待匹配的病历文本
            pattern: 质疑模式

        Returns:
            [(匹配的文本片段, 起始位置), ...]
        """
        matches = []

        if pattern.pattern_type == PatternType.TIME_LOGIC:
            # 时间逻辑矛盾模式 - 使用正则匹配时间表达式
            time_patterns = [
                r'\d{4}[-/年]\d{1,2}[-/月]\d{1,2}[日]?\s*\d{1,2}[时:]\d{1,2}[分]?',
                r'\d{4}[-/年]\d{1,2}[-/月]\d{1,2}[日]?',
            ]
            for tp in time_patterns:
                for match in re.finditer(tp, text):
                    context = self._extract_sentence_context(text, match.start(), match.end() - match.start())
                    matches.append((context, match.start()))

        elif pattern.pattern_type == PatternType.SIGNATURE_MISSING:
            # 签名缺失模式 - 查找缺少签名的声明
            signature_patterns = [
                r'(?:签名|签字|签章)\s*[:：]\s*(?:缺|未|无|缺少|未签)',
                r'(?:缺|未|无)\s*(?:签名|签字)',
            ]
            for sp in signature_patterns:
                for match in re.finditer(sp, text, re.IGNORECASE):
                    context = self._extract_sentence_context(text, match.start(), match.end() - match.start())
                    matches.append((context, match.start()))

        elif pattern.pattern_type == PatternType.MODIFICATION_IRREGULAR:
            # 修改不规范模式 - 查找修改痕迹
            mod_patterns = [
                r'(?:修改|改动|变更)\s*(?:未|无|缺少|未注明)',
                r'(?:刮除|涂改|删除)\s*(?:痕迹|迹象)',
                r'(?:双划线|划线)\s*(?:未|无|缺少|未使用)',
            ]
            for mp in mod_patterns:
                for match in re.finditer(mp, text, re.IGNORECASE):
                    context = self._extract_sentence_context(text, match.start(), match.end() - match.start())
                    matches.append((context, match.start()))

        elif pattern.pattern_type == PatternType.CONSENT_DEFECT:
            # 知情同意缺陷模式 - 查找知情同意相关缺失
            consent_patterns = [
                r'(?:知情|同意)\s*(?:缺|未|无|缺少|未签)',
                r'(?:风险告知|告知)\s*(?:缺|未|无|缺少)',
            ]
            for cp in consent_patterns:
                for match in re.finditer(cp, text, re.IGNORECASE):
                    context = self._extract_sentence_context(text, match.start(), match.end() - match.start())
                    matches.append((context, match.start()))

        elif pattern.pattern_type == PatternType.DIAGNOSIS_INSUFFICIENT:
            # 诊断依据不足模式 - 查找诊断与检查结果不一致
            diag_patterns = [
                r'(?:诊断|临床诊断|病理诊断)\s*(?:与|和)\s*(?:不符|不一致|矛盾)',
                r'(?:诊断|主要诊断)\s*(?:缺少|缺乏|不足)\s*(?:依据|支持)',
            ]
            for dp in diag_patterns:
                for match in re.finditer(dp, text, re.IGNORECASE):
                    context = self._extract_sentence_context(text, match.start(), match.end() - match.start())
                    matches.append((context, match.start()))

        elif pattern.pattern_type == PatternType.TREATMENT_IRREGULAR:
            # 诊疗不规范模式 - 查找违反诊疗规范的情况
            treat_patterns = [
                r'(?:未按规定|未按医嘱|未执行)\s*(?:医嘱|治疗)',
                r'(?:缺少|缺乏|不足)\s*(?:病原学|依据|支持)',
            ]
            for tp in treat_patterns:
                for match in re.finditer(tp, text, re.IGNORECASE):
                    context = self._extract_sentence_context(text, match.start(), match.end() - match.start())
                    matches.append((context, match.start()))

        elif pattern.pattern_type == PatternType.DOCUMENT_INCOMPLETE:
            # 病历不完整模式 - 查找缺少必要记录的情况
            doc_patterns = [
                r'(?:缺少|缺|未记载|未记录)\s*(?:主诉|病史|体征|医嘱|记录)',
            ]
            for dp in doc_patterns:
                for match in re.finditer(dp, text, re.IGNORECASE):
                    context = self._extract_sentence_context(text, match.start(), match.end() - match.start())
                    matches.append((context, match.start()))

        return matches

    def time_logic_check(self, record: MedicalRecord) -> list[DefenseFinding]:
        """
        时间逻辑矛盾检测

        检测病历中的时间逻辑问题，如：
        - 手术时间早于入院时间
        - 出院时间早于最后医嘱时间
        - 死亡时间早于最后抢救时间

        Args:
            record: 病历对象

        Returns:
            DefenseFinding 列表
        """
        findings = []

        if not record.timestamps:
            return findings

        # 提取所有时间点
        timestamps = sorted(record.timestamps, key=lambda t: t.event_time if t.event_time else datetime.min)

        if len(timestamps) < 2:
            return findings

        # 检查时间顺序矛盾
        for i in range(len(timestamps) - 1):
            current = timestamps[i]
            next_ts = timestamps[i + 1]

            if not current.event_time or not next_ts.event_time:
                continue

            # 出院时间早于入院时间
            if current.event_time > next_ts.event_time:
                finding = DefenseFinding(
                    pattern_id="time_check_001",
                    matched_text=f"时间顺序矛盾：{current.event_time} > {next_ts.event_time}",
                    question_angle="病历中记录的时间顺序存在逻辑矛盾",
                    defense_suggestion="核实时间记录的准确性，提供相关客观证据（如入院手续时间、手术室安排记录等）证明时间线的正确性。",
                    severity=4,
                    location=f"timestamps[{i}]"
                )
                findings.append(finding)

        # 特定时间逻辑检查
        content_lower = record.content.lower()

        # 检查手术时间是否早于入院（通过关键词上下文判断）
        surgery_time_patterns = [
            r'手术[时分]*(?:间|)\s*[:：]\s*(\d{4}[-/年]\d{1,2}[-/月]\d{1,2}[日]?\s*\d{1,2}[时:]?\d{0,2})',
            r'(\d{4}[-/年]\d{1,2}[-/月]\d{1,2}[日]?\s*\d{1,2}[时:]?\d{0,2})\s*进行\s*手术',
        ]

        admission_time_patterns = [
            r'入院[时分]*(?:间|)\s*[:：]\s*(\d{4}[-/年]\d{1,2}[-/月]\d{1,2}[日]?\s*\d{1,2}[时:]?\d{0,2})',
            r'(\d{4}[-/年]\d{1,2}[-/月]\d{1,2}[日]?\s*\d{1,2}[时:]?\d{0,2})\s*入院',
        ]

        surgery_time = self._extract_time_from_content(record.content, surgery_time_patterns)
        admission_time = self._extract_time_from_content(record.content, admission_time_patterns)

        if surgery_time and admission_time:
            if surgery_time < admission_time:
                finding = DefenseFinding(
                    pattern_id="time_001",
                    matched_text=f"手术时间 {surgery_time} 早于入院时间 {admission_time}",
                    question_angle="手术开始时间早于患者入院时间，存在时间逻辑矛盾",
                    defense_suggestion="核实手术安排记录，确认是否存在患者先入院后手术的正常流程，补充相关时间节点证明材料。",
                    severity=5,
                    location="content"
                )
                findings.append(finding)

        # 检查死亡时间与抢救时间矛盾
        if '死亡' in content_lower or '去世' in content_lower:
            death_time_pattern = r'(?:死亡|去世)[时分]*(?:间|)\s*[:：]\s*(\d{4}[-/年]\d{1,2}[-/月]\d{1,2}[日]?\s*\d{1,2}[时:]?\d{0,2})'
            rescue_time_pattern = r'(?:最后|最终)?(?:抢救)[时分]*(?:间|)\s*[:：]\s*(\d{4}[-/年]\d{1,2}[-/月]\d{1,2}[日]?\s*\d{1,2}[时:]?\d{0,2})'

            death_time = self._extract_single_time(record.content, death_time_pattern)
            rescue_time = self._extract_single_time(record.content, rescue_time_pattern)

            if death_time and rescue_time and rescue_time > death_time:
                finding = DefenseFinding(
                    pattern_id="time_006",
                    matched_text=f"死亡时间 {death_time} 早于最后抢救时间 {rescue_time}",
                    question_angle="死亡时间早于最后抢救时间，时间记录存在矛盾",
                    defense_suggestion="提供完整的抢救记录和死亡证明，说明时间记录的具体依据和先后顺序。",
                    severity=5,
                    location="content"
                )
                findings.append(finding)

        return findings

    def detect(self, record: MedicalRecord) -> list[DefenseFinding]:
        """
        检测病历中的所有质疑点

        综合使用关键词匹配、语义匹配和时间逻辑检测

        Args:
            record: 病历对象

        Returns:
            DefenseFinding 列表
        """
        self.logger.debug(f"开始检测病历: {record.id}")
        all_findings: list[DefenseFinding] = []

        # 1. 规则匹配 - 遍历所有质疑模式
        for pattern in self.pattern_library.patterns:
            # 关键词匹配
            match_result = self.keyword_match(record.content, pattern)
            if match_result:
                matched_text, pos = match_result
                finding = DefenseFinding(
                    pattern_id=pattern.id,
                    matched_text=matched_text,
                    question_angle=pattern.description,
                    defense_suggestion=pattern.defense_suggestion,
                    severity=pattern.severity,
                    location=f"pos_{pos}"
                )
                all_findings.append(finding)
                continue

            # 语义匹配（如果启用）
            if self.enable_semantic:
                semantic_matches = self.semantic_match(record.content, pattern)
                for matched_text, pos in semantic_matches:
                    # 避免重复添加相同的发现
                    if not self._is_duplicate_finding(all_findings, pattern.id, matched_text):
                        finding = DefenseFinding(
                            pattern_id=pattern.id,
                            matched_text=matched_text,
                            question_angle=pattern.description,
                            defense_suggestion=pattern.defense_suggestion,
                            severity=pattern.severity,
                            location=f"pos_{pos}"
                        )
                        all_findings.append(finding)

        # 2. 时间逻辑检测（如果启用）
        if self.enable_time_logic:
            time_findings = self.time_logic_check(record)
            for finding in time_findings:
                if not self._is_duplicate_finding(all_findings, finding.pattern_id, finding.matched_text):
                    all_findings.append(finding)

        # 3. 按严重程度排序
        all_findings.sort(key=lambda f: f.severity, reverse=True)

        return all_findings

    def detect_and_report(self, record: MedicalRecord, analysis_mode: str = "rule_only") -> DefenseReport:
        """
        检测并生成防御报告

        Args:
            record: 病历对象
            analysis_mode: 分析模式（"rule_only" 或 "rule_with_llm"）

        Returns:
            DefenseReport 对象
        """
        self.logger.debug(f"开始检测病历: {record.id}, 模式: {analysis_mode}")
        findings = self.detect(record)
        self.logger.info(f"病历 {record.id} 检测完成，发现 {len(findings)} 个问题")

        # 计算风险评分
        overall_risk_score = self._calculate_risk_score(findings)

        # 生成摘要
        summary = self._generate_summary(findings, overall_risk_score)

        report = DefenseReport(
            record_id=record.id,
            findings=findings,
            overall_risk_score=overall_risk_score,
            summary=summary,
            analysis_mode=analysis_mode
        )

        return report

    def _calculate_risk_score(self, findings: list[DefenseFinding]) -> float:
        """
        计算整体风险评分

        使用 severity 加权平均（0-100分制）

        Args:
            findings: 防御发现列表

        Returns:
            风险评分（0-100）
        """
        if not findings:
            return 0.0

        total_score = sum(f.severity * 20 for f in findings)
        count = len(findings)

        # 如果有严重程度为5的问题，提高评分
        max_severity = max(f.severity for f in findings)
        if max_severity == 5:
            total_score = max(total_score, 80)

        return round(total_score / count, 1)

    def _generate_summary(self, findings: list[DefenseFinding], risk_score: float) -> str:
        """
        生成报告摘要

        Args:
            findings: 防御发现列表
            risk_score: 风险评分

        Returns:
            摘要文本
        """
        if not findings:
            return "未发现明显的诉讼风险点。"

        high_severity_count = len([f for f in findings if f.severity >= 4])
        medium_severity_count = len([f for f in findings if f.severity == 3])
        low_severity_count = len([f for f in findings if f.severity < 3])

        summary_parts = [
            f"共发现 {len(findings)} 个潜在风险点",
            f"其中高危 {high_severity_count} 个",
            f"中危 {medium_severity_count} 个",
            f"低危 {low_severity_count} 个",
            f"整体风险评分: {risk_score}/100"
        ]

        return "；".join(summary_parts)

    def _extract_sentence_context(self, text: str, start: int, length: int) -> str:
        """
        提取包含关键词的上下文句子

        Args:
            text: 原始文本
            start: 关键词起始位置
            length: 关键词长度

        Returns:
            包含关键词的上下文文本
        """
        # 向前查找句子开始
        sentence_start = start
        while sentence_start > 0 and text[sentence_start - 1] not in '。！？\n':
            sentence_start -= 1

        # 向后查找句子结束
        sentence_end = start + length
        while sentence_end < len(text) and text[sentence_end] not in '。！？\n':
            sentence_end += 1

        # 包含句子结束标点
        if sentence_end < len(text):
            sentence_end += 1

        return text[sentence_start:sentence_end].strip()

    def _extract_time_from_content(self, content: str, patterns: list[str]) -> Optional[datetime]:
        """
        从内容中提取时间（使用多个正则模式）

        Args:
            content: 文本内容
            patterns: 正则表达式列表

        Returns:
            提取的时间或 None
        """
        for pattern in patterns:
            match = re.search(pattern, content)
            if match:
                time_str = match.group(1) if match.groups() else match.group(0)
                parsed_time = self._parse_chinese_datetime(time_str)
                if parsed_time:
                    return parsed_time
        return None

    def _extract_single_time(self, content: str, pattern: str) -> Optional[datetime]:
        """
        从内容中提取单个时间

        Args:
            content: 文本内容
            pattern: 正则表达式

        Returns:
            提取的时间或 None
        """
        match = re.search(pattern, content)
        if match:
            time_str = match.group(1) if match.groups() else match.group(0)
            return self._parse_chinese_datetime(time_str)
        return None

    def _parse_chinese_datetime(self, time_str: str) -> Optional[datetime]:
        """
        解析中文时间格式

        Args:
            time_str: 时间字符串

        Returns:
            datetime 对象或 None
        """
        time_str = time_str.strip()

        # 尝试多种格式
        formats = [
            '%Y-%m-%d %H:%M:%S',
            '%Y-%m-%d %H:%M',
            '%Y-%m-%d',
            '%Y/%m/%d %H:%M:%S',
            '%Y/%m/%d %H:%M',
            '%Y/%m/%d',
            '%Y年%m月%d日 %H时%M分',
            '%Y年%m月%d日 %H时',
            '%Y年%m月%d日',
        ]

        for fmt in formats:
            try:
                return datetime.strptime(time_str, fmt)
            except ValueError:
                continue

        return None

    def _is_duplicate_finding(self, findings: list[DefenseFinding],
                              pattern_id: str, matched_text: str) -> bool:
        """
        检查是否重复发现

        Args:
            findings: 已有的发现列表
            pattern_id: 模式ID
            matched_text: 匹配的文本

        Returns:
            是否重复
        """
        for finding in findings:
            if finding.pattern_id == pattern_id:
                # 如果匹配的文本相似（超过50%重叠），认为是重复
                if self._text_similarity(finding.matched_text, matched_text) > 0.5:
                    return True
        return False

    def _text_similarity(self, text1: str, text2: str) -> float:
        """
        计算两个文本的相似度（简单实现）

        Args:
            text1: 文本1
            text2: 文本2

        Returns:
            相似度（0-1）
        """
        if not text1 or not text2:
            return 0.0

        # 简单计算：共同字符数 / 最大长度
        set1 = set(text1)
        set2 = set(text2)
        intersection = len(set1 & set2)
        union = len(set1 | set2)

        return intersection / union if union > 0 else 0.0


__all__ = ["DetectionEngine"]