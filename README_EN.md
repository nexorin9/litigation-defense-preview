# Medical Record Litigation Defense Preview

**病历诉讼防御预检**

After inputting medical records, this tool simulates the perspective of opposing counsel to automatically generate an "Evidence Defect Checklist" and "Defense Suggestions Report". It helps the medical affairs department and clinical doctors discover potential litigation risk points before medical record archiving — China's first "court-oriented" medical record quality control tool.

## Features

- **Multi-format Support**: Parses medical records in JSON, TXT, and XML formats
- **Questioning Pattern Library**: Built-in common questioning points in medical litigation (time logic contradictions, missing signatures, non-standard modifications, informed consent defects, insufficient diagnostic basis, etc.)
- **Dual-layer Detection**: Rule matching + semantic expansion (LLM)
- **Multiple Output Formats**: Markdown, JSON, HTML, and colorized console output
- **Batch Analysis**: Supports directory batch processing with summary reports
- **Fallback Mode**: Can use pure rule engine mode without API Key
- **Extensible**: Supports custom questioning pattern library (YAML/JSON configuration)

## Target Users

- Medical Affairs Department / Medical Quality Management
- Clinical Departments (especially high-risk: surgery, emergency, obstetrics & gynecology, etc.)
- Medical Records Room
- Hospital Legal Counsel / Medical Risk Management

## Installation

```bash
pip install -r requirements.txt
```

## Configure API Key (for LLM Expansion)

```bash
cp .env.example .env
# Edit .env, fill in ANTHROPIC_API_KEY or OPENAI_API_KEY
```

## Usage

### Single File Analysis

```bash
python -m emr_litigation_defense analyze data/sample_normal.json
```

### Specify Output Format

```bash
python -m emr_litigation_defense analyze data/sample_multi_issue.json --format=html --output report.html
```

### Skip LLM (Pure Rule Mode)

```bash
python -m emr_litigation_defense analyze data/sample_normal.json --no-llm
```

### Batch Analysis

```bash
python -m emr_litigation_defense analyze data/ --verbose
```

### View Help

```bash
python -m emr_litigation_defense --help
```

### Quick Start (Example Script)

Linux/Mac:
```bash
bash examples/quick_start.sh
```

Windows:
```cmd
examples\quick_start.bat
```

### Batch Analysis (Example Script)

Linux/Mac:
```bash
bash examples/batch_analysis.sh
```

### LLM Expansion Analysis (Example Script)

Linux/Mac:
```bash
bash examples/llm_analysis.sh
```

## Command Parameters

| Parameter | Description |
|-----------|-------------|
| `--format` | Output format: json/markdown/html (default: markdown) |
| `--no-llm` | Skip LLM expansion, use pure rule engine |
| `--output` | Output file path |
| `--verbose` | Show detailed logs |
| `--config` | Custom questioning pattern library config file |

## Output Format Description

### Markdown Format
- Structured report with title, metadata, risk score
- Evidence defect checklist sorted by severity
- Each defect includes: questioning angle, matched text, defense suggestion, severity
- Key issue summary (Top 3)
- Risk distribution statistics

### JSON Format
Suitable for programmatic processing, contains complete data structure:
```json
{
  "record_id": "Record ID",
  "findings": [
    {
      "pattern_id": "Questioning Pattern ID",
      "matched_text": "Matched text content",
      "question_angle": "Questioning angle description",
      "defense_suggestion": "Defense suggestion",
      "severity": 4,
      "location": "Position in text"
    }
  ],
  "overall_risk_score": 75.5,
  "summary": "Report summary",
  "generated_at": "Generation timestamp"
}
```

### HTML Format
- Visual report with complete CSS styling
- Color-coded risk levels (red=high-risk, yellow=medium-risk, green=low-risk)
- Can be opened directly in browser

### Console Output
- Colorized output using rich library
- Tabular display of risk scores and key indicators
- Real-time analysis progress display

## Output Example

The report contains:
- **Risk Score**: 1-5 star visual rating (>80=extremely high-risk, 60-80=high-risk, 40-60=medium-risk, 20-40=low-risk, <20=extremely low-risk)
- **Evidence Defect Checklist**: Questioning points sorted by severity
- **Defense Suggestions**: Response suggestions for each questioning point
- **Key Issue Summary**: Top 3 issues requiring priority attention

## Custom Questioning Pattern Library

Supports extending the default questioning pattern library via YAML or JSON configuration files.

### Using Custom Configuration

```bash
python -m emr_litigation_defense analyze data/sample_normal.json --config data/custom_patterns_example.yaml
```

Batch analysis also supports custom configuration:

```bash
python -m emr_litigation_defense batch data/ --config data/custom_patterns_example.yaml
```

### Configuration Format Description

**YAML Format** (recommended):

```yaml
patterns:
  - id: "custom_001"        # Unique identifier (required)
    pattern_type: "Time Logic Contradiction"  # Pattern type (required), see valid values below
    description: "Description"       # Questioning angle description (required)
    keywords: ["Keyword1", "Keyword2"]  # Trigger keyword list
    severity: 4              # Severity 1-5 (default: 3)
    defense_suggestion: "Defense suggestion content"  # Defense suggestion template
```

**JSON Format**:

```json
{
  "patterns": [
    {
      "id": "custom_001",
      "pattern_type": "Time Logic Contradiction",
      "description": "Description",
      "keywords": ["Keyword1", "Keyword2"],
      "severity": 4,
      "defense_suggestion": "Defense suggestion content"
    }
  ]
}
```

### Valid pattern_type Values

| Value | Description |
|-------|-------------|
| `Time Logic Contradiction` | Temporal inconsistencies in medical records |
| `Missing Signature` | Missing required signatures |
| `Non-standard Modification` | Medical record modifications not meeting standards |
| `Informed Consent Defect` | Incomplete informed consent forms |
| `Insufficient Diagnostic Basis` | Diagnosis lacking sufficient basis |
| `Non-standard Diagnosis/Treatment` | Diagnosis/treatment not meeting standards |
| `Incomplete Medical Record` | Incomplete medical record documentation |
| `Other` | Other types of questioning |

### Example Configuration Files

Refer to `data/custom_patterns_example.yaml` and `data/custom_patterns_example.json` for complete configuration examples.

## Notes

### Data Security
- Medical record data is processed locally only, never uploaded to any external server
- When using LLM API, data is sent to Anthropic or OpenAI servers
- If you have concerns, use `--no-llm` parameter to disable LLM expansion

### Usage Suggestions
- Recommended to perform pre-check before medical record archiving
- High-risk departments (surgery, emergency, obstetrics & gynecology, etc.) recommended for regular batch detection
- Analysis results are for reference only and require review by professional medical legal counsel

### .env Configuration Description
Supports two API Keys (choose one):
- `ANTHROPIC_API_KEY`: Use Claude series models
- `OPENAI_API_KEY`: Use GPT series models

If API Key is not configured, the tool will run in pure rule engine mode.

## Disclaimer

This tool is for internal medical record quality management and risk pre-check only, and does not constitute legal advice. Analysis results require review and confirmation by professional medical legal counsel.

## Project Structure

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
