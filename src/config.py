"""
配置加载模块 (Configuration Loader)
支持从 YAML/JSON 文件加载自定义质疑模式库
"""

import json
from pathlib import Path
from typing import Optional

import yaml

from . import PatternType, QuestionPattern
from .pattern_library import PatternLibrary


class ConfigError(Exception):
    """配置加载错误异常"""
    pass


def load_custom_patterns(
    config_path: str | Path,
    pattern_library: Optional[PatternLibrary] = None
) -> list[QuestionPattern]:
    """
    从 YAML 或 JSON 配置文件加载自定义质疑模式

    Args:
        config_path: 配置文件路径（支持 .yaml/.yml/.json）
        pattern_library: 可选，要添加模式的质疑模式库实例

    Returns:
        加载的 QuestionPattern 列表

    Raises:
        ConfigError: 配置文件不存在或格式错误
    """
    config_path = Path(config_path)

    if not config_path.exists():
        raise ConfigError(f"配置文件不存在: {config_path}")

    suffix = config_path.suffix.lower()

    try:
        if suffix in (".yaml", ".yml"):
            with open(config_path, "r", encoding="utf-8") as f:
                data = yaml.safe_load(f)
        elif suffix == ".json":
            with open(config_path, "r", encoding="utf-8") as f:
                data = json.load(f)
        else:
            raise ConfigError(f"不支持的配置文件格式: {suffix}，仅支持 .yaml/.yml/.json")
    except (yaml.YAMLError, json.JSONDecodeError) as e:
        raise ConfigError(f"配置文件解析失败: {e}")
    except Exception as e:
        raise ConfigError(f"读取配置文件失败: {e}")

    patterns = _parse_patterns_from_data(data)

    if pattern_library is not None:
        for pattern in patterns:
            pattern_library.add_pattern(pattern)

    return patterns


def _parse_patterns_from_data(data: dict) -> list[QuestionPattern]:
    """
    从配置数据中解析质疑模式列表

    Args:
        data: 解析后的配置字典

    Returns:
        QuestionPattern 列表

    Raises:
        ConfigError: 数据格式错误
    """
    if not isinstance(data, dict):
        raise ConfigError("配置文件根对象必须是字典")

    patterns_data = data.get("patterns")
    if patterns_data is None:
        raise ConfigError("配置文件缺少 'patterns' 字段")

    if not isinstance(patterns_data, list):
        raise ConfigError("'patterns' 字段必须是数组")

    patterns = []
    for i, pattern_data in enumerate(patterns_data):
        if not isinstance(pattern_data, dict):
            raise ConfigError(f"patterns[{i}] 必须是对象")

        try:
            pattern = _parse_single_pattern(pattern_data)
            patterns.append(pattern)
        except (ValueError, KeyError) as e:
            raise ConfigError(f"patterns[{i}] 解析失败: {e}")

    return patterns


def _parse_single_pattern(data: dict) -> QuestionPattern:
    """
    解析单个质疑模式

    Args:
        data: 模式数据字典

    Returns:
        QuestionPattern 实例

    Raises:
        KeyError: 缺少必需字段
        ValueError: 字段值无效
    """
    # 必需字段
    pattern_id = data["id"]
    pattern_type_str = data["pattern_type"]
    description = data["description"]

    # 可选字段
    keywords = data.get("keywords", [])
    severity = data.get("severity", 3)
    defense_suggestion = data.get("defense_suggestion", "")

    # 类型转换
    try:
        pattern_type = PatternType(pattern_type_str)
    except ValueError:
        valid_types = [t.value for t in PatternType]
        raise ValueError(f"无效的 pattern_type: '{pattern_type_str}'，有效值: {valid_types}")

    if not isinstance(keywords, list):
        raise ValueError("keywords 必须是数组")
    if not all(isinstance(k, str) for k in keywords):
        raise ValueError("keywords 数组中的所有元素必须是字符串")

    if not isinstance(severity, int):
        raise ValueError("severity 必须是整数")
    if severity < 1 or severity > 5:
        raise ValueError("severity 必须在 1-5 之间")

    if not isinstance(defense_suggestion, str):
        raise ValueError("defense_suggestion 必须是字符串")

    return QuestionPattern(
        id=pattern_id,
        pattern_type=pattern_type,
        description=description,
        keywords=keywords,
        severity=severity,
        defense_suggestion=defense_suggestion,
    )


def validate_config_file(config_path: str | Path) -> tuple[bool, Optional[str]]:
    """
    验证配置文件格式是否正确

    Args:
        config_path: 配置文件路径

    Returns:
        (是否有效, 错误信息或 None)
    """
    try:
        load_custom_patterns(config_path)
        return True, None
    except ConfigError as e:
        return False, str(e)
