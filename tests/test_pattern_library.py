"""
PatternLibrary 单元测试
"""

import pytest

from src import PatternType, QuestionPattern
from src.pattern_library import PatternLibrary


class TestPatternLibraryInit:
    """初始化测试"""

    def test_default_initialization(self):
        """测试默认初始化"""
        lib = PatternLibrary()

        assert len(lib.patterns) > 0
        # 验证默认模式已加载
        assert any(p.id == "time_001" for p in lib.patterns)
        assert any(p.id == "sig_001" for p in lib.patterns)

    def test_patterns_have_required_fields(self):
        """测试模式包含必填字段"""
        lib = PatternLibrary()

        for pattern in lib.patterns:
            assert pattern.id is not None
            assert pattern.pattern_type is not None
            assert pattern.description is not None
            assert pattern.keywords is not None
            assert 1 <= pattern.severity <= 5


class TestPatternLibraryAddPattern:
    """添加模式测试"""

    def setup_method(self):
        self.lib = PatternLibrary()
        self.initial_count = len(self.lib.patterns)

    def test_add_pattern(self):
        """测试添加单个模式"""
        new_pattern = QuestionPattern(
            id="custom_001",
            pattern_type=PatternType.TIME_LOGIC,
            description="自定义时间逻辑问题",
            keywords=["自定义", "时间"],
            severity=3,
            defense_suggestion="核实时间"
        )

        self.lib.add_pattern(new_pattern)

        assert len(self.lib.patterns) == self.initial_count + 1
        assert any(p.id == "custom_001" for p in self.lib.patterns)

    def test_add_multiple_patterns(self):
        """测试添加多个模式"""
        patterns = [
            QuestionPattern(
                id=f"custom_{i:03d}",
                pattern_type=PatternType.TIME_LOGIC,
                description=f"自定义问题{i}",
                keywords=["测试"],
                severity=3,
                defense_suggestion="建议"
            )
            for i in range(3)
        ]

        for p in patterns:
            self.lib.add_pattern(p)

        assert len(self.lib.patterns) == self.initial_count + 3


class TestPatternLibraryGetByType:
    """按类型查询测试"""

    def setup_method(self):
        self.lib = PatternLibrary()

    def test_get_by_type_time_logic(self):
        """测试获取时间逻辑类型模式"""
        patterns = self.lib.get_by_type(PatternType.TIME_LOGIC)

        assert len(patterns) > 0
        assert all(p.pattern_type == PatternType.TIME_LOGIC for p in patterns)
        assert any("time_" in p.id for p in patterns)

    def test_get_by_type_signature_missing(self):
        """测试获取签名缺失类型模式"""
        patterns = self.lib.get_by_type(PatternType.SIGNATURE_MISSING)

        assert len(patterns) > 0
        assert all(p.pattern_type == PatternType.SIGNATURE_MISSING for p in patterns)
        assert any("sig_" in p.id for p in patterns)

    def test_get_by_type_modification_irregular(self):
        """测试获取修改不规范类型模式"""
        patterns = self.lib.get_by_type(PatternType.MODIFICATION_IRREGULAR)

        assert len(patterns) > 0
        assert all(p.pattern_type == PatternType.MODIFICATION_IRREGULAR for p in patterns)

    def test_get_by_type_consent_defect(self):
        """测试获取知情同意缺陷类型模式"""
        patterns = self.lib.get_by_type(PatternType.CONSENT_DEFECT)

        assert len(patterns) > 0
        assert all(p.pattern_type == PatternType.CONSENT_DEFECT for p in patterns)

    def test_get_by_type_diagnosis_insufficient(self):
        """测试获取诊断依据不足类型模式"""
        patterns = self.lib.get_by_type(PatternType.DIAGNOSIS_INSUFFICIENT)

        assert len(patterns) > 0
        assert all(p.pattern_type == PatternType.DIAGNOSIS_INSUFFICIENT for p in patterns)

    def test_get_by_type_treatment_irregular(self):
        """测试获取诊疗不规范类型模式"""
        patterns = self.lib.get_by_type(PatternType.TREATMENT_IRREGULAR)

        assert len(patterns) > 0
        assert all(p.pattern_type == PatternType.TREATMENT_IRREGULAR for p in patterns)

    def test_get_by_type_document_incomplete(self):
        """测试获取病历不完整类型模式"""
        patterns = self.lib.get_by_type(PatternType.DOCUMENT_INCOMPLETE)

        assert len(patterns) > 0
        assert all(p.pattern_type == PatternType.DOCUMENT_INCOMPLETE for p in patterns)


class TestPatternLibraryGetById:
    """按ID查询测试"""

    def setup_method(self):
        self.lib = PatternLibrary()

    def test_get_by_id_existing(self):
        """测试获取存在的模式"""
        pattern = self.lib.get_by_id("time_001")

        assert pattern is not None
        assert pattern.id == "time_001"
        assert pattern.pattern_type == PatternType.TIME_LOGIC

    def test_get_by_id_non_existing(self):
        """测试获取不存在的模式"""
        pattern = self.lib.get_by_id("non_existing_id")

        assert pattern is None

    def test_get_by_id_all_default_patterns(self):
        """测试获取所有默认模式"""
        lib = PatternLibrary()

        for pattern in lib.patterns:
            found = lib.get_by_id(pattern.id)
            assert found is not None
            assert found.id == pattern.id


class TestPatternLibraryMatch:
    """模式匹配测试"""

    def setup_method(self):
        self.lib = PatternLibrary()

    def test_match_with_results(self):
        """测试匹配到结果"""
        text = "手术同意书缺少患者签名"

        matches = self.lib.match(text)

        assert len(matches) > 0
        # 验证按严重程度降序排列
        for i in range(len(matches) - 1):
            assert matches[i][0].severity >= matches[i + 1][0].severity

    def test_match_no_results(self):
        """测试未匹配到结果"""
        text = "这是一段完全正常的病历内容，没有发现问题。"

        matches = self.lib.match(text)

        # 可能没有匹配
        assert isinstance(matches, list)

    def test_match_with_type_filter(self):
        """测试按类型过滤匹配"""
        text = "手术同意书缺少患者签名。入院记录缺少主治医师签名。"

        matches = self.lib.match(text, pattern_type=PatternType.SIGNATURE_MISSING)

        assert len(matches) > 0
        assert all(m[0].pattern_type == PatternType.SIGNATURE_MISSING for m in matches)

    def test_match_returns_position(self):
        """测试匹配返回位置信息"""
        text = "测试文本，手术同意书缺少患者签名，结束"

        matches = self.lib.match(text)

        assert len(matches) > 0
        for pattern, pos in matches:
            assert pos >= 0
            assert pos < len(text)


class TestPatternLibraryMatchWithContext:
    """带上下文的模式匹配测试"""

    def setup_method(self):
        self.lib = PatternLibrary()

    def test_match_with_context(self):
        """测试带上下文匹配"""
        text = "这是一段包含关键词的病历文本，手术同意书缺少患者签名，这是补充说明。"

        matches = self.lib.match_with_context(text, context_length=20)

        assert len(matches) > 0
        for pattern, context in matches:
            assert len(context) > 0
            # 上下文应该包含关键词
            assert any(kw in context for kw in pattern.keywords)

    def test_match_with_context_custom_length(self):
        """测试自定义上下文长度"""
        text = "前缀" + "a" * 100 + "手术同意书缺少签名" + "b" * 100 + "后缀"

        matches = self.lib.match_with_context(text, context_length=10)

        assert len(matches) > 0
        for _, context in matches:
            # 上下文长度应受限
            assert len(context) <= 10 * 2 + len("手术同意书缺少签名")


class TestPatternLibraryGetAllTypes:
    """获取所有类型测试"""

    def test_get_all_types(self):
        """测试获取所有模式类型"""
        lib = PatternLibrary()

        types = lib.get_all_types()

        assert len(types) > 0
        assert PatternType.TIME_LOGIC in types
        assert PatternType.SIGNATURE_MISSING in types


class TestPatternLibraryStatistics:
    """统计信息测试"""

    def test_get_statistics(self):
        """测试获取统计信息"""
        lib = PatternLibrary()

        stats = lib.get_statistics()

        assert isinstance(stats, dict)
        assert len(stats) > 0

        for type_name, data in stats.items():
            assert "count" in data
            assert "patterns" in data
            assert data["count"] == len(data["patterns"])
            assert data["count"] > 0


class TestPatternLibraryToDict:
    """字典转换测试"""

    def test_to_dict(self):
        """测试转换为字典"""
        lib = PatternLibrary()

        result = lib.to_dict()

        assert "patterns" in result
        assert "total_count" in result
        assert result["total_count"] == len(lib.patterns)
        assert len(result["patterns"]) == len(lib.patterns)


class TestPatternLibraryCoverage:
    """覆盖率测试"""

    def test_all_seven_types_have_patterns(self):
        """测试七种质疑类型都有对应模式"""
        lib = PatternLibrary()

        expected_types = [
            PatternType.TIME_LOGIC,
            PatternType.SIGNATURE_MISSING,
            PatternType.MODIFICATION_IRREGULAR,
            PatternType.CONSENT_DEFECT,
            PatternType.DIAGNOSIS_INSUFFICIENT,
            PatternType.TREATMENT_IRREGULAR,
            PatternType.DOCUMENT_INCOMPLETE,
        ]

        for pattern_type in expected_types:
            patterns = lib.get_by_type(pattern_type)
            assert len(patterns) > 0, f"类型 {pattern_type} 没有对应模式"

    def test_high_severity_patterns_exist(self):
        """测试存在高严重程度的模式"""
        lib = PatternLibrary()

        high_severity = [p for p in lib.patterns if p.severity >= 4]

        assert len(high_severity) > 0

    def test_all_patterns_have_defense_suggestions(self):
        """测试所有模式都有防御建议"""
        lib = PatternLibrary()

        for pattern in lib.patterns:
            assert pattern.defense_suggestion is not None
            assert len(pattern.defense_suggestion) > 0
