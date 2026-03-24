@echo off
REM 快速开始 - 单文件分析示例 (Windows)

echo === 病历诉讼防御预检 - 快速开始 ===
echo.

set "SCRIPT_DIR=%~dp0"
set "PROJECT_DIR=%SCRIPT_DIR%.."
set "DATA_DIR=%PROJECT_DIR%\data"

echo 项目目录: %PROJECT_DIR%
echo 数据目录: %DATA_DIR%
echo.

REM 检查 Python 环境
python --version >nul 2>&1
if errorlevel 1 (
    echo 错误: 未找到 Python，请先安装 Python 3.8+
    exit /b 1
)

echo 1. 分析正常病历...
python -m emr_litigation_defense analyze "%DATA_DIR%\sample_normal.json" --no-llm
echo.

echo 2. 分析存在问题的病历（时间逻辑矛盾）...
python -m emr_litigation_defense analyze "%DATA_DIR%\sample_time_issue.json" --no-llm
echo.

echo 3. 生成 Markdown 报告...
python -m emr_litigation_defense analyze "%DATA_DIR%\sample_multi_issue.json" --format=markdown --output temp\defense_report.md --no-llm
echo 报告已保存到: temp\defense_report.md
echo.

echo === 快速开始完成 ===
echo.
echo 提示: 如需使用 LLM 扩展功能，请配置 .env 文件（参考 .env.example）