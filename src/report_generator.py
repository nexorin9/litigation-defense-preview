"""
报告生成模块 (Report Generator)
将 DefenseReport 转换为可读的 Markdown/JSON/HTML 格式报告
支持控制台彩色输出
"""

import json
from datetime import datetime
from pathlib import Path
from typing import Optional, Union

from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.text import Text
from rich.markdown import Markdown

from . import DefenseReport, DefenseFinding, PatternType


class ReportGenerator:
    """
    防御报告生成器

    支持多种输出格式：
    - Markdown: 便于阅读和分享
    - JSON: 便于程序处理
    - HTML: 便于打印和归档
    - Console: 终端彩色输出

    Attributes:
        report: 要生成的防御报告
        show_severity_stars: 是否用星级显示严重程度
    """

    def __init__(self, report: DefenseReport, show_severity_stars: bool = True):
        """
        初始化报告生成器

        Args:
            report: 防御报告对象
            show_severity_stars: 是否用星级显示严重程度（默认 True）
        """
        self.report = report
        self.show_severity_stars = show_severity_stars

    def generate_markdown(self) -> str:
        """
        生成 Markdown 格式报告

        Returns:
            Markdown 格式的报告字符串
        """
        lines = []

        # 标题
        lines.append(f"# 病历诉讼防御预检报告")
        lines.append("")
        lines.append(f"**报告编号**: {self.report.record_id}")
        lines.append(f"**生成时间**: {self._format_datetime(self.report.generated_at)}")
        lines.append(f"**分析模式**: {self._get_analysis_mode_text()}")
        lines.append(f"**整体风险评分**: {self.report.overall_risk_score}/100")
        lines.append("")

        # 风险等级可视化
        risk_level = self._get_risk_level(self.report.overall_risk_score)
        risk_stars = self._risk_score_to_stars(self.report.overall_risk_score)
        lines.append(f"**风险等级**: {risk_stars} {risk_level}")
        lines.append("")

        # 摘要
        lines.append("## 摘要")
        lines.append("")
        if self.report.summary:
            lines.append(self.report.summary)
        else:
            lines.append("未发现明显的诉讼风险点。")
        lines.append("")

        # 高危发现（前3个）
        high_severity_findings = self.report.get_high_severity_findings(threshold=4)
        if high_severity_findings:
            lines.append("## 高危问题（需重点关注）")
            lines.append("")
            for i, finding in enumerate(high_severity_findings[:3], 1):
                lines.append(f"### {i}. {finding.question_angle}")
                lines.append("")
                lines.append(f"- **严重程度**: {self._severity_to_stars(finding.severity)} ({finding.severity}/5)")
                lines.append(f"- **匹配文本**: {finding.matched_text}")
                lines.append(f"- **防御建议**: {finding.defense_suggestion}")
                if finding.location:
                    lines.append(f"- **位置**: {finding.location}")
                lines.append("")

        # 所有发现列表
        lines.append("## 完整缺陷清单")
        lines.append("")

        if not self.report.findings:
            lines.append("*未发现缺陷*")
        else:
            # 按类型分组
            findings_by_type = self._group_findings_by_type()

            for pattern_type, findings in findings_by_type.items():
                lines.append(f"### {pattern_type} ({len(findings)} 项)")
                lines.append("")

                for finding in findings:
                    severity_icons = self._severity_to_stars(finding.severity)
                    lines.append(f"- **{severity_icons}** {finding.question_angle}")
                    lines.append(f"  - 匹配内容: {finding.matched_text[:100]}{'...' if len(finding.matched_text) > 100 else ''}")
                    lines.append(f"  - 防御建议: {finding.defense_suggestion}")
                    lines.append("")

        # 页脚
        lines.append("---")
        lines.append("")
        lines.append("*本报告由病历诉讼防御预检系统自动生成，仅供参考。*")
        lines.append("*如需法律咨询，请联系专业医疗法律顾问。*")

        return "\n".join(lines)

    def generate_json(self) -> str:
        """
        生成 JSON 格式报告

        Returns:
            JSON 格式的报告字符串
        """
        report_dict = self.report.to_dict()

        # 添加额外元数据
        report_dict["_metadata"] = {
            "generated_at": self._format_datetime(self.report.generated_at),
            "risk_level": self._get_risk_level(self.report.overall_risk_score),
            "analysis_mode_text": self._get_analysis_mode_text(),
            "high_severity_count": len(self.report.get_high_severity_findings(threshold=4)),
            "findings_by_type": self._group_findings_by_type(as_dicts=True),
        }

        return json.dumps(report_dict, ensure_ascii=False, indent=2)

    def generate_html(self) -> str:
        """
        生成 HTML 格式报告（带样式）

        Returns:
            HTML 格式的报告字符串
        """
        risk_level = self._get_risk_level(self.report.overall_risk_score)
        risk_color = self._get_risk_color(self.report.overall_risk_score)
        risk_stars = self._risk_score_to_stars(self.report.overall_risk_score)

        findings_html = self._generate_findings_html()
        high_severity_findings = self.report.get_high_severity_findings(threshold=4)
        high_severity_html = self._generate_high_severity_html(high_severity_findings) if high_severity_findings else ""

        html = f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>病历诉讼防御预检报告 - {self.report.record_id}</title>
    <style>
        * {{
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }}
        body {{
            font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif;
            line-height: 1.6;
            color: #333;
            background-color: #f5f5f5;
            padding: 20px;
        }}
        .container {{
            max-width: 900px;
            margin: 0 auto;
            background: white;
            border-radius: 8px;
            box-shadow: 0 2px 10px rgba(0,0,0,0.1);
            overflow: hidden;
        }}
        .header {{
            background: linear-gradient(135deg, #2c3e50 0%, #3498db 100%);
            color: white;
            padding: 30px;
            text-align: center;
        }}
        .header h1 {{
            font-size: 28px;
            margin-bottom: 10px;
        }}
        .header .meta {{
            font-size: 14px;
            opacity: 0.9;
        }}
        .risk-banner {{
            padding: 20px 30px;
            text-align: center;
            background-color: {"#fff3cd" if risk_level == "中危" else "#f8d7da" if risk_level == "高危" else "#d4edda"};
            border-bottom: 1px solid #dee2e6;
        }}
        .risk-score {{
            font-size: 48px;
            font-weight: bold;
            color: {risk_color};
        }}
        .risk-level {{
            font-size: 24px;
            margin-top: 5px;
            color: {risk_color};
        }}
        .summary {{
            padding: 25px 30px;
            border-bottom: 1px solid #dee2e6;
        }}
        .summary h2 {{
            color: #2c3e50;
            margin-bottom: 15px;
            font-size: 20px;
        }}
        .high-severity {{
            padding: 25px 30px;
            background-color: #fff5f5;
            border-bottom: 1px solid #dee2e6;
        }}
        .high-severity h2 {{
            color: #c0392b;
            margin-bottom: 15px;
            font-size: 20px;
        }}
        .finding-item {{
            background: white;
            border-left: 4px solid #c0392b;
            padding: 15px 20px;
            margin-bottom: 15px;
            border-radius: 4px;
            box-shadow: 0 1px 3px rgba(0,0,0,0.1);
        }}
        .finding-item h3 {{
            color: #2c3e50;
            margin-bottom: 10px;
            font-size: 16px;
        }}
        .finding-meta {{
            display: flex;
            gap: 20px;
            margin-bottom: 10px;
            font-size: 14px;
            color: #666;
        }}
        .finding-matched {{
            background: #f8f9fa;
            padding: 10px;
            border-radius: 4px;
            margin-bottom: 10px;
            font-size: 14px;
            color: #555;
        }}
        .finding-suggestion {{
            background: #e8f4f8;
            padding: 10px;
            border-radius: 4px;
            font-size: 14px;
            color: #2980b9;
        }}
        .all-findings {{
            padding: 25px 30px;
        }}
        .all-findings h2 {{
            color: #2c3e50;
            margin-bottom: 20px;
            font-size: 20px;
        }}
        .type-section {{
            margin-bottom: 25px;
        }}
        .type-section h3 {{
            color: #34495e;
            font-size: 16px;
            margin-bottom: 10px;
            padding-bottom: 5px;
            border-bottom: 2px solid #3498db;
        }}
        .footer {{
            padding: 20px 30px;
            background: #f8f9fa;
            text-align: center;
            font-size: 12px;
            color: #999;
        }}
        .severity-badge {{
            display: inline-block;
            padding: 2px 8px;
            border-radius: 12px;
            font-size: 12px;
            font-weight: bold;
        }}
        .severity-5 {{ background: #dc3545; color: white; }}
        .severity-4 {{ background: #fd7e14; color: white; }}
        .severity-3 {{ background: #ffc107; color: #333; }}
        .severity-2 {{ background: #28a745; color: white; }}
        .severity-1 {{ background: #6c757d; color: white; }}
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>病历诉讼防御预检报告</h1>
            <div class="meta">
                报告编号: {self.report.record_id} |
                生成时间: {self._format_datetime(self.report.generated_at)} |
                分析模式: {self._get_analysis_mode_text()}
            </div>
        </div>

        <div class="risk-banner">
            <div class="risk-score">{self.report.overall_risk_score}</div>
            <div class="risk-level">{risk_stars} {risk_level}</div>
        </div>

        <div class="summary">
            <h2>📋 摘要</h2>
            <p>{self.report.summary if self.report.summary else "未发现明显的诉讼风险点。"}</p>
        </div>

        {high_severity_html}

        <div class="all-findings">
            <h2>📝 完整缺陷清单</h2>
            {findings_html}
        </div>

        <div class="footer">
            <p>本报告由病历诉讼防御预检系统自动生成，仅供参考。</p>
            <p>如需法律咨询，请联系专业医疗法律顾问。</p>
        </div>
    </div>
</body>
</html>"""
        return html

    def print_to_console(self, console: Optional[Console] = None) -> None:
        """
        在控制台打印彩色报告

        Args:
            console: Rich Console 对象，默认创建新实例
        """
        if console is None:
            console = Console()

        # 标题
        console.print()
        console.print(Panel(
            "[bold blue]病历诉讼防御预检报告[/bold blue]",
            subtitle=f"报告编号: {self.report.record_id}",
            border_style="blue"
        ))
        console.print()

        # 风险评分
        risk_level = self._get_risk_level(self.report.overall_risk_score)
        risk_color = self._get_risk_color(self.report.overall_risk_score)
        risk_stars = self._risk_score_to_stars(self.report.overall_risk_score)

        console.print(f"[bold]整体风险评分:[/bold] [bold {risk_color}]{self.report.overall_risk_score}/100[/bold {risk_color}] {risk_stars}")
        console.print(f"[bold]风险等级:[/bold] [bold {risk_color}]{risk_level}[/bold {risk_color}]")
        console.print(f"[bold]分析模式:[/bold] {self._get_analysis_mode_text()}")
        console.print()

        # 摘要
        console.print(Panel(
            self.report.summary if self.report.summary else "未发现明显的诉讼风险点。",
            title="📋 摘要",
            border_style="green"
        ))
        console.print()

        # 高危问题
        high_severity_findings = self.report.get_high_severity_findings(threshold=4)
        if high_severity_findings:
            console.print("[bold red]⚠️ 高危问题（需重点关注）[/bold red]")
            console.print()

            for i, finding in enumerate(high_severity_findings[:3], 1):
                self._print_finding(console, finding, index=i)
                console.print()

        # 完整清单
        console.print("[bold]📝 完整缺陷清单[/bold]")
        console.print()

        if not self.report.findings:
            console.print("[green]✓ 未发现缺陷[/green]")
        else:
            # 创建表格
            table = Table(show_header=True, header_style="bold magenta")
            table.add_column("严重程度", width=12)
            table.add_column("质疑角度", width=40)
            table.add_column("匹配内容", width=35)

            for finding in self.report.findings:
                severity_text = self._severity_to_stars(finding.severity)
                matched_preview = finding.matched_text[:30] + "..." if len(finding.matched_text) > 30 else finding.matched_text
                table.add_row(
                    severity_text,
                    finding.question_angle[:40] + "..." if len(finding.question_angle) > 40 else finding.question_angle,
                    matched_preview
                )

            console.print(table)

        console.print()
        console.print("[dim]本报告由病历诉讼防御预检系统自动生成，仅供参考。[/dim]")
        console.print()

    def save_report(self, output_path: Union[str, Path],
                    format: Optional[str] = None) -> None:
        """
        保存报告到文件

        Args:
            output_path: 输出文件路径
            format: 输出格式（"markdown", "json", "html", "console"），默认根据文件扩展名推断
        """
        path = Path(output_path)
        format = format or self._infer_format(path.suffix)

        if format == "markdown" or path.suffix.lower() in [".md", ".markdown"]:
            content = self.generate_markdown()
            path.write_text(content, encoding="utf-8")
        elif format == "json" or path.suffix.lower() == ".json":
            content = self.generate_json()
            path.write_text(content, encoding="utf-8")
        elif format == "html" or path.suffix.lower() == ".html":
            content = self.generate_html()
            path.write_text(content, encoding="utf-8")
        elif format == "console":
            console = Console()
            console.print = lambda x: print(x)  # 简单输出
            self.print_to_console(console)
        else:
            raise ValueError(f"不支持的格式: {format}")

    def _print_finding(self, console: Console, finding: DefenseFinding, index: int = 0) -> None:
        """在控制台打印单个发现"""
        severity_color = self._get_severity_color(finding.severity)
        severity_text = self._severity_to_stars(finding.severity)

        title = f"{index}. {finding.question_angle}" if index > 0 else finding.question_angle

        console.print(Panel(
            f"[bold]严重程度:[/bold] {severity_text} ({finding.severity}/5)\n\n"
            f"[bold]匹配内容:[/bold] {finding.matched_text[:100]}{'...' if len(finding.matched_text) > 100 else ''}\n\n"
            f"[bold green]防御建议:[/bold green] {finding.defense_suggestion}",
            title=f"[{severity_color}]{title}[/{severity_color}]",
            border_style=severity_color
        ))

    def _generate_high_severity_html(self, findings: list[DefenseFinding]) -> str:
        """生成高危问题的 HTML"""
        if not findings:
            return ""

        items_html = []
        for i, finding in enumerate(findings[:3], 1):
            severity_color = self._get_severity_color(finding.severity)
            items_html.append(f"""
            <div class="finding-item">
                <h3>{i}. {finding.question_angle}</h3>
                <div class="finding-meta">
                    <span class="severity-badge severity-{finding.severity}">
                        {self._severity_to_stars(finding.severity)} 严重程度 {finding.severity}/5
                    </span>
                </div>
                <div class="finding-matched">
                    <strong>匹配内容:</strong> {finding.matched_text[:150]}{'...' if len(finding.matched_text) > 150 else ''}
                </div>
                <div class="finding-suggestion">
                    <strong>防御建议:</strong> {finding.defense_suggestion}
                </div>
            </div>
            """)

        return f"""
        <div class="high-severity">
            <h2>⚠️ 高危问题（需重点关注）</h2>
            {"".join(items_html)}
        </div>
        """

    def _generate_findings_html(self) -> str:
        """生成所有发现的 HTML"""
        if not self.report.findings:
            return "<p>未发现缺陷</p>"

        findings_by_type = self._group_findings_by_type()
        html_parts = []

        for pattern_type, findings in findings_by_type.items():
            items_html = []
            for finding in findings:
                severity_color = self._get_severity_color(finding.severity)
                items_html.append(f"""
                <div class="finding-item">
                    <h3>{self._severity_to_stars(finding.severity)} {finding.question_angle}</h3>
                    <div class="finding-matched">
                        <strong>匹配内容:</strong> {finding.matched_text[:100]}{'...' if len(finding.matched_text) > 100 else ''}
                    </div>
                    <div class="finding-suggestion">
                        <strong>防御建议:</strong> {finding.defense_suggestion}
                    </div>
                </div>
                """)

            html_parts.append(f"""
            <div class="type-section">
                <h3>{pattern_type} ({len(findings)} 项)</h3>
                {"".join(items_html)}
            </div>
            """)

        return "".join(html_parts)

    def _group_findings_by_type(self, as_dicts: bool = False) -> dict:
        """按类型分组发现

        Args:
            as_dicts: 是否返回字典格式（用于JSON序列化）
        """
        grouped = {}
        for finding in self.report.findings:
            # 获取 pattern 的类型
            pattern_type = self._get_pattern_type_name(finding.pattern_id)
            if pattern_type not in grouped:
                grouped[pattern_type] = []
            if as_dicts:
                grouped[pattern_type].append(finding.to_dict() if hasattr(finding, 'to_dict') else finding)
            else:
                grouped[pattern_type].append(finding)
        return grouped

    def _get_pattern_type_name(self, pattern_id: str) -> str:
        """获取质疑模式的类型名称"""
        type_mapping = {
            "time": "时间逻辑矛盾",
            "sig": "签名缺失",
            "mod": "修改不规范",
            "con": "知情同意缺陷",
            "diag": "诊断依据不足",
            "treat": "诊疗不规范",
            "doc": "病历不完整",
        }
        prefix = pattern_id.split("_")[0]
        return type_mapping.get(prefix, "其他问题")

    def _severity_to_stars(self, severity: int) -> str:
        """将严重程度转换为星级显示"""
        if self.show_severity_stars:
            filled = "★" * severity
            empty = "☆" * (5 - severity)
            return f"{filled}{empty}"
        return f"[{severity}/5]"

    def _risk_score_to_stars(self, score: float) -> str:
        """将风险评分转换为星级显示"""
        if self.show_severity_stars:
            star_count = min(5, max(1, int(score / 20) + (1 if score % 20 > 10 else 0)))
            return "★" * star_count + "☆" * (5 - star_count)
        return ""

    def _get_risk_level(self, score: float) -> str:
        """根据风险评分获取风险等级"""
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
        """获取风险等级对应的颜色"""
        if score >= 60:
            return "red"
        elif score >= 40:
            return "yellow"
        else:
            return "green"

    def _get_severity_color(self, severity: int) -> str:
        """获取严重程度对应的颜色"""
        if severity >= 5:
            return "red"
        elif severity >= 4:
            return "bright_red"
        elif severity >= 3:
            return "yellow"
        else:
            return "green"

    def _get_analysis_mode_text(self) -> str:
        """获取分析模式文本"""
        if self.report.analysis_mode == "rule_with_llm":
            return "规则引擎 + LLM 扩展"
        return "规则引擎"

    def _format_datetime(self, dt: datetime) -> str:
        """格式化日期时间"""
        if isinstance(dt, str):
            return dt
        return dt.strftime("%Y-%m-%d %H:%M:%S")

    def _infer_format(self, suffix: str) -> str:
        """根据文件扩展名推断格式"""
        suffix_map = {
            ".md": "markdown",
            ".markdown": "markdown",
            ".json": "json",
            ".html": "html",
            ".htm": "html",
        }
        return suffix_map.get(suffix.lower(), "markdown")


def generate_executive_summary(report: DefenseReport) -> str:
    """
    生成执行摘要（供快速预览使用）

    Args:
        report: 防御报告

    Returns:
        摘要文本
    """
    if not report.findings:
        return "✓ 未发现明显诉讼风险点"

    high_count = len(report.get_high_severity_findings(threshold=4))
    total_count = len(report.findings)
    risk_level = "极高危" if report.overall_risk_score >= 80 else \
                 "高危" if report.overall_risk_score >= 60 else \
                 "中危" if report.overall_risk_score >= 40 else \
                 "低危"

    parts = [
        f"风险评分: {report.overall_risk_score}/100 ({risk_level})",
        f"共发现 {total_count} 个问题",
    ]

    if high_count > 0:
        parts.append(f"其中 {high_count} 个高危问题")

    return " | ".join(parts)


__all__ = ["ReportGenerator", "generate_executive_summary"]