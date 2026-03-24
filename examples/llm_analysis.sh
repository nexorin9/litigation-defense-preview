#!/bin/bash
# LLM 分析示例 - 使用 LLM 扩展功能分析病历

set -e

echo "=== 病历诉讼防御预检 - LLM 扩展分析 ==="
echo ""

# 获取脚本所在目录
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_DIR="$(dirname "$SCRIPT_DIR")"
DATA_DIR="$PROJECT_DIR/data"

echo "项目目录: $PROJECT_DIR"
echo "数据目录: $DATA_DIR"
echo ""

# 检查是否配置了 API Key
if [ ! -f "$PROJECT_DIR/.env" ]; then
    echo "警告: 未找到 .env 配置文件，将使用纯规则引擎模式"
    echo "提示: 复制 .env.example 为 .env 并配置 API Key 以启用 LLM 扩展"
    echo ""
    USE_LLM="false"
else
    # 检查环境变量（加载 .env 文件）
    export $(grep -v '^#' "$PROJECT_DIR/.env" | xargs)
    if [ -z "$ANTHROPIC_API_KEY" ] && [ -z "$OPENAI_API_KEY" ]; then
        echo "警告: 未配置 API Key，将使用纯规则引擎模式"
        echo "提示: 在 .env 文件中设置 ANTHROPIC_API_KEY 或 OPENAI_API_KEY"
        USE_LLM="false"
    else
        echo "检测到 API Key，将使用 LLM 扩展功能"
        USE_LLM="true"
    fi
fi

echo ""

# 分析存在多种问题的病历
INPUT_FILE="$DATA_DIR/sample_multi_issue.json"

if [ "$USE_LLM" = "true" ]; then
    echo "使用 LLM 扩展分析: $INPUT_FILE"
    python -m emr_litigation_defense analyze "$INPUT_FILE" --format=console --verbose
else
    echo "使用纯规则引擎分析: $INPUT_FILE"
    python -m emr_litigation_defense analyze "$INPUT_FILE" --format=console --verbose --no-llm
fi

echo ""
echo "=== LLM 扩展分析完成 ==="
echo ""
echo "提示:"
echo "  - LLM 扩展可以提供更丰富的质疑角度分析"
echo "  - 使用 --no-llm 参数可强制使用纯规则引擎模式"