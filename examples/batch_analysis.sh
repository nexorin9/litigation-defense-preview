#!/bin/bash
# 批量分析示例 - 分析 data/ 目录下所有病历文件

set -e

echo "=== 病历诉讼防御预检 - 批量分析 ==="
echo ""

# 获取脚本所在目录
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_DIR="$(dirname "$SCRIPT_DIR")"
DATA_DIR="$PROJECT_DIR/data"

echo "项目目录: $PROJECT_DIR"
echo "数据目录: $DATA_DIR"
echo ""

# 检查目录是否存在
if [ ! -d "$DATA_DIR" ]; then
    echo "错误: 数据目录不存在: $DATA_DIR"
    exit 1
fi

echo "开始批量分析..."
echo ""

# 批量分析（纯规则模式，无 LLM）
python -m emr_litigation_defense batch "$DATA_DIR" --verbose --no-llm --format=console

echo ""
echo "=== 批量分析完成 ==="