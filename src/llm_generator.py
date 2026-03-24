"""
LLM 质疑扩展模块 (LLM Question Generator)
调用 LLM API 将规则引擎的匹配结果扩展为更丰富的质疑角度
"""

import os
import time
from typing import Optional

from dotenv import load_dotenv

from . import DefenseFinding


class LLMAPIError(Exception):
    """LLM API 调用异常"""
    pass


class LLMQuestionGenerator:
    """
    LLM 质疑扩展器

    调用 LLM API，将规则引擎检测到的 DefenseFinding
    扩展为更丰富、更像「对方律师会提出的」质疑角度。

    支持降级模式（--no-llm）：当 LLM 不可用时，返回原始发现。

    Attributes:
        api_key: API 密钥
        provider: API 提供商 ("anthropic" 或 "openai")
        model: 模型名称
        max_retries: 最大重试次数
        timeout: 超时时间（秒）
    """

    def __init__(
        self,
        api_key: Optional[str] = None,
        provider: Optional[str] = None,
        model: Optional[str] = None,
        max_retries: int = 3,
        timeout: int = 60,
    ):
        """
        初始化 LLM 质疑扩展器

        Args:
            api_key: API 密钥，默认从环境变量读取
            provider: API 提供商，默认自动检测
            model: 模型名称，默认根据 provider 选择
            max_retries: 最大重试次数
            timeout: 超时时间（秒）
        """
        load_dotenv()

        self.api_key = api_key or self._detect_api_key()
        self.provider = provider or self._detect_provider()
        self.model = model or self._default_model()
        self.max_retries = max_retries
        self.timeout = timeout

        self._client = None
        self._available = bool(self.api_key)

    def _detect_api_key(self) -> Optional[str]:
        """检测 API 密钥"""
        return os.getenv("ANTHROPIC_API_KEY") or os.getenv("OPENAI_API_KEY")

    def _detect_provider(self) -> str:
        """检测 API 提供商"""
        if os.getenv("ANTHROPIC_API_KEY"):
            return "anthropic"
        if os.getenv("OPENAI_API_KEY"):
            return "openai"
        return "anthropic"  # 默认

    def _default_model(self) -> str:
        """获取默认模型"""
        if self.provider == "anthropic":
            return "claude-sonnet-4-7"
        return "gpt-4o-mini"

    def _get_client(self):
        """获取 API 客户端"""
        if not self._client:
            if self.provider == "anthropic":
                import anthropic
                self._client = anthropic.Anthropic(api_key=self.api_key)
            elif self.provider == "openai":
                from openai import OpenAI
                self._client = OpenAI(api_key=self.api_key)
        return self._client

    @property
    def is_available(self) -> bool:
        """检查 LLM 是否可用"""
        return self._available

    def generate_questions(
        self,
        findings: list[DefenseFinding],
        record_content: str,
    ) -> list[DefenseFinding]:
        """
        将规则引擎发现扩展为更丰富的质疑角度

        Args:
            findings: 规则引擎检测到的防御发现列表
            record_content: 原始病历内容（用于上下文）

        Returns:
            扩展后的防御发现列表
        """
        if not self._available or not findings:
            return findings

        expanded = []
        for finding in findings:
            expanded_findings = self.expand_finding(finding, record_content)
            expanded.extend(expanded_findings)

        return expanded

    def expand_finding(
        self,
        finding: DefenseFinding,
        record_content: str,
    ) -> list[DefenseFinding]:
        """
        扩展单个防御发现，生成更丰富的质疑角度

        Args:
            finding: 原始防御发现
            record_content: 原始病历内容

        Returns:
            扩展后的防御发现列表（可能包含多个）
        """
        if not self._available:
            return [finding]

        # 构建提示词
        prompt = self._build_expansion_prompt(finding, record_content)

        try:
            response = self._call_llm(prompt)
            expanded = self._parse_llm_response(response, finding)
            return expanded
        except LLMAPIError:
            # LLM 调用失败时返回原始发现
            return [finding]

    def _build_expansion_prompt(
        self,
        finding: DefenseFinding,
        record_content: str,
    ) -> str:
        """构建 LLM 扩展提示词"""
        context_snippet = record_content[:1000] if len(record_content) > 1000 else record_content

        prompt = f"""你是一位专注于医疗诉讼的律师。你的任务是从「对方律师」的视角，对以下病历中发现的质疑点进行扩展分析。

【已有质疑点】
- 质疑模式ID: {finding.pattern_id}
- 质疑角度: {finding.question_angle}
- 匹配文本: {finding.matched_text}
- 严重程度: {finding.severity}/5
- 防御建议: {finding.defense_suggestion}

【病历内容摘要】
{context_snippet}

请从以下维度扩展这个质疑点，生成 1-3 个更具体的质疑角度（JSON数组格式）：

每个扩展质疑应包含：
1. "question_angle": 具体的质疑角度描述（像律师提问那样直接）
2. "severity": 该质疑角度的严重程度（1-5整数）
3. "defense_suggestion": 针对该质疑的防御建议

要求：
- 质疑角度应比原始更具体、更有攻击性
- 严重程度基于该角度对诉讼的潜在影响
- 防御建议应实际可行
- 只输出JSON数组，不要其他文字

输出格式示例：
[
  {{
    "question_angle": "手术记录显示时间为X，但入院时间为Y，时间矛盾如何解释？",
    "severity": 5,
    "defense_suggestion": "提供手术室排班系统记录作为时间佐证..."
  }}
]"""
        return prompt

    def _call_llm(self, prompt: str) -> str:
        """调用 LLM API"""
        client = self._get_client()
        last_error = None

        for attempt in range(self.max_retries):
            try:
                if self.provider == "anthropic":
                    response = client.messages.create(
                        model=self.model,
                        max_tokens=1024,
                        timeout=self.timeout,
                        messages=[
                            {
                                "role": "user",
                                "content": prompt,
                            }
                        ],
                    )
                    return response.content[0].text

                elif self.provider == "openai":
                    response = client.chat.completions.create(
                        model=self.model,
                        max_tokens=1024,
                        messages=[
                            {
                                "role": "user",
                                "content": prompt,
                            }
                        ],
                    )
                    return response.choices[0].message.content

            except Exception as e:
                last_error = e
                if attempt < self.max_retries - 1:
                    time.sleep(2 ** attempt)  # 指数退避
                    continue

        raise LLMAPIError(f"LLM API 调用失败（已重试 {self.max_retries} 次）: {last_error}")

    def _parse_llm_response(
        self,
        response: str,
        original_finding: DefenseFinding,
    ) -> list[DefenseFinding]:
        """解析 LLM 响应，生成新的 DefenseFinding"""
        import json
        import re

        findings = [original_finding]

        # 提取 JSON 数组
        json_match = re.search(r'\[[\s\S]*\]', response)
        if not json_match:
            return findings

        try:
            expansions = json.loads(json_match.group())
            if not isinstance(expansions, list):
                return findings

            for exp in expansions:
                if not isinstance(exp, dict):
                    continue

                question_angle = exp.get("question_angle", "")
                severity = exp.get("severity", original_finding.severity)
                defense_suggestion = exp.get("defense_suggestion", original_finding.defense_suggestion)

                if not question_angle:
                    continue

                # 限制严重程度在 1-5 范围内
                severity = max(1, min(5, int(severity)))

                new_finding = DefenseFinding(
                    pattern_id=f"{original_finding.pattern_id}_exp",
                    matched_text=original_finding.matched_text,
                    question_angle=question_angle,
                    defense_suggestion=defense_suggestion,
                    severity=severity,
                    location=original_finding.location,
                )
                findings.append(new_finding)

        except (json.JSONDecodeError, ValueError, KeyError):
            pass

        return findings


def create_llm_generator(no_llm: bool = False) -> LLMQuestionGenerator:
    """
    工厂函数：创建 LLM 生成器

    Args:
        no_llm: 是否禁用 LLM（降级模式）

    Returns:
        LLMQuestionGenerator 实例
    """
    if no_llm:
        return LLMQuestionGenerator(api_key=None)

    return LLMQuestionGenerator()


__all__ = ["LLMQuestionGenerator", "LLMAPIError", "create_llm_generator"]