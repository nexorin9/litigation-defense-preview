# 病历诉讼防御预检

**Medical Record Litigation Defense Preview**

输入病历后，模拟对方律师的质疑视角，自动生成「证据缺陷清单」和「防御建议报告」。帮助医务科和临床医生在病历归档前发现潜在诉讼风险点，是国内首个「面向法庭」的病历质控工具。

## 功能特性

- **多格式支持**：支持 JSON、TXT、XML 格式的病历文件解析
- **质疑模式库**：内置医疗诉讼常见质疑点（时间逻辑矛盾、签名缺失、修改不规范、知情同意缺陷、诊断依据不足等）
- **双层检测**：规则匹配 + 语义扩展（LLM）
- **多种输出格式**：Markdown、JSON、HTML，以及控制台彩色输出
- **批量分析**：支持目录批量处理，生成汇总报告
- **降级模式**：无 API Key 时可使用纯规则引擎模式
- **可扩展**：支持自定义质疑模式库（YAML/JSON 配置）

## 适用对象

- 医务科 / 医疗质量管理部门
- 临床科室（尤其高风险科室：外科、急诊、妇产科等）
- 病案室
- 医院法律顾问 / 医疗风险管理岗

## 安装

```bash
pip install -r requirements.txt
```

## 配置 API Key（如需 LLM 扩展）

```bash
cp .env.example .env
# 编辑 .env，填入 ANTHROPIC_API_KEY 或 OPENAI_API_KEY
```

## 使用方法

### 单文件分析

```bash
python -m emr_litigation_defense analyze data/sample_normal.json
```

### 指定输出格式

```bash
python -m emr_litigation_defense analyze data/sample_multi_issue.json --format=html --output report.html
```

### 跳过 LLM（纯规则模式）

```bash
python -m emr_litigation_defense analyze data/sample_normal.json --no-llm
```

### 批量分析

```bash
python -m emr_litigation_defense analyze data/ --verbose
```

### 查看帮助

```bash
python -m emr_litigation_defense --help
```

### 快速开始（示例脚本）

Linux/Mac:
```bash
bash examples/quick_start.sh
```

Windows:
```cmd
examples\quick_start.bat
```

### 批量分析（示例脚本）

Linux/Mac:
```bash
bash examples/batch_analysis.sh
```

### LLM 扩展分析（示例脚本）

Linux/Mac:
```bash
bash examples/llm_analysis.sh
```

## 命令参数

| 参数 | 说明 |
|------|------|
| `--format` | 输出格式：json/markdown/html（默认 markdown） |
| `--no-llm` | 跳过 LLM 扩展，使用纯规则引擎 |
| `--output` | 输出文件路径 |
| `--verbose` | 显示详细日志 |
| `--config` | 自定义质疑模式库配置文件 |

## 输出格式说明

### Markdown 格式
- 结构化报告，包含标题、元数据、风险评分
- 按严重程度排序的证据缺陷清单
- 每个缺陷包含：质疑角度、匹配文本、防御建议、严重程度
- 关键问题摘要（Top 3）
- 风险分布统计

### JSON 格式
适合程序二次处理，包含完整数据结构：
```json
{
  "record_id": "病历ID",
  "findings": [
    {
      "pattern_id": "质疑模式ID",
      "matched_text": "匹配的文本内容",
      "question_angle": "质疑角度描述",
      "defense_suggestion": "防御建议",
      "severity": 4,
      "location": "文本中的位置"
    }
  ],
  "overall_risk_score": 75.5,
  "summary": "报告摘要",
  "generated_at": "生成时间"
}
```

### HTML 格式
- 带完整 CSS 样式的可视化报告
- 彩色风险等级显示（红色=高危、黄色=中危、绿色=低危）
- 可直接在浏览器中打开

### 控制台输出
- 使用 rich 库实现的彩色输出
- 表格化展示风险评分和关键指标
- 实时显示分析进度

## 输出示例

报告包含：
- **风险评分**：1-5 星可视化评级（80分以上=极高危，60-80分=高危，40-60分=中危，20-40分=低危，20分以下=极低危）
- **证据缺陷清单**：按严重程度排序的质疑点列表
- **防御建议**：针对每条质疑的应对建议
- **关键问题摘要**：Top 3 需优先关注的问题

## 自定义质疑模式库

支持通过 YAML 或 JSON 配置文件扩展默认质疑模式库。

### 使用自定义配置

```bash
python -m emr_litigation_defense analyze data/sample_normal.json --config data/custom_patterns_example.yaml
```

批量分析也支持自定义配置：

```bash
python -m emr_litigation_defense batch data/ --config data/custom_patterns_example.yaml
```

### 配置格式说明

**YAML 格式**（推荐）：

```yaml
patterns:
  - id: "custom_001"        # 唯一标识符（必填）
    pattern_type: "时间逻辑矛盾"  # 模式类型（必填），可选值见下方
    description: "描述信息"       # 质疑角度描述（必填）
    keywords: ["关键词1", "关键词2"]  # 触发关键词列表
    severity: 4              # 严重程度 1-5（默认 3）
    defense_suggestion: "防御建议内容"  # 防御建议模板
```

**JSON 格式**：

```json
{
  "patterns": [
    {
      "id": "custom_001",
      "pattern_type": "时间逻辑矛盾",
      "description": "描述信息",
      "keywords": ["关键词1", "关键词2"],
      "severity": 4,
      "defense_suggestion": "防御建议内容"
    }
  ]
}
```

### 有效的 pattern_type 值

| 值 | 说明 |
|---|---|
| `时间逻辑矛盾` | 病历中时间记录的前后矛盾 |
| `签名缺失` | 缺少必要签名的情况 |
| `修改不规范` | 病历修改不符合规范 |
| `知情同意缺陷` | 知情同意书不完整 |
| `诊断依据不足` | 诊断缺少充分依据 |
| `诊疗不规范` | 诊疗行为不符合规范 |
| `病历不完整` | 病历记录不完整 |
| `其他` | 其他类型的质疑 |

### 示例配置文件

参考 `data/custom_patterns_example.yaml` 和 `data/custom_patterns_example.json` 获取完整的配置示例。

## 注意事项

### 数据安全
- 病历数据仅在本地处理，不会上传到任何外部服务器
- 使用 LLM API 时，数据会发送到 Anthropic 或 OpenAI 的服务器
- 如有顾虑，请使用 `--no-llm` 参数禁用 LLM 扩展

### 使用建议
- 建议在病历归档前进行预检
- 高风险科室（外科、急诊、妇产科等）建议定期批量检测
- 分析结果仅供参考，需由专业医疗法律顾问审核确认

### .env 配置说明
支持两种 API Key（任选其一）：
- `ANTHROPIC_API_KEY`：使用 Claude 系列模型
- `OPENAI_API_KEY`：使用 GPT 系列模型

如不配置 API Key，工具将以纯规则引擎模式运行。

## 免责声明

本工具仅供内部病历质量管理和风险预检使用，不构成法律意见。分析结果需由专业医疗法律顾问审核确认。

## 项目结构

```
litigation-defense-preview/
├── .gitignore
├── .env.example
├── README.md
├── buymeacoffee.png
├── requirements.txt
├── src/
│   ├── __init__.py
│   ├── __main__.py
│   ├── batch_analyzer.py
│   ├── cli.py
│   ├── config.py
│   ├── detection_engine.py
│   ├── emr_parser.py
│   ├── llm_generator.py
│   ├── pattern_library.py
│   ├── report_generator.py
│   └── validation.py
├── data/
│   ├── custom_patterns_example.yaml
│   ├── custom_patterns_example.json
│   ├── sample_normal.json
│   ├── sample_time_issue.json
│   ├── sample_signature_issue.json
│   ├── sample_consent_issue.json
│   └── sample_multi_issue.json
├── tests/
│   └── ...
└── examples/
    └── ...
```

## License

MIT License

---

## 支持作者

如果您觉得这个项目对您有帮助，欢迎打赏支持！
Wechat:gdgdmp
![Buy Me a Coffee](buymeacoffee.png)

**Buy me a coffee (crypto)**

| 币种 | 地址 |
|------|------|
| BTC | `bc1qc0f5tv577z7yt59tw8sqaq3tey98xehy32frzd` |
| ETH / USDT | `0x3b7b6c47491e4778157f0756102f134d05070704` |
| SOL | `6Xuk373zc6x6XWcAAuqvbWW92zabJdCmN3CSwpsVM6sd` |
