"""
批量分析模块 (Batch Analyzer)
支持对目录中的多个病历文件进行批量分析
"""

import json
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Optional, Union

from rich.console import Console
from rich.progress import Progress, SpinnerColumn, TextColumn, BarColumn, TaskProgressColumn
from rich.table import Table

from . import MedicalRecord, DefenseReport, DefenseFinding
from .emr_parser import EMRParser, EMRParserError
from .detection_engine import DetectionEngine
from .pattern_library import PatternLibrary
from .llm_generator import LLMQuestionGenerator, create_llm_generator
from .config import load_custom_patterns
from .logging_config import get_logger


@dataclass
class BatchAnalysisResult:
    """批量分析单个文件的结果"""

    file_path: Path
    filename: str
    record: Optional[MedicalRecord]
    report: Optional[DefenseReport]
    error: Optional[str] = None
    success: bool = False


@dataclass
class BatchReport:
    """批量分析汇总报告"""

    total_files: int
    successful_files: int
    failed_files: int
    total_findings: int
    high_risk_count: int
    medium_risk_count: int
    low_risk_count: int
    results: list[BatchAnalysisResult] = field(default_factory=list)
    analyzed_at: datetime = field(default_factory=datetime.now)

    def to_dict(self) -> dict:
        """转换为字典"""
        return {
            "total_files": self.total_files,
            "successful_files": self.successful_files,
            "failed_files": self.failed_files,
            "total_findings": self.total_findings,
            "high_risk_count": self.high_risk_count,
            "medium_risk_count": self.medium_risk_count,
            "low_risk_count": self.low_risk_count,
            "risk_distribution": {
                "high_risk": self.high_risk_count,
                "medium_risk": self.medium_risk_count,
                "low_risk": self.low_risk_count,
            },
            "analyzed_at": self.analyzed_at.isoformat(),
            "files": [
                {
                    "filename": r.filename,
                    "success": r.success,
                    "error": r.error,
                    "risk_score": r.report.overall_risk_score if r.report else None,
                    "findings_count": len(r.report.findings) if r.report else 0,
                }
                for r in self.results
            ],
        }


class BatchAnalyzer:
    """
    批量病历分析器

    支持对目录中的多个病历文件进行批量分析，
    生成汇总报告和统计信息。

    Example:
        >>> analyzer = BatchAnalyzer()
        >>> report = analyzer.analyze_batch("data/")
        >>> print(f"分析了 {report.total_files} 个文件")
    """

    def __init__(
        self,
        pattern_library: Optional[PatternLibrary] = None,
        llm_generator: Optional[LLMQuestionGenerator] = None,
        no_llm: bool = False,
        verbose: bool = False,
    ):
        """
        初始化批量分析器

        Args:
            pattern_library: 质疑模式库（默认创建新实例）
            llm_generator: LLM 质疑生成器（默认自动检测）
            no_llm: 是否跳过 LLM 扩展（默认 False）
            verbose: 是否显示详细日志（默认 False）
        """
        self.pattern_library = pattern_library or PatternLibrary()
        self.detection_engine = DetectionEngine(pattern_library=self.pattern_library)
        self.parser = EMRParser()

        self.no_llm = no_llm
        self.verbose = verbose

        # LLM 生成器
        if not no_llm:
            self.llm_generator = llm_generator or create_llm_generator()
        else:
            self.llm_generator = None

        self.console = Console()
        self.logger = get_logger("batch_analyzer")

    def analyze_batch(
        self,
        directory: Union[str, Path],
        output_format: str = "console",
        recursive: bool = False,
    ) -> BatchReport:
        """
        批量分析目录中的病历文件

        Args:
            directory: 目录路径
            output_format: 输出格式（console/json/markdown/html）
            recursive: 是否递归搜索子目录（默认 False）

        Returns:
            BatchReport: 批量分析汇总报告
        """
        self.logger.info(f"开始批量分析目录: {directory}")
        directory = Path(directory)

        if not directory.exists():
            self.logger.error(f"目录不存在: {directory}")
            raise FileNotFoundError(f"目录不存在: {directory}")

        if not directory.is_dir():
            self.logger.error(f"不是有效的目录: {directory}")
            raise NotADirectoryError(f"不是有效的目录: {directory}")

        # 查找病历文件
        files = self._find_medical_record_files(directory, recursive)
        self.logger.info(f"发现 {len(files)} 个病历文件")

        if not files:
            self.logger.warning(f"目录中未找到支持的病历文件: {directory}")
            raise ValueError(f"目录中未找到支持的病历文件: {directory}")

        # 显示进度条并分析
        results = []
        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            BarColumn(),
            TaskProgressColumn(),
            console=self.console,
        ) as progress:
            task = progress.add_task(
                f"[cyan]正在分析 {len(files)} 个文件...",
                total=len(files),
            )

            for file_path in files:
                result = self._analyze_single_file(file_path)
                results.append(result)
                progress.advance(task)

                if self.verbose and result.success:
                    risk_level = self._get_risk_level(result.report.overall_risk_score)
                    progress.print(
                        f"  ✓ {result.filename} - "
                        f"风险评分: {result.report.overall_risk_score}/100 ({risk_level})"
                    )
                elif self.verbose and not result.success:
                    progress.print(f"  ✗ {result.filename} - {result.error}")

        # 生成汇总报告
        batch_report = self.aggregate_report(results)

        # 输出结果
        if output_format == "console":
            self._print_batch_summary(batch_report)
        elif output_format == "json":
            self._print_json_report(batch_report)

        return batch_report

    def _find_medical_record_files(
        self,
        directory: Path,
        recursive: bool = False,
    ) -> list[Path]:
        """查找目录中的病历文件"""
        supported_extensions = [".json", ".txt", ".xml"]
        files = []

        if recursive:
            pattern = "**/*"
        else:
            pattern = "*"

        for ext in supported_extensions:
            files.extend(directory.glob(f"{pattern}{ext}"))

        # 排序确保一致性
        files.sort()
        return files

    def _analyze_single_file(self, file_path: Path) -> BatchAnalysisResult:
        """分析单个病历文件"""
        self.logger.debug(f"开始分析文件: {file_path}")
        result = BatchAnalysisResult(
            file_path=file_path,
            filename=file_path.name,
            record=None,
            report=None,
            error=None,
            success=False,
        )

        try:
            # 解析病历
            record = self.parser.parse_file(file_path)
            result.record = record
            self.logger.debug(f"病历解析完成: {file_path.name}")

            # 规则引擎检测
            report = self.detection_engine.detect_and_report(
                record, analysis_mode="rule_only"
            )
            result.report = report
            self.logger.debug(f"规则引擎检测完成: {file_path.name}, 发现 {len(report.findings)} 个问题")

            # LLM 扩展（如果启用）
            if self.llm_generator and self.llm_generator.is_available:
                try:
                    expanded_findings = self.llm_generator.expand_finding(
                        report.findings
                    )
                    report.findings = expanded_findings
                    report.analysis_mode = "rule_with_llm"
                    self.logger.debug(f"LLM 扩展完成: {file_path.name}, 发现 {len(expanded_findings)} 个问题")
                except Exception as e:
                    self.logger.warning(f"LLM 扩展失败: {file_path.name}, 错误: {e}")
                    if self.verbose:
                        self.console.print(
                            f"[yellow]警告: LLM 扩展失败 - {e}[/yellow]"
                        )

            result.success = True
            self.logger.info(f"✓ {file_path.name} - 风险评分: {report.overall_risk_score}/100")

        except EMRParserError as e:
            self.logger.error(f"✗ {file_path.name} - 解析错误: {e}")
            result.error = f"解析错误: {e}"
        except Exception as e:
            self.logger.error(f"✗ {file_path.name} - 未知错误: {e}")
            result.error = f"未知错误: {e}"

        return result

    def aggregate_report(self, results: list[BatchAnalysisResult]) -> BatchReport:
        """
        将多个分析结果汇总为批量报告

        Args:
            results: 单个文件分析结果列表

        Returns:
            BatchReport: 汇总报告
        """
        successful = [r for r in results if r.success]
        failed = [r for r in results if not r.success]

        total_findings = sum(len(r.report.findings) for r in successful if r.report)
        high_risk = sum(
            1 for r in successful if r.report and r.report.overall_risk_score >= 80
        )
        medium_risk = sum(
            1
            for r in successful
            if r.report and 40 <= r.report.overall_risk_score < 80
        )
        low_risk = sum(
            1 for r in successful if r.report and r.report.overall_risk_score < 40
        )

        return BatchReport(
            total_files=len(results),
            successful_files=len(successful),
            failed_files=len(failed),
            total_findings=total_findings,
            high_risk_count=high_risk,
            medium_risk_count=medium_risk,
            low_risk_count=low_risk,
            results=results,
            analyzed_at=datetime.now(),
        )

    def _print_batch_summary(self, batch_report: BatchReport):
        """打印批量分析汇总到控制台"""
        self.console.print()

        # 标题
        self.console.print(
            "[bold cyan]病历批量分析汇总报告[/bold cyan]",
            style="cyan",
        )
        self.console.print()

        # 统计信息表
        stats_table = Table(show_header=False, box=None)
        stats_table.add_column("指标", style="cyan")
        stats_table.add_column("数值", style="white")

        stats_table.add_row("分析时间", batch_report.analyzed_at.strftime("%Y-%m-%d %H:%M:%S"))
        stats_table.add_row("文件总数", str(batch_report.total_files))
        stats_table.add_row("成功分析", str(batch_report.successful_files))
        stats_table.add_row("分析失败", str(batch_report.failed_files))
        stats_table.add_row("发现问题总数", str(batch_report.total_findings))

        self.console.print(stats_table)
        self.console.print()

        # 风险分布
        risk_table = Table(title="风险分布", show_header=True)
        risk_table.add_column("风险等级", style="cyan")
        risk_table.add_column("文件数", style="white")
        risk_table.add_column("说明", style="dim")

        risk_table.add_row(
            "[red]高危 (≥80分)[/red]",
            str(batch_report.high_risk_count),
            "需要立即关注",
        )
        risk_table.add_row(
            "[yellow]中危 (40-79分)[/yellow]",
            str(batch_report.medium_risk_count),
            "建议复查",
        )
        risk_table.add_row(
            "[green]低危 (<40分)[/green]",
            str(batch_report.low_risk_count),
            "基本正常",
        )

        self.console.print(risk_table)
        self.console.print()

        # 文件明细表
        if batch_report.results:
            file_table = Table(
                title="文件明细（按风险评分降序）",
                show_header=True,
            )
            file_table.add_column("文件名", style="cyan")
            file_table.add_column("状态", style="white")
            file_table.add_column("风险评分", style="white")
            file_table.add_column("问题数", style="white")
            file_table.add_column("风险等级", style="white")

            # 按风险评分排序
            sorted_results = sorted(
                [r for r in batch_report.results if r.success],
                key=lambda x: x.report.overall_risk_score if x.report else 0,
                reverse=True,
            )

            for result in sorted_results:
                if result.report:
                    score = result.report.overall_risk_score
                    risk_level = self._get_risk_level(score)
                    risk_color = self._get_risk_color(score)
                    findings_count = len(result.report.findings)
                    stars = self._risk_score_to_stars(score)

                    file_table.add_row(
                        result.filename,
                        "[green]✓ 成功[/green]",
                        f"{score}/100 {stars}",
                        str(findings_count),
                        risk_color,
                    )
                else:
                    file_table.add_row(
                        result.filename,
                        f"[red]✗ 失败: {result.error}[/red]",
                        "-",
                        "-",
                        "-",
                    )

            self.console.print(file_table)

    def _print_json_report(self, batch_report: BatchReport):
        """打印 JSON 格式报告"""
        import json

        report_dict = batch_report.to_dict()
        self.console.print(json.dumps(report_dict, ensure_ascii=False, indent=2))

    def _get_risk_level(self, score: float) -> str:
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

    def _get_risk_color(self, score: float) -> str:
        """获取风险等级颜色"""
        if score >= 80:
            return "[red]极高危[/red]"
        elif score >= 60:
            return "[red]高危[/red]"
        elif score >= 40:
            return "[yellow]中危[/yellow]"
        elif score >= 20:
            return "[green]低危[/green]"
        else:
            return "[green]极低危[/green]"

    def _risk_score_to_stars(self, score: float) -> str:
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


def analyze_batch(
    directory: Union[str, Path],
    no_llm: bool = False,
    output_format: str = "console",
    verbose: bool = False,
    recursive: bool = False,
    config_path: Optional[str] = None,
) -> BatchReport:
    """
    便捷函数：批量分析目录中的病历文件

    Args:
        directory: 目录路径
        no_llm: 是否跳过 LLM 扩展
        output_format: 输出格式
        verbose: 是否显示详细日志
        recursive: 是否递归搜索子目录
        config_path: 自定义质疑模式库配置文件路径

    Returns:
        BatchReport: 批量分析汇总报告
    """
    logger = get_logger("batch_analyzer")
    logger.info(f"批量分析函数开始: {directory}")
    pattern_library = PatternLibrary()

    # 加载自定义质疑模式库
    if config_path:
        try:
            logger.info(f"加载自定义质疑模式库: {config_path}")
            loaded_patterns = load_custom_patterns(config_path, pattern_library)
            logger.info(f"成功加载 {len(loaded_patterns)} 个自定义质疑模式")
            if verbose:
                print(f"成功加载 {len(loaded_patterns)} 个自定义质疑模式")
        except Exception as e:
            logger.warning(f"加载配置文件失败: {e}")
            if verbose:
                print(f"警告: 加载配置文件失败 - {e}")

    analyzer = BatchAnalyzer(pattern_library=pattern_library, no_llm=no_llm, verbose=verbose)
    return analyzer.analyze_batch(
        directory=directory,
        output_format=output_format,
        recursive=recursive,
    )