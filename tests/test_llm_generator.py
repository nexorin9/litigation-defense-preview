"""
LLM 模块测试（含 mock）
"""

import json
import pytest
from unittest.mock import MagicMock, patch, Mock

from src.llm_generator import (
    LLMQuestionGenerator,
    LLMAPIError,
    create_llm_generator,
)
from src import DefenseFinding


class TestLLMQuestionGeneratorInit:
    """LLMQuestionGenerator 初始化测试"""

    def test_init_without_api_key(self):
        """测试无 API key 初始化"""
        with patch.dict("os.environ", {}, clear=True):
            gen = LLMQuestionGenerator(api_key=None)
            assert gen.api_key is None
            assert gen._available is False

    def test_init_with_anthropic_key(self):
        """测试使用 Anthropic API key 初始化"""
        with patch.dict("os.environ", {"ANTHROPIC_API_KEY": "test-key"}):
            gen = LLMQuestionGenerator()
            assert gen.api_key == "test-key"
            assert gen.provider == "anthropic"
            assert gen.model == "claude-sonnet-4-7"

    def test_init_with_openai_key(self):
        """测试使用 OpenAI API key 初始化"""
        with patch.dict("os.environ", {"OPENAI_API_KEY": "test-key"}):
            gen = LLMQuestionGenerator()
            assert gen.api_key == "test-key"
            assert gen.provider == "openai"
            assert gen.model == "gpt-4o-mini"

    def test_init_with_custom_provider(self):
        """测试自定义 provider"""
        with patch.dict("os.environ", {"ANTHROPIC_API_KEY": "test-key"}):
            gen = LLMQuestionGenerator(provider="openai")
            assert gen.provider == "openai"

    def test_init_with_custom_model(self):
        """测试自定义模型"""
        with patch.dict("os.environ", {"ANTHROPIC_API_KEY": "test-key"}):
            gen = LLMQuestionGenerator(model="claude-opus-4-6")
            assert gen.model == "claude-opus-4-6"

    def test_is_available_property(self):
        """测试 is_available 属性"""
        with patch.dict("os.environ", {}, clear=True):
            gen = LLMQuestionGenerator(api_key=None)
            assert gen.is_available is False

        with patch.dict("os.environ", {"ANTHROPIC_API_KEY": "test-key"}):
            gen = LLMQuestionGenerator()
            assert gen.is_available is True


class TestLLMQuestionGeneratorExpandFinding:
    """expand_finding 方法测试"""

    def test_expand_finding_no_llm_returns_original(self):
        """测试无 LLM 时返回原始 finding"""
        with patch.dict("os.environ", {}, clear=True):
            gen = LLMQuestionGenerator(api_key=None)

        finding = DefenseFinding(
            pattern_id="test-001",
            matched_text="测试文本",
            question_angle="测试质疑角度",
            defense_suggestion="测试防御建议",
            severity=3,
        )

        result = gen.expand_finding(finding, "病历内容")
        assert len(result) == 1
        assert result[0].pattern_id == "test-001"

    def test_expand_finding_empty_findings_returns_original(self):
        """测试空 findings 列表"""
        with patch.dict("os.environ", {"ANTHROPIC_API_KEY": "test-key"}):
            gen = LLMQuestionGenerator()

        finding = DefenseFinding(
            pattern_id="test-001",
            matched_text="测试文本",
            question_angle="测试质疑角度",
            defense_suggestion="测试防御建议",
            severity=3,
        )

        result = gen.expand_finding(finding, "病历内容")
        assert len(result) == 1
        assert result[0] == finding

    @patch.object(LLMQuestionGenerator, "_call_llm")
    def test_expand_finding_success(self, mock_call_llm):
        """测试 expand_finding 成功扩展"""
        mock_call_llm.return_value = json.dumps([
            {
                "question_angle": "扩展质疑角度1",
                "severity": 4,
                "defense_suggestion": "扩展防御建议1",
            },
            {
                "question_angle": "扩展质疑角度2",
                "severity": 5,
                "defense_suggestion": "扩展防御建议2",
            },
        ])

        with patch.dict("os.environ", {"ANTHROPIC_API_KEY": "test-key"}):
            gen = LLMQuestionGenerator()

        finding = DefenseFinding(
            pattern_id="test-001",
            matched_text="测试文本",
            question_angle="原始质疑角度",
            defense_suggestion="原始防御建议",
            severity=3,
        )

        result = gen.expand_finding(finding, "病历内容")

        # 应返回原始 finding + 2 个扩展 finding
        assert len(result) == 3
        assert result[0] == finding  # 第一个是原始
        assert result[1].pattern_id == "test-001_exp"
        assert result[1].question_angle == "扩展质疑角度1"
        assert result[1].severity == 4
        assert result[2].question_angle == "扩展质疑角度2"
        assert result[2].severity == 5

    @patch.object(LLMQuestionGenerator, "_call_llm")
    def test_expand_finding_llm_returns_invalid_json(self, mock_call_llm):
        """测试 LLM 返回无效 JSON 时返回原始 finding"""
        mock_call_llm.return_value = "这不是有效的 JSON 格式"

        with patch.dict("os.environ", {"ANTHROPIC_API_KEY": "test-key"}):
            gen = LLMQuestionGenerator()

        finding = DefenseFinding(
            pattern_id="test-001",
            matched_text="测试文本",
            question_angle="原始质疑角度",
            defense_suggestion="原始防御建议",
            severity=3,
        )

        result = gen.expand_finding(finding, "病历内容")
        assert len(result) == 1
        assert result[0] == finding

    @patch.object(LLMQuestionGenerator, "_call_llm")
    def test_expand_finding_llm_returns_empty_array(self, mock_call_llm):
        """测试 LLM 返回空数组时返回原始 finding"""
        mock_call_llm.return_value = "[]"

        with patch.dict("os.environ", {"ANTHROPIC_API_KEY": "test-key"}):
            gen = LLMQuestionGenerator()

        finding = DefenseFinding(
            pattern_id="test-001",
            matched_text="测试文本",
            question_angle="原始质疑角度",
            defense_suggestion="原始防御建议",
            severity=3,
        )

        result = gen.expand_finding(finding, "病历内容")
        assert len(result) == 1
        assert result[0] == finding

    @patch.object(LLMQuestionGenerator, "_call_llm")
    def test_expand_finding_llm_api_error(self, mock_call_llm):
        """测试 LLM API 错误时返回原始 finding"""
        mock_call_llm.side_effect = LLMAPIError("API 调用失败")

        with patch.dict("os.environ", {"ANTHROPIC_API_KEY": "test-key"}):
            gen = LLMQuestionGenerator()

        finding = DefenseFinding(
            pattern_id="test-001",
            matched_text="测试文本",
            question_angle="原始质疑角度",
            defense_suggestion="原始防御建议",
            severity=3,
        )

        result = gen.expand_finding(finding, "病历内容")
        assert len(result) == 1
        assert result[0] == finding

    @patch.object(LLMQuestionGenerator, "_call_llm")
    def test_expand_finding_severity_clamping(self, mock_call_llm):
        """测试严重程度在 1-5 范围内"""
        mock_call_llm.return_value = json.dumps([
            {
                "question_angle": "严重程度过高",
                "severity": 10,  # 超出范围
                "defense_suggestion": "建议",
            },
            {
                "question_angle": "严重程度过低",
                "severity": 0,  # 超出范围
                "defense_suggestion": "建议",
            },
        ])

        with patch.dict("os.environ", {"ANTHROPIC_API_KEY": "test-key"}):
            gen = LLMQuestionGenerator()

        finding = DefenseFinding(
            pattern_id="test-001",
            matched_text="测试文本",
            question_angle="原始质疑角度",
            defense_suggestion="原始防御建议",
            severity=3,
        )

        result = gen.expand_finding(finding, "病历内容")

        # 严重程度应该被限制在 1-5 范围内
        severities = [f.severity for f in result[1:]]
        assert all(1 <= s <= 5 for s in severities)


class TestLLMQuestionGeneratorGenerateQuestions:
    """generate_questions 方法测试"""

    def test_generate_questions_empty_list(self):
        """测试空列表输入"""
        with patch.dict("os.environ", {"ANTHROPIC_API_KEY": "test-key"}):
            gen = LLMQuestionGenerator()

        result = gen.generate_questions([], "病历内容")
        assert result == []

    @patch.object(LLMQuestionGenerator, "expand_finding")
    def test_generate_questions_multiple_findings(self, mock_expand):
        """测试多个 findings 扩展"""
        mock_expand.side_effect = lambda f, c: [
            f,
            DefenseFinding(
                pattern_id=f"{f.pattern_id}_exp",
                matched_text=f.matched_text,
                question_angle=f"扩展-{f.question_angle}",
                defense_suggestion=f.defense_suggestion,
                severity=f.severity,
            ),
        ]

        with patch.dict("os.environ", {"ANTHROPIC_API_KEY": "test-key"}):
            gen = LLMQuestionGenerator()

        findings = [
            DefenseFinding(
                pattern_id="test-001",
                matched_text="文本1",
                question_angle="质疑1",
                defense_suggestion="建议1",
                severity=3,
            ),
            DefenseFinding(
                pattern_id="test-002",
                matched_text="文本2",
                question_angle="质疑2",
                defense_suggestion="建议2",
                severity=4,
            ),
        ]

        result = gen.generate_questions(findings, "病历内容")

        assert len(result) == 4  # 2 个原始 + 2 个扩展
        mock_expand.assert_called()


class TestLLMQuestionGeneratorCallLLM:
    """_call_llm 方法测试"""

    @patch("anthropic.Anthropic")
    def test_call_llm_anthropic_success(self, mock_anthropic):
        """测试 Anthropic API 调用成功"""
        mock_client = MagicMock()
        mock_response = MagicMock()
        mock_response.content = [MagicMock(text='[{"question_angle": "测试", "severity": 3, "defense_suggestion": "建议"}]')]
        mock_client.messages.create.return_value = mock_response
        mock_anthropic.return_value = mock_client

        with patch.dict("os.environ", {"ANTHROPIC_API_KEY": "test-key"}):
            gen = LLMQuestionGenerator()

        result = gen._call_llm("测试提示词")
        assert "测试" in result

    @patch("openai.OpenAI")
    def test_call_llm_openai_success(self, mock_openai):
        """测试 OpenAI API 调用成功"""
        mock_client = MagicMock()
        mock_response = MagicMock()
        mock_response.choices = [MagicMock(message=MagicMock(content='[{"question_angle": "测试", "severity": 3, "defense_suggestion": "建议"}]'))]
        mock_client.chat.completions.create.return_value = mock_response
        mock_openai.return_value = mock_client

        with patch.dict("os.environ", {"OPENAI_API_KEY": "test-key"}):
            gen = LLMQuestionGenerator(provider="openai")

        result = gen._call_llm("测试提示词")
        assert "测试" in result

    @patch("anthropic.Anthropic")
    def test_call_llm_retry_on_error(self, mock_anthropic):
        """测试 API 错误时重试"""
        mock_client = MagicMock()
        # 前两次失败，第三次成功
        mock_client.messages.create.side_effect = [
            Exception("网络错误"),
            Exception("超时"),
            MagicMock(content=[MagicMock(text='[{"question_angle": "测试", "severity": 3, "defense_suggestion": "建议"}]')]),
        ]
        mock_anthropic.return_value = mock_client

        with patch.dict("os.environ", {"ANTHROPIC_API_KEY": "test-key"}):
            gen = LLMQuestionGenerator(max_retries=3)

        result = gen._call_llm("测试提示词")
        assert "测试" in result
        assert mock_client.messages.create.call_count == 3

    @patch("anthropic.Anthropic")
    def test_call_llm_all_retries_fail(self, mock_anthropic):
        """测试所有重试都失败"""
        mock_client = MagicMock()
        mock_client.messages.create.side_effect = Exception("持续失败")
        mock_anthropic.return_value = mock_client

        with patch.dict("os.environ", {"ANTHROPIC_API_KEY": "test-key"}):
            gen = LLMQuestionGenerator(max_retries=3)

        with pytest.raises(LLMAPIError) as exc_info:
            gen._call_llm("测试提示词")

        assert "已重试 3 次" in str(exc_info.value)
        assert mock_client.messages.create.call_count == 3


class TestLLMQuestionGeneratorParseResponse:
    """_parse_llm_response 方法测试"""

    @patch.object(LLMQuestionGenerator, "_call_llm")
    def test_parse_valid_json_array(self, mock_call_llm):
        """测试解析有效 JSON 数组"""
        mock_call_llm.return_value = json.dumps([
            {"question_angle": "角度1", "severity": 4, "defense_suggestion": "建议1"},
            {"question_angle": "角度2", "severity": 5, "defense_suggestion": "建议2"},
        ])

        with patch.dict("os.environ", {"ANTHROPIC_API_KEY": "test-key"}):
            gen = LLMQuestionGenerator()

        finding = DefenseFinding(
            pattern_id="test-001",
            matched_text="文本",
            question_angle="原始",
            defense_suggestion="原始建议",
            severity=3,
        )

        result = gen.expand_finding(finding, "病历内容")

        assert len(result) == 3
        assert result[1].question_angle == "角度1"
        assert result[1].severity == 4
        assert result[2].question_angle == "角度2"
        assert result[2].severity == 5

    @patch.object(LLMQuestionGenerator, "_call_llm")
    def test_parse_json_with_extra_text(self, mock_call_llm):
        """测试解析带额外文本的 JSON"""
        mock_call_llm.return_value = """以下是扩展分析结果：
        [
            {"question_angle": "角度1", "severity": 4, "defense_suggestion": "建议1"}
        ]
        以上就是全部内容。"""

        with patch.dict("os.environ", {"ANTHROPIC_API_KEY": "test-key"}):
            gen = LLMQuestionGenerator()

        finding = DefenseFinding(
            pattern_id="test-001",
            matched_text="文本",
            question_angle="原始",
            defense_suggestion="原始建议",
            severity=3,
        )

        result = gen.expand_finding(finding, "病历内容")

        assert len(result) == 2
        assert result[1].question_angle == "角度1"

    @patch.object(LLMQuestionGenerator, "_call_llm")
    def test_parse_missing_fields(self, mock_call_llm):
        """测试解析缺少字段的 JSON"""
        mock_call_llm.return_value = json.dumps([
            {"question_angle": "只有角度"},  # 缺少其他字段
            {"severity": 5},  # 缺少 question_angle
        ])

        with patch.dict("os.environ", {"ANTHROPIC_API_KEY": "test-key"}):
            gen = LLMQuestionGenerator()

        finding = DefenseFinding(
            pattern_id="test-001",
            matched_text="文本",
            question_angle="原始",
            defense_suggestion="原始建议",
            severity=3,
        )

        result = gen.expand_finding(finding, "病历内容")

        # 第一个缺少 question_angle 应该被跳过，第二个缺少 question_angle 也应该被跳过
        # 但第一个会被保留为原始 finding
        assert len(result) >= 1


class TestCreateLLMGenerator:
    """create_llm_generator 工厂函数测试"""

    def test_create_llm_generator_no_llm(self):
        """测试创建 no_llm 模式的生成器"""
        gen = create_llm_generator(no_llm=True)
        assert gen._available is False
        assert gen.api_key is None

    def test_create_llm_generator_normal(self):
        """测试创建正常模式的生成器"""
        with patch.dict("os.environ", {"ANTHROPIC_API_KEY": "test-key"}):
            gen = create_llm_generator(no_llm=False)
            assert gen._available is True


class TestLLMAPIError:
    """LLMAPIError 异常测试"""

    def test_llm_api_error_message(self):
        """测试异常消息"""
        error = LLMAPIError("测试错误消息")
        assert str(error) == "测试错误消息"

    def test_llm_api_error_inheritance(self):
        """测试异常继承"""
        error = LLMAPIError("错误")
        assert isinstance(error, Exception)
