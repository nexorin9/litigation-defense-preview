"""
CLI 入口点 (Command Line Interface)
使用 click 框架构建命令行界面
"""

import sys
from pathlib import Path
from typing import Optional

import click

from . import (
    MedicalRecord,
    DefenseReport,
)
from .emr_parser import EMRParser, EMRParserError, FileFormatError, ParseError
from .detection_engine import DetectionEngine
from .pattern_library import PatternLibrary
from .llm_generator import LLMQuestionGenerator, LLMAPIError, create_llm_generator
from .report_generator import ReportGenerator
from .validation import ValidationError, validate_medical_record, format_validation_errors
from .batch_analyzer import BatchAnalyzer, analyze_batch as batch_analyze
from .config import load_custom_patterns, ConfigError, validate_config_file
from .logging_config import configure_logging, get_logger

# 初始化日志记录器
_logger = None


@click.group(invoke_without_command=True)
@click.version_option(version="1.0.0", prog_name="emr-defense")
def cli():
    """
    病历诉讼防御预检工具

    输入病历后，模拟对方律师的质疑视角，
    自动生成「证据缺陷清单」和「防御建议报告」。

    帮助医务科和临床医生在病历归档前发现潜在诉讼风险点。
    """
    pass


@cli.command()
@click.argument(
    "file_or_dir",
    type=str,
    nargs=-1,
    required=False,
)
@click.option(
    "--format",
    "-f",
    "output_format",
    type=click.Choice(["markdown", "json", "html", "console"], case_sensitive=False),
    default="console",
    help="输出格式（默认 console）",
)
@click.option(
    "--no-llm",
    is_flag=True,
    default=False,
    help="跳过 LLM 扩展，使用纯规则引擎分析",
)
@click.option(
    "--output",
    "-o",
    type=str,
    default=None,
    help="输出文件路径（默认输出到控制台）",
)
@click.option(
    "--verbose",
    "-v",
    is_flag=True,
    default=False,
    help="显示详细日志",
)
@click.option(
    "--config",
    "-c",
    type=str,
    default=None,
    help="自定义质疑模式库配置文件路径（支持 YAML/JSON）",
)
@click.option(
    "--log-level",
    "-l",
    type=click.Choice(["DEBUG", "INFO", "WARNING", "ERROR"], case_sensitive=False),
    default="INFO",
    help="日志级别（默认 INFO）",
)
def analyze(
    file_or_dir: tuple[str, ...],
    output_format: str,
    no_llm: bool,
    output: Optional[str],
    verbose: bool,
    config: Optional[str],
    log_level: str,
):
    global _logger
    _logger = configure_logging(log_level=log_level, log_to_file=True, log_to_console=True)
    logger = get_logger("cli")
    logger.info(f"启动病历分析工具，日志级别: {log_level}")

    """
    分析病历文件或目录中的病历文件，生成防御报告。

    FILE_OR_DIR: 病历文件路径或目录路径（支持 json/txt/xml 格式）。
                如果是目录，将分析目录下所有支持的病历文件。

    省略 FILE_OR_DIR 时，从标准输入读取病历内容。
    """
    # 初始化组件
    logger.debug("初始化组件: EMRParser, PatternLibrary")
    parser = EMRParser()
    pattern_library = PatternLibrary()

    # 加载自定义质疑模式库
    if config:
        try:
            logger.info(f"加载自定义质疑模式库: {config}")
            if verbose:
                click.echo(f"正在加载自定义质疑模式库: {config}")
            is_valid, error_msg = validate_config_file(config)
            if not is_valid:
                logger.warning(f"配置文件格式错误: {error_msg}")
                click.echo(f"警告: 配置文件格式错误 - {error_msg}", err=True)
            else:
                loaded_patterns = load_custom_patterns(config, pattern_library)
                logger.info(f"成功加载 {len(loaded_patterns)} 个自定义质疑模式")
                if verbose:
                    click.echo(f"成功加载 {len(loaded_patterns)} 个自定义质疑模式")
        except ConfigError as e:
            logger.warning(f"加载配置文件失败: {e}")
            click.echo(f"警告: 加载配置文件失败 - {e}", err=True)
    else:
        logger.debug("使用默认质疑模式库")

    detection_engine = DetectionEngine(pattern_library=pattern_library)

    # 处理输入
    if not file_or_dir:
        # 从标准输入读取
        if verbose:
            click.echo("从标准输入读取病历数据...")
        try:
            content = sys.stdin.read()
            if not content.strip():
                click.echo("错误: 未提供病历数据", err=True)
                sys.exit(1)
            record = _parse_stdin_content(content, parser)
            _process_record(
                record,
                detection_engine,
                None,
                no_llm,
                output_format,
                output,
                verbose,
            )
        except Exception as e:
            click.echo(f"错误: 读取或解析病历失败 - {e}", err=True)
            sys.exit(1)
    else:
        paths = list(file_or_dir)
        for path_str in paths:
            path = Path(path_str)
            if not path.exists():
                click.echo(f"警告: 文件或目录不存在 - {path_str}", err=True)
                continue

            if path.is_dir():
                # 批量分析目录
                _analyze_directory(
                    path,
                    parser,
                    detection_engine,
                    no_llm,
                    output_format,
                    output,
                    verbose,
                )
            else:
                # 分析单个文件
                _analyze_file(
                    path,
                    parser,
                    detection_engine,
                    None,
                    no_llm,
                    output_format,
                    output,
                    verbose,
                )


def _parse_stdin_content(content: str, parser: EMRParser) -> MedicalRecord:
    """解析标准输入内容"""
    import json

    # 尝试解析为 JSON
    try:
        data = json.loads(content)
        if isinstance(data, dict):
            return MedicalRecord.from_dict(data)
    except (json.JSONDecodeError, KeyError):
        pass

    # 作为纯文本处理，创建基本病历
    return MedicalRecord(
        id="stdin_record",
        patient_id="unknown",
        record_type="OTHER",
        content=content.strip(),
        metadata={"source": "stdin"},
    )


def _analyze_directory(
    directory: Path,
    parser: EMRParser,
    detection_engine: DetectionEngine,
    no_llm: bool,
    output_format: str,
    output_path: Optional[str],
    verbose: bool,
):
    """批量分析目录中的病历文件"""
    logger = get_logger("cli")
    logger.info(f"开始批量分析目录: {directory}")

    # 查找支持的病历文件
    supported_extensions = [".json", ".txt", ".xml"]
    files = []
    for ext in supported_extensions:
        files.extend(directory.glob(f"*{ext}"))

    if not files:
        logger.warning(f"目录中未找到支持的病历文件: {directory}")
        click.echo(f"警告: 目录中未找到支持的病历文件 - {directory}", err=True)
        return

    logger.info(f"发现 {len(files)} 个病历文件，开始分析...")
    click.echo(f"发现 {len(files)} 个病历文件，开始分析...")

    all_reports = []
    for file_path in files:
        try:
            logger.debug(f"正在解析文件: {file_path}")
            record = parser.parse_file(file_path)
            logger.debug(f"正在检测病历: {file_path}")
            report = detection_engine.detect_and_report(record, analysis_mode="rule_only")
            all_reports.append((file_path.name, record, report))
            logger.info(f"✓ {file_path.name} - 风险评分: {report.overall_risk_score}/100")

            if verbose:
                risk_level = _get_risk_level(report.overall_risk_score)
                click.echo(f"  ✓ {file_path.name} - 风险评分: {report.overall_risk_score}/100 ({risk_level})")

        except Exception as e:
            logger.error(f"✗ {file_path.name} - 分析失败: {e}")
            click.echo(f"  ✗ {file_path.name} - 分析失败: {e}", err=True)

    # 生成汇总报告
    if all_reports:
        logger.info("生成汇总报告")
        _generate_summary_report(all_reports, output_format, output_path)


def _analyze_file(
    file_path: Path,
    parser: EMRParser,
    detection_engine: DetectionEngine,
    llm_generator: Optional[LLMQuestionGenerator],
    no_llm: bool,
    output_format: str,
    output_path: Optional[str],
    verbose: bool,
):
    """分析单个病历文件"""
    logger = get_logger("cli")
    logger.info(f"开始分析文件: {file_path}")

    try:
        if verbose:
            click.echo(f"正在分析文件: {file_path}")

        logger.debug(f"正在解析文件: {file_path}")
        record = parser.parse_file(file_path)
        logger.debug(f"病历解析完成，ID: {record.id}")

        _process_record(
            record,
            detection_engine,
            llm_generator,
            no_llm,
            output_format,
            output_path,
            verbose,
        )

        logger.info(f"文件分析完成: {file_path}")

    except FileFormatError as e:
        logger.error(f"文件格式不支持: {e}")
        click.echo(f"错误: 文件格式不支持 - {e}", err=True)
        sys.exit(1)
    except ParseError as e:
        logger.error(f"解析失败: {e}")
        click.echo(f"错误: 解析失败 - {e}", err=True)
        sys.exit(1)
    except EMRParserError as e:
        logger.error(f"病历解析器错误: {e}")
        click.echo(f"错误: 病历解析器错误 - {e}", err=True)
        sys.exit(1)
    except Exception as e:
        logger.exception(f"未知错误: {e}")
        click.echo(f"错误: 未知错误 - {e}", err=True)
        if verbose:
            import traceback
            traceback.print_exc()
        sys.exit(1)


def _process_record(
    record: MedicalRecord,
    detection_engine: DetectionEngine,
    llm_generator: Optional[LLMQuestionGenerator],
    no_llm: bool,
    output_format: str,
    output_path: Optional[str],
    verbose: bool,
):
    """处理单个病历记录"""
    logger = get_logger("cli")
    analysis_mode = "rule_only"
    logger.debug(f"开始处理病历: {record.id}")

    # 数据验证
    if verbose:
        click.echo("正在进行数据验证...")

    logger.debug("正在进行数据验证...")
    validation_errors = validate_medical_record(record)
    if validation_errors:
        error_msg = format_validation_errors(validation_errors)
        logger.warning(f"病历数据存在验证问题: {error_msg[:100]}...")
        click.echo(f"警告: 病历数据存在验证问题\n{error_msg}", err=True)
        # 验证问题不阻止分析，仅给出警告

    # 规则引擎检测
    if verbose:
        click.echo("正在进行规则引擎检测...")

    logger.debug("正在进行规则引擎检测...")
    report = detection_engine.detect_and_report(record, analysis_mode=analysis_mode)
    logger.info(f"规则引擎检测完成，发现 {len(report.findings)} 个问题")

    # LLM 扩展（如果启用且可用）
    if not no_llm:
        if llm_generator is None:
            llm_generator = create_llm_generator()

        if llm_generator.is_available:
            if verbose:
                click.echo("正在进行 LLM 扩展分析...")

            logger.debug("正在进行 LLM 扩展分析...")
            try:
                expanded_findings = llm_generator.expand_finding(report.findings)
                report.findings = expanded_findings
                report.analysis_mode = "rule_with_llm"
                logger.info(f"LLM 扩展完成，发现总数: {len(expanded_findings)}")
                if verbose:
                    click.echo(f"LLM 扩展完成，发现总数: {len(expanded_findings)}")
            except LLMAPIError as e:
                logger.warning(f"LLM API 调用失败，使用规则引擎结果: {e}")
                if verbose:
                    click.echo(f"警告: LLM API 调用失败，使用规则引擎结果 - {e}")
        else:
            logger.info("未检测到 LLM API 密钥，使用纯规则引擎分析")
            if verbose:
                click.echo("提示: 未检测到 LLM API 密钥，使用纯规则引擎分析")
    else:
        logger.info("已跳过 LLM 扩展（--no-llm 模式）")
        if verbose:
            click.echo("已跳过 LLM 扩展（--no-llm 模式）")

    # 生成输出
    logger.debug("正在生成报告...")
    generator = ReportGenerator(report)

    if output_format == "console":
        generator.print_to_console()
    else:
        if output_format == "markdown":
            content = generator.generate_markdown()
        elif output_format == "json":
            content = generator.generate_json()
        elif output_format == "html":
            content = generator.generate_html()
        else:
            content = generator.generate_markdown()

        if output_path:
            output_file = Path(output_path)
            output_file.write_text(content, encoding="utf-8")
            logger.info(f"报告已保存到: {output_file}")
            click.echo(f"报告已保存到: {output_file}")
        else:
            click.echo(content)

    logger.info(f"病历处理完成: {record.id}")


def _generate_summary_report(
    all_reports: list[tuple[str, MedicalRecord, DefenseReport]],
    output_format: str,
    output_path: Optional[str],
):
    """生成批量分析的汇总报告"""
    total_files = len(all_reports)
    total_findings = sum(len(r.findings) for _, _, r in all_reports)
    high_risk_count = sum(1 for _, _, r in all_reports if r.overall_risk_score >= 80)
    medium_risk_count = sum(1 for _, _, r in all_reports if 40 <= r.overall_risk_score < 80)
    low_risk_count = sum(1 for _, _, r in all_reports if r.overall_risk_score < 40)

    summary_lines = [
        "# 病历批量分析汇总报告",
        "",
        f"**分析时间**: {_format_datetime()}",
        f"**文件总数**: {total_files}",
        f"**发现问题总数**: {total_findings}",
        "",
        "## 风险分布",
        "",
        f"- 高危文件（≥80分）: {high_risk_count}",
        f"- 中危文件（40-79分）: {medium_risk_count}",
        f"- 低危文件（<40分）: {low_risk_count}",
        "",
        "## 文件明细",
        "",
    ]

    for filename, _, report in sorted(all_reports, key=lambda x: x[2].overall_risk_score, reverse=True):
        risk_stars = _risk_score_to_stars(report.overall_risk_score)
        risk_level = _get_risk_level(report.overall_risk_score)
        summary_lines.append(
            f"- **{filename}**: {report.overall_risk_score}/100 {risk_stars} ({risk_level}) - "
            f"发现 {len(report.findings)} 个问题"
        )

    summary_content = "\n".join(summary_lines)

    if output_path:
        output_file = Path(output_path)
        output_file.write_text(summary_content, encoding="utf-8")
        click.echo(f"\n汇总报告已保存到: {output_file}")
    else:
        click.echo("\n" + summary_content)


def _get_risk_level(score: float) -> str:
    """获取风险等级描述"""
    if score >= 80:
        return "极高危"
    elif score >= 60:
        return "高危"
    elif score >= 40:
        return "中危"
    elif score >= 20:
        return "低危"
    else:
        return "极低危"


def _risk_score_to_stars(score: float) -> str:
    """将风险评分转换为星级显示"""
    if score >= 80:
        return "★★★★★"
    elif score >= 60:
        return "★★★★"
    elif score >= 40:
        return "★★★"
    elif score >= 20:
        return "★★"
    else:
        return "★"


def _format_datetime(dt=None) -> str:
    """格式化日期时间"""
    from datetime import datetime

    if dt is None:
        dt = datetime.now()
    return dt.strftime("%Y-%m-%d %H:%M:%S")


@cli.command(name="batch")
@click.argument(
    "directory",
    type=str,
    nargs=1,
    required=True,
)
@click.option(
    "--format",
    "-f",
    "output_format",
    type=click.Choice(["console", "json"], case_sensitive=False),
    default="console",
    help="输出格式（默认 console）",
)
@click.option(
    "--no-llm",
    is_flag=True,
    default=False,
    help="跳过 LLM 扩展，使用纯规则引擎分析",
)
@click.option(
    "--output",
    "-o",
    type=str,
    default=None,
    help="输出文件路径（默认输出到控制台）",
)
@click.option(
    "--verbose",
    "-v",
    is_flag=True,
    default=False,
    help="显示详细日志",
)
@click.option(
    "--recursive",
    "-r",
    is_flag=True,
    default=False,
    help="递归搜索子目录",
)
@click.option(
    "--config",
    "-c",
    type=str,
    default=None,
    help="自定义质疑模式库配置文件路径（支持 YAML/JSON）",
)
@click.option(
    "--log-level",
    "-l",
    type=click.Choice(["DEBUG", "INFO", "WARNING", "ERROR"], case_sensitive=False),
    default="INFO",
    help="日志级别（默认 INFO）",
)
def batch(
    directory: str,
    output_format: str,
    no_llm: bool,
    output: Optional[str],
    verbose: bool,
    recursive: bool,
    config: Optional[str],
    log_level: str,
):
    global _logger
    _logger = configure_logging(log_level=log_level, log_to_file=True, log_to_console=True)
    logger = get_logger("cli")
    logger.info(f"启动批量分析工具，日志级别: {log_level}")
    """
    批量分析目录中的所有病历文件，生成汇总报告。

    DIRECTORY: 病历文件目录路径。

    示例:
        emr-defense batch data/
        emr-defense batch data/ --format json --output summary.json
        emr-defense batch data/ --verbose --recursive
    """
    logger.info(f"开始批量分析目录: {directory}")
    try:
        batch_report = batch_analyze(
            directory=directory,
            no_llm=no_llm,
            output_format=output_format,
            verbose=verbose,
            recursive=recursive,
            config_path=config,
        )

        # 如果指定了输出文件且是 JSON 格式，保存文件
        if output and output_format == "json":
            import json

            output_file = Path(output)
            output_file.write_text(
                json.dumps(batch_report.to_dict(), ensure_ascii=False, indent=2),
                encoding="utf-8",
            )
            click.echo(f"汇总报告已保存到: {output_file}")

    except FileNotFoundError as e:
        click.echo(f"错误: {e}", err=True)
        sys.exit(1)
    except NotADirectoryError as e:
        click.echo(f"错误: {e}", err=True)
        sys.exit(1)
    except ValueError as e:
        click.echo(f"错误: {e}", err=True)
        sys.exit(1)
    except Exception as e:
        click.echo(f"错误: 批量分析失败 - {e}", err=True)
        if verbose:
            import traceback

            traceback.print_exc()
        sys.exit(1)


# 导出 cli 实例供 __main__.py 使用
__all__ = ["cli", "analyze", "batch"]