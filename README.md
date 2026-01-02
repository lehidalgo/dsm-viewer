# DSM Viewer

<p align="center">
  <img src="docs/assets/logo.svg" alt="DSM Viewer Logo" width="400">
</p>

<p align="center">
  <strong>Interactive web dashboard for DSM Planning simulation results</strong><br>
  Cost analysis, pricing optimization, and Monte Carlo visualization
</p>

<p align="center">
  <a href="#features">Features</a> •
  <a href="#how-it-works">How It Works</a> •
  <a href="#installation">Installation</a> •
  <a href="#usage">Usage</a> •
  <a href="#development">Development</a>
</p>

---

## Features

- **Interactive Web Dashboard** - HTMX-powered interface for exploring simulation results
- **Cost Analysis** - Convert duration estimates to cost distributions
- **Pricing Optimization** - Analyze discount tiers and profitability
- **Gantt Charts** - Visualize project schedules with Plotly
- **What-If Analysis** - Interactive scenario planning
- **Multiple Data Sources** - Local filesystem or Google Drive

## How It Works

### The Theory

DSM Viewer processes Monte Carlo simulation results from DSM (Design Structure Matrix) planning tools. The core workflow:

```mermaid
flowchart LR
    A[PERT Estimates] --> B[Monte Carlo Simulation]
    B --> C[Duration Distribution]
    C --> D[Cost Distribution]
    D --> E[Pricing Analysis]
    E --> F[Discount Recommendations]
```

#### 1. Input: Duration Distribution

The simulator runs thousands of iterations using PERT estimates (Optimistic, Most Likely, Pessimistic) to generate a probability distribution of project durations.

#### 2. Cost Calculation

Durations are converted to costs using:

```
Total Hours = Duration (days) × 8 hours/day
Calendar Weeks = Total Hours ÷ (Devs × Hours/Week × Focus Factor)
Labor Cost = Total Hours × Labor Rate
Fixed Cost = Fixed Monthly × Calendar Months
Minimum Cost = Labor Cost + Fixed Cost
```

#### 3. Discount Tier Analysis

For each discount tier (e.g., 0%, 20%, 40%, 60%):

```
Effective Rate = Market Rate × (1 - Discount%)
Revenue = Total Hours × Effective Rate
Profit = Revenue - Minimum Cost
Loss Probability = % of simulations where Profit < 0
```

#### 4. Risk Assessment

| Loss Probability | Assessment |
|------------------|------------|
| > 20% | Too Risky |
| 10-20% | High Risk |
| 5-10% | Acceptable |
| 2-5% | Recommended |
| < 2% | Conservative |

### Input Format

DSM Viewer expects a directory structure with simulation outputs:

```
output/
├── project-name/
│   ├── 2025-01-02_143052_analysis/
│   │   ├── simulation_results_slot1.csv
│   │   ├── simulation_results_slot2.csv
│   │   ├── dsm_matrix.html
│   │   ├── gantt_chart.html
│   │   └── summary.json
│   └── 2025-01-01_091532_baseline/
│       └── ...
└── another-project/
    └── ...
```

#### CSV Format

Simulation result CSVs should contain at minimum:

| Column | Description |
|--------|-------------|
| `duration` | Simulated duration in work-days |

Additional columns are preserved for analysis.

### Output

The dashboard provides:

- **Overview** - Summary statistics and key metrics
- **DSM Analysis** - Interactive matrix visualization
- **Gantt Charts** - Project timeline views
- **Cost Analysis** - Distribution plots and percentiles
- **Pricing Analysis** - Discount tier recommendations
- **What-If** - Scenario modeling interface

## Installation

### Prerequisites

- Python 3.11+
- [uv](https://docs.astral.sh/uv/) package manager

### Quick Start

```bash
# Clone the repository
git clone https://github.com/your-org/dsm-viewer.git
cd dsm-viewer

# Install dependencies
uv sync

# Install pre-commit hooks (for development)
uv run pre-commit install
uv run pre-commit install --hook-type commit-msg
```

### Verify Installation

```bash
# Run smoke tests
uv run pytest tests/test_smoke.py -v

# Check CLI
uv run dsm-viewer --help
```

## Usage

### CLI Commands

```bash
# Start web dashboard
uv run dsm-viewer serve config/sample.yaml

# Run cost analysis only (no server)
uv run dsm-viewer analyze config/sample.yaml

# Authenticate with Google Drive
uv run dsm-viewer auth
```

### Configuration

Create a YAML configuration file (see `config/sample.yaml`):

```yaml
# Data source configuration
data_source:
  type: local                    # "local" or "gdrive"
  local_path: ./output           # Path to simulation output

# Web server settings
server:
  host: 127.0.0.1
  port: 8000
  reload: false                  # Set true for development

# Cost analysis parameters
costing:
  team:
    devs: 3                      # Number of developers
    hours_per_week_per_dev: 20.0 # Billable hours per week
    focus_factor: 0.65           # Productive work ratio (0-1)

  costs:
    labor_rate_per_hour: 10.36   # Internal cost (EUR/hour)
    fixed_monthly: 700.0         # Fixed costs (EUR/month)

  pricing:
    market_rate: 67.0            # Reference rate at 0% discount
    discount_tiers: [0, 20, 40, 60, 70, 80, 85]
    target_margin: 0.30          # 30% target profit
    max_loss_risk: 0.05          # 5% max acceptable loss

  thresholds:
    safe_probability: 0.85       # P85 confidence level
```

### Data Sources

#### Local Filesystem

```yaml
data_source:
  type: local
  local_path: /path/to/simulation/output
```

#### Google Drive

```yaml
data_source:
  type: gdrive
  gdrive_folder_id: "1abc123..."  # Folder ID from Drive URL
```

For Google Drive, authenticate first:

```bash
# Option 1: Application Default Credentials (recommended)
gcloud auth application-default login \
  --scopes=https://www.googleapis.com/auth/drive.readonly

# Option 2: Use the built-in auth command
uv run dsm-viewer auth
```

## Development

### Project Structure

```
dsm-viewer/
├── src/dsm_viewer/
│   ├── cli.py              # CLI entry point
│   ├── costing.py          # Cost calculation logic
│   ├── gdrive.py           # Google Drive client
│   ├── pricing/            # Pricing analysis
│   ├── schemas/            # Pydantic models
│   ├── visualization/      # Chart generation
│   └── web/                # FastAPI application
│       ├── app.py          # App factory
│       ├── routes/         # API endpoints
│       ├── services.py     # Data services
│       └── templates/      # Jinja2 templates
├── tests/                  # Test suite
├── config/                 # Sample configurations
└── docs/                   # Documentation
```

### Running Tests

```bash
# All tests
uv run pytest

# Smoke tests only
uv run pytest tests/test_smoke.py -v

# With coverage
uv run pytest --cov=dsm_viewer --cov-report=html
```

### Code Quality

Pre-commit hooks enforce code quality:

```bash
# Run all hooks
uv run pre-commit run --all-files

# Individual tools
uv run ruff check src/          # Linting
uv run ruff format src/         # Formatting
uv run mypy src/                # Type checking
uv run djlint src/ --check      # HTML linting
```

### Commit Convention

This project uses [Conventional Commits](https://www.conventionalcommits.org/):

```bash
feat(pricing): add multi-currency support
fix(dashboard): correct chart rendering
docs: update installation guide
refactor(costing): simplify calculation logic
```

## API Reference

### REST Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/` | GET | Dashboard home |
| `/api/projects` | GET | List all projects |
| `/api/executions/{project}` | GET | List project executions |
| `/api/slots/{execution}` | GET | List execution slots |
| `/htmx/dashboard/{execution}/{tab}` | GET | Dashboard tab content |
| `/htmx/whatif/calculate` | POST | What-if calculation |

### OpenAPI Documentation

When running the server, visit:
- Swagger UI: `http://localhost:8000/docs`
- ReDoc: `http://localhost:8000/redoc`
- OpenAPI JSON: `http://localhost:8000/openapi.json`

## License

MIT License - see [LICENSE](LICENSE) for details.
