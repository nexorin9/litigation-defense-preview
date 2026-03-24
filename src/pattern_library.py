"""
质疑模式库 (Question Pattern Library)
包含医疗诉讼中常见的病历质疑点规则集
"""

import re
from typing import Optional

from . import PatternType, QuestionPattern


class PatternLibrary:
    """
    质疑模式库

    包含预定义的质疑模式，用于检测病历中的潜在诉讼风险点。
    支持模式添加、查询和匹配。
    """

    def __init__(self):
        """初始化质疑模式库"""
        self.patterns: list[QuestionPattern] = []
        self._initialize_default_patterns()

    def _initialize_default_patterns(self) -> None:
        """初始化默认质疑模式库"""
        # ========== 时间逻辑矛盾质疑模式 ==========

        self.patterns.append(QuestionPattern(
            id="time_001",
            pattern_type=PatternType.TIME_LOGIC,
            description="手术开始时间早于患者入院时间",
            keywords=["手术", "开始时间", "入院", "术前"],
            severity=5,
            defense_suggestion="核实手术安排记录，确认是否存在患者先入院后手术的正常流程，补充相关时间节点证明材料。"
        ))

        self.patterns.append(QuestionPattern(
            id="time_002",
            pattern_type=PatternType.TIME_LOGIC,
            description="手术记录时间早于术前讨论时间",
            keywords=["手术", "记录", "讨论", "术前"],
            severity=4,
            defense_suggestion="说明手术记录的补写时间与实际手术时间的差异，提供手术室安排记录作为佐证。"
        ))

        self.patterns.append(QuestionPattern(
            id="time_003",
            pattern_type=PatternType.TIME_LOGIC,
            description="病程记录时间早于患者入院时间",
            keywords=["病程记录", "入院", "时间"],
            severity=4,
            defense_suggestion="核实入院时间登记是否存在笔误，补充入院手续单据证明实际入院时间。"
        ))

        self.patterns.append(QuestionPattern(
            id="time_004",
            pattern_type=PatternType.TIME_LOGIC,
            description="出院时间早于最后医嘱时间",
            keywords=["出院", "医嘱", "时间"],
            severity=3,
            defense_suggestion="说明出院医嘱的执行时间节点，提供离院手续办理时间证明。"
        ))

        self.patterns.append(QuestionPattern(
            id="time_005",
            pattern_type=PatternType.TIME_LOGIC,
            description="护理记录时间与病程记录时间存在矛盾",
            keywords=["护理记录", "病程记录", "时间", "矛盾"],
            severity=3,
            defense_suggestion="核对护理交接班记录，确认时间记录口径是否一致，补充客观时间证据。"
        ))

        self.patterns.append(QuestionPattern(
            id="time_006",
            pattern_type=PatternType.TIME_LOGIC,
            description="死亡时间早于最后抢救时间",
            keywords=["死亡", "抢救", "时间"],
            severity=5,
            defense_suggestion="提供完整的抢救记录和死亡证明，说明时间记录的具体依据和先后顺序。"
        ))

        self.patterns.append(QuestionPattern(
            id="time_007",
            pattern_type=PatternType.TIME_LOGIC,
            description="检查报告时间晚于手术时间",
            keywords=["检查", "报告", "手术", "时间"],
            severity=3,
            defense_suggestion="说明检查报告的出具和归档流程，提供检查设备日志证明报告生成时间。"
        ))

        self.patterns.append(QuestionPattern(
            id="time_008",
            pattern_type=PatternType.TIME_LOGIC,
            description="医嘱开具时间早于医生到达时间",
            keywords=["医嘱", "医生", "到达", "时间"],
            severity=4,
            defense_suggestion="核实医生会诊记录和签到记录，确认是否存在远程下达医嘱的合理场景。"
        ))

        # ========== 签名缺失质疑模式 ==========

        self.patterns.append(QuestionPattern(
            id="sig_001",
            pattern_type=PatternType.SIGNATURE_MISSING,
            description="入院记录缺少主治医师签名",
            keywords=["入院记录", "主治医师", "签名", "缺"],
            severity=4,
            defense_suggestion="补充主治医师补签声明，说明当时未及时签名的原因（如紧急抢救等），并提供相关证明。"
        ))

        self.patterns.append(QuestionPattern(
            id="sig_002",
            pattern_type=PatternType.SIGNATURE_MISSING,
            description="手术同意书缺少患者或家属签名",
            keywords=["手术同意书", "患者", "家属", "签名", "缺"],
            severity=5,
            defense_suggestion="提供当时口头同意的见证人证言，或当时的录音录像资料作为补充证明。"
        ))

        self.patterns.append(QuestionPattern(
            id="sig_003",
            pattern_type=PatternType.SIGNATURE_MISSING,
            description="病程记录缺少上级医师查房签名",
            keywords=["病程记录", "上级医师", "查房", "签名", "缺"],
            severity=3,
            defense_suggestion="补充上级医师补签声明，说明查房事实和未及时签名的原因。"
        ))

        self.patterns.append(QuestionPattern(
            id="sig_004",
            pattern_type=PatternType.SIGNATURE_MISSING,
            description="输血同意书缺少经治医师签名",
            keywords=["输血同意书", "经治医师", "签名", "缺"],
            severity=4,
            defense_suggestion="核实当时经治医师的在岗情况，提供输血前评估记录作为补充证据。"
        ))

        self.patterns.append(QuestionPattern(
            id="sig_005",
            pattern_type=PatternType.SIGNATURE_MISSING,
            description="特殊检查知情同意书缺少医师签名",
            keywords=["知情同意书", "特殊检查", "医师", "签名", "缺"],
            severity=4,
            defense_suggestion="补充医师补签声明，并提供检查前患者知情确认的客观记录。"
        ))

        self.patterns.append(QuestionPattern(
            id="sig_006",
            pattern_type=PatternType.SIGNATURE_MISSING,
            description="死亡讨论记录缺少参与讨论人员签名",
            keywords=["死亡讨论", "讨论人员", "签名", "缺"],
            severity=3,
            defense_suggestion="补充参与人员补签声明，说明讨论事实和时间线。"
        ))

        self.patterns.append(QuestionPattern(
            id="sig_007",
            pattern_type=PatternType.SIGNATURE_MISSING,
            description="会诊记录缺少会诊医师签名",
            keywords=["会诊记录", "会诊医师", "签名", "缺"],
            severity=3,
            defense_suggestion="联系会诊医师补签，或提供会诊医师当时的在岗记录作为证明。"
        ))

        # ========== 修改不规范质疑模式 ==========

        self.patterns.append(QuestionPattern(
            id="mod_001",
            pattern_type=PatternType.MODIFICATION_IRREGULAR,
            description="病历修改未注明修改时间和修改人",
            keywords=["修改", "病历", "未注明", "修改人", "时间"],
            severity=4,
            defense_suggestion="说明当时的电子病历系统设置情况，提供系统日志证明修改记录的完整性。"
        ))

        self.patterns.append(QuestionPattern(
            id="mod_002",
            pattern_type=PatternType.MODIFICATION_IRREGULAR,
            description="病历修改未使用双划线保留原记录",
            keywords=["修改", "双划线", "原记录", "未使用"],
            severity=3,
            defense_suggestion="说明当时采用的是电子病历系统修改功能，传统手写修改规范不适用。"
        ))

        self.patterns.append(QuestionPattern(
            id="mod_003",
            pattern_type=PatternType.MODIFICATION_IRREGULAR,
            description="关键诊疗记录修改后未重新签名",
            keywords=["修改", "诊疗记录", "重新签名", "关键"],
            severity=4,
            defense_suggestion="补充相关医师对修改后内容的确认签名，说明修改内容的真实性和必要性。"
        ))

        self.patterns.append(QuestionPattern(
            id="mod_004",
            pattern_type=PatternType.MODIFICATION_IRREGULAR,
            description="病历内容存在刮除或涂改痕迹",
            keywords=["刮除", "涂改", "修改", "痕迹"],
            severity=5,
            defense_suggestion="提供病历原件进行笔迹鉴定，说明修改内容的真实性，提供当时正确版本的备份。"
        ))

        self.patterns.append(QuestionPattern(
            id="mod_005",
            pattern_type=PatternType.MODIFICATION_IRREGULAR,
            description="电子病历修改未保留修改痕迹",
            keywords=["电子病历", "修改痕迹", "未保留"],
            severity=3,
            defense_suggestion="联系信息系统工程师，说明系统的修改留痕功能配置和日志记录情况。"
        ))

        # ========== 知情同意质疑模式 ==========

        self.patterns.append(QuestionPattern(
            id="con_001",
            pattern_type=PatternType.CONSENT_DEFECT,
            description="手术同意书缺少手术风险告知内容",
            keywords=["手术同意书", "风险告知", "缺少", "知情"],
            severity=5,
            defense_suggestion="提供当时的风险告知书面材料或录音录像，证明患者已充分了解手术风险。"
        ))

        self.patterns.append(QuestionPattern(
            id="con_002",
            pattern_type=PatternType.CONSENT_DEFECT,
            description="特殊检查同意书缺少检查目的和风险说明",
            keywords=["特殊检查", "同意书", "目的", "风险", "知情"],
            severity=4,
            defense_suggestion="提供检查前的评估记录和口头告知记录，证明患者对检查内容的知情。"
        ))

        self.patterns.append(QuestionPattern(
            id="con_003",
            pattern_type=PatternType.CONSENT_DEFECT,
            description="输血同意书缺少输血风险告知",
            keywords=["输血", "同意书", "风险", "告知", "知情"],
            severity=5,
            defense_suggestion="提供当时的输血前谈话记录和签字确认单，证明患者知情同意。"
        ))

        self.patterns.append(QuestionPattern(
            id="con_004",
            pattern_type=PatternType.CONSENT_DEFECT,
            description="麻醉知情同意书缺少麻醉方式选择说明",
            keywords=["麻醉", "知情同意", "方式", "选择"],
            severity=4,
            defense_suggestion="提供麻醉前访视记录和患者选择的确认签字，证明患者参与了麻醉方式的选择。"
        ))

        self.patterns.append(QuestionPattern(
            id="con_005",
            pattern_type=PatternType.CONSENT_DEFECT,
            description="病危通知书缺少家属签收确认",
            keywords=["病危通知书", "家属", "签收", "确认"],
            severity=4,
            defense_suggestion="提供当时通知家属的记录（如电话记录、短信等），说明已及时履行告知义务。"
        ))

        self.patterns.append(QuestionPattern(
            id="con_006",
            pattern_type=PatternType.CONSENT_DEFECT,
            description="自费项目知情同意书缺少患者选择确认",
            keywords=["自费项目", "知情同意", "选择", "确认"],
            severity=3,
            defense_suggestion="提供费用清单和患者确认使用自费项目的签字记录，证明患者知情并自主选择。"
        ))

        self.patterns.append(QuestionPattern(
            id="con_007",
            pattern_type=PatternType.CONSENT_DEFECT,
            description="临床试验知情同意书缺少完整签署日期",
            keywords=["临床试验", "知情同意", "签署日期", "缺"],
            severity=3,
            defense_suggestion="补充研究者对签署日期的说明，提供筛选日志证明知情同意的时间线。"
        ))

        # ========== 诊断依据不足质疑模式 ==========

        self.patterns.append(QuestionPattern(
            id="diag_001",
            pattern_type=PatternType.DIAGNOSIS_INSUFFICIENT,
            description="主要诊断缺少相应的检查结果支持",
            keywords=["主要诊断", "检查结果", "支持", "不足"],
            severity=5,
            defense_suggestion="提供检查报告单原件，核对报告时间与诊断时间的逻辑关系，说明诊断依据的合理性。"
        ))

        self.patterns.append(QuestionPattern(
            id="diag_002",
            pattern_type=PatternType.DIAGNOSIS_INSUFFICIENT,
            description="手术前后诊断不符",
            keywords=["手术前", "手术后", "诊断", "不符"],
            severity=4,
            defense_suggestion="提供术中发现记录，说明术中情况与术前诊断的差异及手术方案调整的合理性。"
        ))

        self.patterns.append(QuestionPattern(
            id="diag_003",
            pattern_type=PatternType.DIAGNOSIS_INSUFFICIENT,
            description="病理诊断与临床诊断不一致",
            keywords=["病理诊断", "临床诊断", "不一致"],
            severity=5,
            defense_suggestion="提供病理报告和临床讨论记录，说明临床诊断的依据和病理结果对治疗方案的影响。"
        ))

        self.patterns.append(QuestionPattern(
            id="diag_004",
            pattern_type=PatternType.DIAGNOSIS_INSUFFICIENT,
            description="诊断缺少必要的症状和体征记录",
            keywords=["诊断", "症状", "体征", "缺少", "依据"],
            severity=4,
            defense_suggestion="补充入院时的详细查体记录，说明当时已观察到的症状和体征支持该诊断。"
        ))

        self.patterns.append(QuestionPattern(
            id="diag_005",
            pattern_type=PatternType.DIAGNOSIS_INSUFFICIENT,
            description="院内感染诊断缺少病原学依据",
            keywords=["院内感染", "病原学", "依据", "诊断"],
            severity=4,
            defense_suggestion="提供感染部位标本培养结果，或说明经验性抗菌药物治疗的合理性依据。"
        ))

        self.patterns.append(QuestionPattern(
            id="diag_006",
            pattern_type=PatternType.DIAGNOSIS_INSUFFICIENT,
            description="死亡诊断缺少尸检或充分临床依据",
            keywords=["死亡诊断", "尸检", "临床依据", "不足"],
            severity=4,
            defense_suggestion="提供详细的临床死亡讨论记录，说明根据临床症状、体征和检查结果得出的死亡原因。"
        ))

        self.patterns.append(QuestionPattern(
            id="diag_007",
            pattern_type=PatternType.DIAGNOSIS_INSUFFICIENT,
            description="诊断证明书内容与病历记录不一致",
            keywords=["诊断证明书", "病历", "不一致", "矛盾"],
            severity=4,
            defense_suggestion="核对诊断证明书的出具时间和内容，提供病历记录作为原始依据进行核对。"
        ))

        # ========== 诊疗不规范质疑模式 ==========

        self.patterns.append(QuestionPattern(
            id="treat_001",
            pattern_type=PatternType.TREATMENT_IRREGULAR,
            description="医嘱开具后未在规定时间内执行",
            keywords=["医嘱", "执行", "时间", "未按规定"],
            severity=3,
            defense_suggestion="提供护理执行记录和交班记录，说明紧急情况下的执行时间调整原因。"
        ))

        self.patterns.append(QuestionPattern(
            id="treat_002",
            pattern_type=PatternType.TREATMENT_IRREGULAR,
            description="抗菌药物使用未提供病原学依据",
            keywords=["抗菌药物", "病原学", "依据", "使用"],
            severity=4,
            defense_suggestion="提供临床药师的会诊意见，说明经验性用药的合理性依据。"
        ))

        self.patterns.append(QuestionPattern(
            id="treat_003",
            pattern_type=PatternType.TREATMENT_IRREGULAR,
            description="护理级别与患者病情不符",
            keywords=["护理级别", "病情", "不符", "护理"],
            severity=3,
            defense_suggestion="提供护理评估记录，说明根据患者病情变化调整护理级别的依据。"
        ))

        self.patterns.append(QuestionPattern(
            id="treat_004",
            pattern_type=PatternType.TREATMENT_IRREGULAR,
            description="营养支持医嘱与患者营养评估不符",
            keywords=["营养支持", "营养评估", "不符", "医嘱"],
            severity=3,
            defense_suggestion="提供营养科会诊记录和营养评估量表，说明营养支持方案的制定依据。"
        ))

        # ========== 病历不完整质疑模式 ==========

        self.patterns.append(QuestionPattern(
            id="doc_001",
            pattern_type=PatternType.DOCUMENT_INCOMPLETE,
            description="入院记录缺少患者主诉",
            keywords=["入院记录", "主诉", "缺少"],
            severity=4,
            defense_suggestion="提供门诊病历或急诊记录作为补充，核实主诉内容的完整性。"
        ))

        self.patterns.append(QuestionPattern(
            id="doc_002",
            pattern_type=PatternType.DOCUMENT_INCOMPLETE,
            description="手术记录缺少术后患者状态描述",
            keywords=["手术记录", "术后", "状态", "缺少"],
            severity=3,
            defense_suggestion="提供麻醉恢复记录和手术室护理记录作为补充，证明术后患者状态观察的完整性。"
        ))

        self.patterns.append(QuestionPattern(
            id="doc_003",
            pattern_type=PatternType.DOCUMENT_INCOMPLETE,
            description="出院小结缺少出院医嘱详细说明",
            keywords=["出院小结", "出院医嘱", "缺少", "详细"],
            severity=3,
            defense_suggestion="提供出院带药处方和用药指导单作为补充，说明出院后用药和注意事项已告知患者。"
        ))

        self.patterns.append(QuestionPattern(
            id="doc_004",
            pattern_type=PatternType.DOCUMENT_INCOMPLETE,
            description="抢救记录缺少抢救用药记录",
            keywords=["抢救记录", "抢救用药", "缺少"],
            severity=4,
            defense_suggestion="提供用药医嘱单和护理执行记录，核对抢救用药的完整时间线。"
        ))

        self.patterns.append(QuestionPattern(
            id="doc_005",
            pattern_type=PatternType.DOCUMENT_INCOMPLETE,
            description="交接班记录缺少重要病情变化记录",
            keywords=["交接班", "病情变化", "缺少", "记录"],
            severity=3,
            defense_suggestion="提供详细的重症护理记录和交班备忘录，说明交接班内容的完整性。"
        ))

    def add_pattern(self, pattern: QuestionPattern) -> None:
        """
        添加质疑模式到库中

        Args:
            pattern: 要添加的质疑模式
        """
        self.patterns.append(pattern)

    def get_by_type(self, pattern_type: PatternType) -> list[QuestionPattern]:
        """
        获取指定类型的质疑模式

        Args:
            pattern_type: 质疑模式类型

        Returns:
            符合类型的质疑模式列表
        """
        return [p for p in self.patterns if p.pattern_type == pattern_type]

    def get_by_id(self, pattern_id: str) -> Optional[QuestionPattern]:
        """
        根据ID获取质疑模式

        Args:
            pattern_id: 质疑模式ID

        Returns:
            找到的质疑模式，未找到返回None
        """
        for pattern in self.patterns:
            if pattern.id == pattern_id:
                return pattern
        return None

    def match(self, text: str, pattern_type: Optional[PatternType] = None) -> list[tuple[QuestionPattern, int]]:
        """
        在文本中匹配质疑模式

        Args:
            text: 要匹配的文本内容
            pattern_type: 可选，限定只匹配指定类型的模式

        Returns:
            匹配的(质疑模式, 匹配位置)元组列表，按严重程度降序排列
        """
        matches = []
        text_lower = text.lower()

        for pattern in self.patterns:
            # 如果指定了类型，跳过不匹配的类型
            if pattern_type and pattern.pattern_type != pattern_type:
                continue

            # 关键词匹配
            for keyword in pattern.keywords:
                if keyword.lower() in text_lower:
                    # 找到匹配的关键词，记录位置
                    pos = text_lower.find(keyword.lower())
                    matches.append((pattern, pos))
                    break

        # 按严重程度降序排列
        matches.sort(key=lambda x: x[0].severity, reverse=True)
        return matches

    def match_with_context(self, text: str, context_length: int = 50,
                           pattern_type: Optional[PatternType] = None) -> list[tuple[QuestionPattern, str]]:
        """
        在文本中匹配质疑模式，并返回上下文

        Args:
            text: 要匹配的文本内容
            context_length: 上下文长度（前后各取多少字符）
            pattern_type: 可选，限定只匹配指定类型的模式

        Returns:
            匹配的(质疑模式, 上下文文本)元组列表
        """
        matches = []
        text_lower = text.lower()

        for pattern in self.patterns:
            if pattern_type and pattern.pattern_type != pattern_type:
                continue

            for keyword in pattern.keywords:
                keyword_lower = keyword.lower()
                if keyword_lower in text_lower:
                    pos = text_lower.find(keyword_lower)
                    # 提取上下文
                    start = max(0, pos - context_length)
                    end = min(len(text), pos + len(keyword) + context_length)
                    context = text[start:end]
                    matches.append((pattern, context))
                    break

        matches.sort(key=lambda x: x[0].severity, reverse=True)
        return matches

    def get_all_types(self) -> list[PatternType]:
        """
        获取所有质疑模式类型

        Returns:
            所有模式类型的列表
        """
        return list(set(p.pattern_type for p in self.patterns))

    def get_statistics(self) -> dict:
        """
        获取模式库统计信息

        Returns:
            包含各类型模式数量的统计字典
        """
        stats = {}
        for pattern in self.patterns:
            type_name = pattern.pattern_type.value
            if type_name not in stats:
                stats[type_name] = {"count": 0, "patterns": []}
            stats[type_name]["count"] += 1
            stats[type_name]["patterns"].append(pattern.id)
        return stats

    def to_dict(self) -> dict:
        """
        转换为字典格式

        Returns:
            包含所有模式的字典
        """
        return {
            "patterns": [p.to_dict() for p in self.patterns],
            "total_count": len(self.patterns)
        }


__all__ = ["PatternLibrary"]
