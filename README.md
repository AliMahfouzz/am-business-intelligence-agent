# AM Intelligence — Business Intelligence Agent

A local AI-powered business intelligence platform that transforms structured
retail sales spreadsheets into validated business insights, operational alerts,
revenue investigations, and executive reports.

Developed by Ali Mahfouz under AM Intelligence.

## Project Overview

Traditional business intelligence dashboards help users understand what happened.
This project goes further by combining deterministic business analytics with a
local large language model that can select analytical tools in response to
natural-language business questions.

Financial calculations are performed by Python rather than the LLM.
Supported direct-answer queries use deterministic formatters to present
calculated evidence.

## Key Features

- CSV and Excel spreadsheet ingestion
- Dataset profiling and data quality validation
- Accounting consistency validation
- Executive business performance dashboard
- Product, category, region and sales channel analysis
- Monthly anomaly detection
- Revenue change attribution and investigation
- Local AI analyst powered by Ollama and Qwen3 4B
- Controlled analytical tools and validated arguments
- Duplicate tool-call protection
- Verified numerical response formatting
- Agent execution traces and supporting evidence
- PDF executive reports and JSON exports
- Offline demonstration mode
- Automated testing and continuous integration configuration

## Demonstration Dataset

The project includes a reproducible synthetic retail sales data generator.

| Metric | Value |
|---|---:|
| Transactions | 10,000 |
| Products | 10 |
| Product categories | 4 |
| Regions | 5 |
| Sales channels | 3 |
| Net revenue | $5,778,998.70 |
| Gross profit | $1,819,903.70 |
| Gross profit margin | 31.49% |
| Order return rate | 5.77% |

The data is synthetic and intentionally contains unusual business performance
in May 2025 to demonstrate anomaly detection and investigation capabilities.

## Business Investigation Example

Question:

> Why did revenue decrease in May 2025?

The analytical engine identifies a revenue decline of
$257,821.95, equivalent to 49.78% compared with April.

| Contribution | Revenue impact |
|---|---:|
| Lower transaction volume | -$240,662.87 |
| Higher average order value | +$24,996.52 |
| Increased refunds | -$42,155.60 |
| Total revenue change | -$257,821.95 |

The analysis provides accounting attribution rather than proof of underlying
business causality.

## Dashboard Preview

### Executive Overview

![Executive Overview](docs/screenshots/01-executive-overview.png)

### Data Intelligence

![Data Intelligence](docs/screenshots/02-data-intelligence.png)

### Business Investigation

![Business Investigation](docs/screenshots/03-business-investigation.png)

### AI Analyst

![AI Analyst](docs/screenshots/04-ai-analyst.png)

### Report Center

![Report Center](docs/screenshots/05-report-center.png)

## System Architecture

```mermaid
flowchart TD
    A[CSV or Excel dataset] --> B[Data loader]
    B --> C[Validation engine]
    C --> D[Business analytics]
    D --> E[Interactive dashboard]
    D --> F[Controlled tool registry]
    G[User question] --> H[Ollama - Qwen3 4B]
    H --> I[Business agent]
    I --> F
    F --> J[Analytical evidence]
    J --> K{Supported direct answer?}
    K -->|Yes| L[Verified answer formatter]
    K -->|No| H
    L --> M[AI Analyst interface]
    H --> M
    D --> N[PDF and JSON report generation]
```

## Available Analytical Tools

| Tool | Purpose |
|---|---|
| get_data_profile | Inspect dataset structure and quality |
| get_executive_summary | Calculate overall business KPIs |
| get_monthly_performance | Analyze monthly business performance |
| get_dimension_performance | Compare business dimensions |
| detect_anomalies | Identify unusual monthly business signals |
| investigate_month | Calculate revenue change contributions |

## AI Agent Evaluation

The same Qwen3 4B local model was evaluated before and after introducing
direct verified answer formatting and duplicate-call protection.

| Metric | Initial version | Optimized version |
|---|---:|---:|
| Correct tool selection | 6/6 | 6/6 |
| Completed answers | 4/6 | 6/6 |
| Redundant tool calls | 8 | 0 |
| Average execution time | 63.82 seconds | 11.67 seconds |

The observed average execution time decreased by approximately 81.7%,
representing a 5.47x improvement across these six evaluation cases.

All six optimized answers matched the expected demonstration evidence.
These measurements are specific to the evaluation questions, dataset,
local hardware and model configuration. They are not a general accuracy
or latency guarantee.

## Technologies

- Python 3.12
- Pandas
- NumPy
- Streamlit
- Plotly
- Pydantic
- HTTPX
- Ollama
- Qwen3 4B
- OpenPyXL
- ReportLab
- Pytest
- uv
- GitHub Actions

## Project Structure

```text
am-business-intelligence-agent/
├── .github/workflows/
├── .streamlit/
├── app/
│   ├── Home.py
│   ├── components/
│   ├── pages/
│   └── styles/
├── data/
│   └── samples/
├── reports/
├── scripts/
├── src/
│   └── am_business_intelligence_agent/
├── tests/
├── pyproject.toml
├── uv.lock
└── README.md
```

The data and reports directories are populated by the application
or its scripts and may not exist in a fresh checkout.

## Getting Started

### Prerequisites

- Python 3.12
- uv package manager
- Ollama (optional for offline dashboard and demonstration mode)

### Install Dependencies

From the repository root:

```bash
uv sync --locked
```

### Generate Sample Data

```bash
uv run python scripts/generate_sample_data.py
```

### Install the Local AI Model

After installing Ollama:

```bash
ollama pull qwen3:4b
```

Ensure the Ollama service is running locally.

### Launch the Application

```bash
uv run streamlit run app/Home.py
```

Open http://localhost:8501 in your browser.

Choose Live AI in the AI Analyst sidebar to use Qwen3, or
Offline demonstration to explore the predefined agent workflow
without the local LLM.

### Run Automated Tests

```bash
uv run pytest -v
```

The project includes 32 automated tests covering analytical calculations,
data validation, report generation, verified responses and agent controls.

### Run Live Agent Evaluation

With Ollama running and Qwen3 4B installed:

```bash
uv run python -u scripts/evaluate_agent.py
```

The evaluation writes its results to:

```text
reports/agent_evaluation.json
```

Live LLM evaluation is separate from the automated CI test suite.

## Limitations

- Business analytics require the supported retail sales schema.
- Generic spreadsheet profiling is available, but arbitrary spreadsheet
  business analysis is not supported.
- Each AI question is evaluated independently against the selected dataset.
- Direct verified answers support predefined question patterns.
- Other questions use LLM planning and interpretation, which require review.
- Business alerts use configurable rules rather than proven causal inference.
- Model response times depend on available hardware and runtime conditions.

## Author

Ali Mahfouz

AM Intelligence — Engineering Intelligence. Building Solutions.

YouTube: https://www.youtube.com/@AMIntelligence

GitHub: https://github.com/AliMahfouzz
