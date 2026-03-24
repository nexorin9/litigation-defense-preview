"""
ReportGenerator 单元测试
"""

import json
import pytest
from datetime import datetime
from pathlib import Path

from src import DefenseFinding, DefenseReport
from src.report_generator import ReportGenerator, generate_executive_summary


class TestReportGeneratorInit:
    """初始化测试"""

    def test_init_with_report(self):
        """测试使用报告对象初始化"""
        report = DefenseReport(
            record_id="test_001",
            findings=[],
            overall_risk_score=0.0,
            summary="测试摘要"
        )

        generator = ReportGenerator(report)

        assert generator.report == report
        assert generator.show_severity_stars is True

    def test_init_with_stars_disabled(self):
        """测试禁用星级显示"""
        report = DefenseReport(
            record_id="test_002",
            findings=[],
            overall_risk_score=0.0
        )

        generator = ReportGenerator(report, show_severity_stars=False)

        assert generator.show_severity_stars is False


class TestReportGeneratorMarkdown:
    """Markdown格式测试"""

    def setup_method(self):
        self.report = DefenseReport(
            record_id="MR-TEST-001",
            findings=[
                DefenseFinding(
                    pattern_id="sig_001",
                    matched_text="手术同意书缺少患者签名",
                    question_angle="手术同意书缺少患者或家属签名",
                    defense_suggestion="提供当时口头同意的见证人证言",
                    severity=5,
                    location="pos_0"
                ),
                DefenseFinding(
                    pattern_id="time_001",
                    matched_text="手术时间2024-03-15 08:00，早于入院时间2024-03-15 09:30",
                    question_angle="手术开始时间早于患者入院时间",
                    defense_suggestion="核实手术安排记录",
                    severity=5,
                    location="pos_100"
                ),
                DefenseFinding(
                    pattern_id="mod_001",
                    matched_text="病历修改未注明修改人",
                    question_angle="病历修改不规范",
                    defense_suggestion="提供系统日志证明修改记录完整性",
                    severity=3,
                    location="pos_200"
                ),
            ],
            overall_risk_score=86.7,
            summary="共发现3个潜在风险点",
            analysis_mode="rule_only"
        )
        self.generator = ReportGenerator(self.report)

    def test_generate_markdown_basic(self):
        """测试生成基本Markdown"""
        md = self.generator.generate_markdown()

        assert "# 病历诉讼防御预检报告" in md
        assert "MR-TEST-001" in md
        assert "86.7" in md

    def test_generate_markdown_contains_findings(self):
        """测试Markdown包含发现内容"""
        md = self.generator.generate_markdown()

        # 签名缺失类型会在分组时显示为"签名缺失"
        assert "签名缺失" in md
        assert "手术同意书" in md
        assert "防御建议" in md

    def test_generate_markdown_risk_level(self):
        """测试Markdown包含风险等级"""
        md = self.generator.generate_markdown()

        assert "极高危" in md or "高危" in md

    def test_generate_markdown_empty_findings(self):
        """测试空发现列表的Markdown"""
        report = DefenseReport(
            record_id="EMPTY-001",
            findings=[],
            overall_risk_score=0.0,
            summary="未发现问题"
        )
        generator = ReportGenerator(report)
        md = generator.generate_markdown()

        assert "未发现" in md

    def test_generate_markdown_summary(self):
        """测试Markdown包含摘要"""
        md = self.generator.generate_markdown()

        assert "摘要" in md
        assert "3" in md


class TestReportGeneratorJSON:
    """JSON格式测试"""

    def setup_method(self):
        self.report = DefenseReport(
            record_id="JSON-TEST-001",
            findings=[
                DefenseFinding(
                    pattern_id="test_001",
                    matched_text="测试文本",
                    question_angle="测试角度",
                    defense_suggestion="测试建议",
                    severity=3
                )
            ],
            overall_risk_score=60.0,
            analysis_mode="rule_only"
        )
        self.generator = ReportGenerator(self.report)

    def test_generate_json_basic(self):
        """测试生成基本JSON"""
        json_str = self.generator.generate_json()

        data = json.loads(json_str)

        assert data["record_id"] == "JSON-TEST-001"
        assert "overall_risk_score" in data
        assert "_metadata" in data

    def test_generate_json_findings(self):
        """测试JSON包含发现列表"""
        json_str = self.generator.generate_json()

        data = json.loads(json_str)

        assert len(data["findings"]) == 1
        assert data["findings"][0]["pattern_id"] == "test_001"

    def test_generate_json_metadata(self):
        """测试JSON包含元数据"""
        json_str = self.generator.generate_json()

        data = json.loads(json_str)

        assert "_metadata" in data
        assert "risk_level" in data["_metadata"]
        assert "analysis_mode_text" in data["_metadata"]

    def test_generate_json_valid(self):
        """测试JSON格式有效"""
        json_str = self.generator.generate_json()

        # 不应抛出异常
        data = json.loads(json_str)
        assert isinstance(data, dict)


class TestReportGeneratorHTML:
    """HTML格式测试"""

    def setup_method(self):
        self.report = DefenseReport(
            record_id="HTML-TEST-001",
            findings=[
                DefenseFinding(
                    pattern_id="html_001",
                    matched_text="测试内容",
                    question_angle="HTML测试角度",
                    defense_suggestion="HTML测试建议",
                    severity=4
                )
            ],
            overall_risk_score=80.0,
            summary="HTML测试摘要",
            analysis_mode="rule_only"
        )
        self.generator = ReportGenerator(self.report)

    def test_generate_html_basic(self):
        """测试生成基本HTML"""
        html = self.generator.generate_html()

        assert "<!DOCTYPE html>" in html
        assert "<html" in html
        assert "</html>" in html

    def test_generate_html_contains_title(self):
        """测试HTML包含标题"""
        html = self.generator.generate_html()

        assert "病历诉讼防御预检报告" in html

    def test_generate_html_contains_record_id(self):
        """测试HTML包含报告ID"""
        html = self.generator.generate_html()

        assert "HTML-TEST-001" in html

    def test_generate_html_contains_findings(self):
        """测试HTML包含发现内容"""
        html = self.generator.generate_html()

        assert "HTML测试角度" in html
        assert "HTML测试建议" in html

    def test_generate_html_has_styles(self):
        """测试HTML包含样式"""
        html = self.generator.generate_html()

        assert "<style>" in html or "style=" in html

    def test_generate_html_high_severity_section(self):
        """测试HTML包含高危问题区块"""
        html = self.generator.generate_html()

        assert "高危" in html or "finding" in html


class TestReportGeneratorConsole:
    """控制台输出测试"""

    def setup_method(self):
        self.report = DefenseReport(
            record_id="CONSOLE-TEST-001",
            findings=[
                DefenseFinding(
                    pattern_id="console_001",
                    matched_text="控制台测试内容",
                    question_angle="控制台测试角度",
                    defense_suggestion="控制台测试建议",
                    severity=4
                )
            ],
            overall_risk_score=80.0,
            summary="控制台测试摘要",
            analysis_mode="rule_only"
        )
        self.generator = ReportGenerator(self.report)

    def test_print_to_console_no_exception(self):
        """测试控制台打印无异常"""
        from io import StringIO
        import sys

        # 捕获输出
        old_stdout = sys.stdout
        sys.stdout = StringIO()

        try:
            self.generator.print_to_console()
        finally:
            sys.stdout = old_stdout


class TestReportGeneratorSave:
    """报告保存测试"""

    def setup_method(self):
        self.report = DefenseReport(
            record_id="SAVE-TEST-001",
            findings=[],
            overall_risk_score=50.0,
            summary="保存测试"
        )
        self.generator = ReportGenerator(self.report)

    def test_save_markdown(self):
        """测试保存Markdown文件"""
        import tempfile

        with tempfile.TemporaryDirectory() as tmpdir:
            output_path = Path(tmpdir) / "test_report.md"

            self.generator.save_report(output_path)

            assert output_path.exists()
            content = output_path.read_text(encoding="utf-8")
            assert "SAVE-TEST-001" in content

    def test_save_json(self):
        """测试保存JSON文件"""
        import tempfile

        with tempfile.TemporaryDirectory() as tmpdir:
            output_path = Path(tmpdir) / "test_report.json"

            self.generator.save_report(output_path, format="json")

            assert output_path.exists()
            data = json.loads(output_path.read_text(encoding="utf-8"))
            assert data["record_id"] == "SAVE-TEST-001"

    def test_save_html(self):
        """测试保存HTML文件"""
        import tempfile

        with tempfile.TemporaryDirectory() as tmpdir:
            output_path = Path(tmpdir) / "test_report.html"

            self.generator.save_report(output_path, format="html")

            assert output_path.exists()
            content = output_path.read_text(encoding="utf-8")
            assert "<html" in content

    def test_save_unsupported_format(self):
        """测试不支持的格式"""
        import tempfile

        with tempfile.TemporaryDirectory() as tmpdir:
            output_path = Path(tmpdir) / "test_report.xyz"

            with pytest.raises(ValueError) as exc_info:
                self.generator.save_report(output_path, format="xyz")

            assert "不支持" in str(exc_info.value) or "Unsupported" in str(exc_info.value)


class TestReportGeneratorHelpers:
    """辅助方法测试"""

    def setup_method(self):
        self.report = DefenseReport(
            record_id="HELPER-TEST-001",
            findings=[
                DefenseFinding(
                    pattern_id="h_001",
                    matched_text="测试",
                    question_angle="角度",
                    defense_suggestion="建议",
                    severity=5
                ),
                DefenseFinding(
                    pattern_id="h_002",
                    matched_text="测试2",
                    question_angle="角度2",
                    defense_suggestion="建议2",
                    severity=3
                ),
                DefenseFinding(
                    pattern_id="h_003",
                    matched_text="测试3",
                    question_angle="角度3",
                    defense_suggestion="建议3",
                    severity=1
                ),
            ],
            overall_risk_score=60.0,
            analysis_mode="rule_only"
        )
        self.generator = ReportGenerator(self.report)

    def test_severity_to_stars(self):
        """测试严重程度转星级"""
        stars = self.generator._severity_to_stars(5)
        assert "★" * 5 in stars

        stars = self.generator._severity_to_stars(0)
        assert "☆" * 5 in stars

    def test_severity_to_stars_disabled(self):
        """测试禁用星级时"""
        generator = ReportGenerator(self.report, show_severity_stars=False)
        stars = generator._severity_to_stars(3)

        assert "[3/5]" in stars

    def test_risk_score_to_stars(self):
        """测试风险评分转星级"""
        stars = self.generator._risk_score_to_stars(100)
        assert "★" in stars

    def test_get_risk_level(self):
        """测试获取风险等级"""
        assert self.generator._get_risk_level(90) == "极高危"
        assert self.generator._get_risk_level(70) == "高危"
        assert self.generator._get_risk_level(50) == "中危"
        assert self.generator._get_risk_level(30) == "低危"
        assert self.generator._get_risk_level(10) == "极低危"

    def test_get_risk_color(self):
        """测试获取风险颜色"""
        assert self.generator._get_risk_color(70) == "red"
        assert self.generator._get_risk_color(50) == "yellow"
        assert self.generator._get_risk_color(30) == "green"

    def test_get_severity_color(self):
        """测试获取严重程度颜色"""
        assert self.generator._get_severity_color(5) == "red"
        assert self.generator._get_severity_color(4) == "bright_red"
        assert self.generator._get_severity_color(3) == "yellow"
        assert self.generator._get_severity_color(1) == "green"

    def test_get_analysis_mode_text(self):
        """测试获取分析模式文本"""
        self.report.analysis_mode = "rule_only"
        assert "规则引擎" in self.generator._get_analysis_mode_text()

        self.report.analysis_mode = "rule_with_llm"
        assert "LLM" in self.generator._get_analysis_mode_text()

    def test_format_datetime(self):
        """测试日期时间格式化"""
        dt = datetime(2024, 3, 15, 9, 30, 0)
        formatted = self.generator._format_datetime(dt)

        assert "2024" in formatted
        assert "03" in formatted or "3" in formatted

    def test_format_datetime_string(self):
        """测试字符串日期时间"""
        result = self.generator._format_datetime("2024-03-15")
        assert result == "2024-03-15"

    def test_infer_format(self):
        """测试格式推断"""
        assert self.generator._infer_format(".md") == "markdown"
        assert self.generator._infer_format(".json") == "json"
        assert self.generator._infer_format(".html") == "html"
        assert self.generator._infer_format(".xyz") == "markdown"

    def test_group_findings_by_type(self):
        """测试按类型分组发现"""
        grouped = self.generator._group_findings_by_type()

        assert isinstance(grouped, dict)
        assert len(grouped) > 0


class TestReportGeneratorGroupFindings:
    """分组发现测试"""

    def test_group_findings_by_type_as_dicts(self):
        """测试按类型分组并转为字典"""
        report = DefenseReport(
            record_id="GROUP-001",
            findings=[
                DefenseFinding(
                    pattern_id="time_001",
                    matched_text="时间矛盾",
                    question_angle="时间逻辑",
                    defense_suggestion="建议",
                    severity=4
                ),
                DefenseFinding(
                    pattern_id="sig_001",
                    matched_text="签名缺失",
                    question_angle="签名问题",
                    defense_suggestion="建议",
                    severity=3
                ),
            ],
            overall_risk_score=55.0,
            analysis_mode="rule_only"
        )
        generator = ReportGenerator(report)

        grouped = generator._group_findings_by_type(as_dicts=True)

        assert isinstance(grouped, dict)


class TestGenerateExecutiveSummary:
    """执行摘要生成测试"""

    def test_empty_report(self):
        """测试空报告摘要"""
        report = DefenseReport(
            record_id="EMPTY-001",
            findings=[],
            overall_risk_score=0.0
        )

        summary = generate_executive_summary(report)

        assert "未发现" in summary or "✓" in summary

    def test_with_findings(self):
        """测试有发现的摘要"""
        report = DefenseReport(
            record_id="FIND-001",
            findings=[
                DefenseFinding(
                    pattern_id="f_001",
                    matched_text="测试",
                    question_angle="角度",
                    defense_suggestion="建议",
                    severity=5
                ),
                DefenseFinding(
                    pattern_id="f_002",
                    matched_text="测试2",
                    question_angle="角度2",
                    defense_suggestion="建议2",
                    severity=3
                ),
            ],
            overall_risk_score=80.0,
            analysis_mode="rule_only"
        )

        summary = generate_executive_summary(report)

        assert "80" in summary or "风险" in summary
        assert "2" in summary or "问题" in summary

    def test_high_severity_count(self):
        """测试高危问题计数"""
        report = DefenseReport(
            record_id="HIGH-001",
            findings=[
                DefenseFinding(
                    pattern_id="h_001",
                    matched_text="高危1",
                    question_angle="角度",
                    defense_suggestion="建议",
                    severity=5
                ),
                DefenseFinding(
                    pattern_id="h_002",
                    matched_text="高危2",
                    question_angle="角度",
                    defense_suggestion="建议",
                    severity=4
                ),
                DefenseFinding(
                    pattern_id="l_001",
                    matched_text="低危",
                    question_angle="角度",
                    defense_suggestion="建议",
                    severity=2
                ),
            ],
            overall_risk_score=85.0,
            analysis_mode="rule_only"
        )

        summary = generate_executive_summary(report)

        assert "2" in summary or "高危" in summary


class TestReportGeneratorEdgeCases:
    """边界情况测试"""

    def test_zero_risk_score(self):
        """测试零风险评分"""
        report = DefenseReport(
            record_id="ZERO-001",
            findings=[],
            overall_risk_score=0.0,
            summary="无风险"
        )
        generator = ReportGenerator(report)

        md = generator.generate_markdown()
        assert "0" in md

    def test_max_risk_score(self):
        """测试最大风险评分"""
        report = DefenseReport(
            record_id="MAX-001",
            findings=[
                DefenseFinding(
                    pattern_id="max_001",
                    matched_text="测试",
                    question_angle="角度",
                    defense_suggestion="建议",
                    severity=5
                ),
            ],
            overall_risk_score=100.0,
            summary="最高风险"
        )
        generator = ReportGenerator(report)

        md = generator.generate_markdown()
        assert "极高危" in md

    def test_all_severity_levels(self):
        """测试所有严重程度级别"""
        findings = [
            DefenseFinding(
                pattern_id=f"sev_{i}",
                matched_text=f"severity {i}",
                question_angle=f"角度{i}",
                defense_suggestion="建议",
                severity=i
            )
            for i in range(1, 6)
        ]

        report = DefenseReport(
            record_id="SEV-001",
            findings=findings,
            overall_risk_score=60.0,
            analysis_mode="rule_only"
        )
        generator = ReportGenerator(report)

        md = generator.generate_markdown()
        assert "★" in md or "[1/5]" in md

    def test_llm_analysis_mode(self):
        """测试LLM分析模式"""
        report = DefenseReport(
            record_id="LLM-001",
            findings=[],
            overall_risk_score=0.0,
            analysis_mode="rule_with_llm"
        )
        generator = ReportGenerator(report)

        md = generator.generate_markdown()
        assert "LLM" in md or "规则引擎 + LLM" in md
