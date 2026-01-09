# DSM Viewer

<p align="center">
  <img src="docs/assets/logo.svg" alt="DSM Viewer Logo" width="400">
</p>

<p align="center">
  <strong>Interactive web dashboard for project planning and cost simulation</strong><br>
  Unified view of DSM Planning methodology and DACU cost analysis
</p>

<p align="center">
  <a href="#quick-start">Quick Start</a> •
  <a href="#features">Features</a> •
  <a href="#how-it-works">How It Works</a> •
  <a href="#input-data">Input Data</a> •
  <a href="#dashboard">Dashboard</a> •
  <a href="#api-reference">API Reference</a> •
  <a href="#development">Development</a>
</p>

---

## Overview

DSM Viewer is a comprehensive dashboard that integrates two complementary project planning methodologies:

| Methodology | Purpose | Key Outputs |
|-------------|---------|-------------|
| **DSM Planning** | Scope definition and work breakdown | Personas, Features, Stories, Tasks with PERT estimates |
| **DACU** | Cost simulation and pricing analysis | Monte Carlo distributions, Discount viability, Risk metrics |

The dashboard provides a unified view to analyze project scope, team workload, dependency risks, and cost projections in one place.

## Quick Start

Get up and running in 5 minutes:

### 1. Install

```bash
git clone https://github.com/your-org/dsm-viewer.git
cd dsm-viewer
uv sync
```

### 2. Prepare Your Data

You need project data in this structure:

```
input/
└── my-project/
    ├── DSM_Planning/          # Your scope definition
    │   ├── E5_Tasks.csv       # Required: tasks with estimates
    │   ├── E3_Features.csv    # Optional: features
    │   └── ...                # Other E1-E7 files
    │
    └── DACU/                  # Your cost simulation
        ├── cost_analysis.json # Required: Monte Carlo results
        └── ...
```

**Minimum required files:**
- `E5_Tasks.csv` - Tasks with optimistic/most_likely/pessimistic estimates
- `cost_analysis.json` - Simulation results (or run DACU tool to generate)

### 3. Create Config

Create `config/my-config.yaml`:

```yaml
data_source:
  type: local
  local_path: ./input

server:
  host: 127.0.0.1
  port: 8000
```

### 4. Run

```bash
uv run dsm-viewer serve config/my-config.yaml
```

### 5. Open Browser

Go to **http://localhost:8000** and select your project.

---

**That's it!** You'll see a dashboard with tabs for:
- **Overview** - Project summary
- **Scope** - Feature hierarchy
- **Risk** - Dependencies
- **Team** - Workload
- **Cost** - Simulations
- **Pricing** - Discount analysis

---

### Optional: Use Google Drive

If your data is on Google Drive:

```bash
# Authenticate first
uv run dsm-viewer auth login
```

Then update your config:

```yaml
data_source:
  type: gdrive
  gdrive_folder_id: "your-folder-id-here"
```

## Features

### Core Capabilities

- **Unified Project Loading** - Load projects from local filesystem or Google Drive
- **Dual Methodology Support** - View and compare DSM Planning and DACU data
- **Interactive Visualizations** - ECharts-powered charts and graphs
- **HTMX-Powered Interface** - Fast, dynamic updates without full page reloads

### Dashboard Tabs

| Tab | Description |
|-----|-------------|
| **Overview** | Project summary, stakeholders, key metrics, and risk alerts |
| **Timeline** | Interactive Gantt chart and DSM matrix visualization |
| **Scope** | Feature hierarchy sunburst chart with effort distribution |
| **Risk** | Dependency network graph and feedback loop analysis |
| **Team** | Workload distribution, capacity analysis, and task allocation |
| **Cost** | Monte Carlo simulation results and cost distributions |
| **Pricing** | Discount tier analysis and profitability recommendations |
| **Cross-Methodology** | Side-by-side comparison of DSM Planning vs DACU estimates |

### Analysis Features

- **PERT Estimation** - Three-point estimates (Optimistic, Most Likely, Pessimistic)
- **Monte Carlo Simulation** - Probability distributions for duration and cost
- **Dependency Analysis** - Feedback loops and coupling density metrics
- **Capacity Planning** - Team workload vs available capacity
- **What-If Scenarios** - Interactive parameter adjustment

## How It Works

### Dual Methodology Architecture

```mermaid
flowchart TB
    subgraph DSM_Planning["DSM Planning (Scope Definition)"]
        P[Personas] --> F[Features]
        F --> S[Stories]
        S --> T[Tasks]
        T --> PERT[PERT Estimates]
    end

    subgraph DACU["DACU (Cost Simulation)"]
        PERT --> MC[Monte Carlo Simulation]
        MC --> DD[Duration Distribution]
        DD --> CD[Cost Distribution]
        CD --> PA[Pricing Analysis]
        PA --> DR[Discount Recommendations]
    end

    subgraph Dashboard["Unified Dashboard"]
        DSM_Planning --> OV[Overview]
        DSM_Planning --> SC[Scope]
        DSM_Planning --> TM[Team]
        DACU --> CO[Cost]
        DACU --> PR[Pricing]
        DSM_Planning & DACU --> RI[Risk]
        DSM_Planning & DACU --> CM[Cross-Methodology]
    end
```

### DSM Planning Methodology

DSM Planning defines project scope through a hierarchical breakdown:

1. **Personas** - Who are the users? What are their goals and pain points?
2. **Features** - What capabilities will the product provide?
3. **Stories** - What user journeys implement each feature?
4. **Tasks** - What work items are needed for each story?

Each task includes PERT estimates for effort calculation:

```
Expected Duration = (Optimistic + 4 × Most Likely + Pessimistic) / 6
Variance = ((Pessimistic - Optimistic) / 6)²
```

### DACU Methodology

DACU (Duration, Analysis, Cost, Uncertainty) performs Monte Carlo simulation:

1. **Duration Distribution** - Run 1000+ simulations using PERT estimates
2. **Cost Calculation** - Convert duration to cost using team parameters
3. **Discount Analysis** - Evaluate profitability at each discount tier
4. **Risk Assessment** - Calculate loss probability and safe discount levels

#### Cost Calculation Formula

```
Total Hours = Duration (days) × 8 hours/day
Calendar Weeks = Total Hours ÷ (Devs × Hours/Week × Focus Factor)
Labor Cost = Total Hours × Labor Rate
Fixed Cost = Fixed Monthly × Calendar Months
Minimum Cost = Labor Cost + Fixed Cost
```

#### Discount Tier Analysis

```
Effective Rate = Market Rate × (1 - Discount%)
Revenue = Total Hours × Effective Rate
Profit = Revenue - Minimum Cost
Loss Probability = % of simulations where Profit < 0
```

| Loss Probability | Risk Assessment |
|------------------|-----------------|
| > 20% | Too Risky |
| 10-20% | High Risk |
| 5-10% | Acceptable |
| 2-5% | Recommended |
| < 2% | Conservative |

## Input Data

DSM Viewer expects projects organized with both DSM Planning and DACU data.

### Directory Structure

```
input/
├── YYYYMMDD_HHMMSS_project_name/       # Timestamped project folder
│   ├── YYYYMMDD_HHMMSS_dsm_name/       # DSM Planning methodology folder
│   │   ├── E2_1_personas.csv
│   │   ├── E2_2_projects.csv
│   │   ├── E2_3_features.csv
│   │   ├── E2_4_questions.csv
│   │   ├── E3_1_stories.csv
│   │   ├── E3_4_tasks.csv
│   │   ├── E3_5_tests.csv
│   │   ├── E4_3_metrics.csv
│   │   └── execution_state.json
│   │
│   └── YYYYMMDD_HHMMSS_dacu_name/      # DACU methodology folder
│       ├── cost_analysis.json
│       ├── dsm_relations_clusters.json
│       ├── discount_viability.csv
│       └── pricing_1/
│           └── pricing_analysis.json
│
└── another-project/
    └── ...
```

### DSM Planning Files

#### E2_1_personas.csv

Defines user personas for the project.

| Column | Required | Description |
|--------|----------|-------------|
| `id` | Yes | Persona ID (e.g., P-01) |
| `name` | Yes | Persona name |
| `role` | Yes | Role type (Primary, Secondary, Stakeholder) |
| `goals` | No | Persona goals |
| `pains` | No | Pain points |
| `behaviors` | No | Behavioral patterns |
| `technical_proficiency` | No | Technical level (Low, Medium, High) |
| `permissions` | No | System permissions |
| `quote` | No | Representative quote |

#### E2_2_projects.csv

Defines sub-projects within the main project.

| Column | Required | Description |
|--------|----------|-------------|
| `id` | Yes | Project ID |
| `name` | Yes | Project name |
| `description` | No | Project description |

#### E2_3_features.csv

Defines features/epics.

| Column | Required | Description |
|--------|----------|-------------|
| `id` | Yes | Feature ID (e.g., UAE-FF-01) |
| `project` | Yes | Parent project name |
| `name` | Yes | Feature name |
| `value_description` | No | Value proposition |
| `kpis` | No | Key performance indicators |
| `expected_roi` | No | Expected ROI |
| `is_mvp` | No | Is MVP feature (true/false) |
| `business_priority` | No | Priority (High, Medium, Low) |

#### E2_4_questions.csv

Tracks open questions.

| Column | Required | Description |
|--------|----------|-------------|
| `id` | Yes | Question ID |
| `question` | Yes | Question text |
| `status` | No | Status (Open, Resolved) |
| `owner` | No | Owner persona ID |
| `answer` | No | Answer if resolved |

#### E3_1_stories.csv

Defines user stories.

| Column | Required | Description |
|--------|----------|-------------|
| `id` | Yes | Story ID (e.g., US-001) |
| `feature_id` | Yes | Parent feature ID |
| `persona_id` | Yes | Target persona ID |
| `title` | Yes | Story title |
| `user_story` | No | User story text |
| `acceptance_criteria` | No | Acceptance criteria |
| `priority` | No | MoSCoW priority (Must, Should, Could, Won't) |
| `story_points` | No | Story points estimate |
| `status` | No | Story status |

#### E3_4_tasks.csv

Defines tasks with PERT estimates.

| Column | Required | Description |
|--------|----------|-------------|
| `id` | Yes | Task ID (e.g., T-UAE-FF-01-001) |
| `feature_id` | Yes | Parent feature ID |
| `story_id` | No | Parent story ID |
| `name` | Yes | Task name |
| `team` | No | Team assignment (DEV, QA, Design, etc.) |
| `optimistic` | Yes | Optimistic estimate (days) |
| `most_likely` | Yes | Most likely estimate (days) |
| `pessimistic` | Yes | Pessimistic estimate (days) |
| `feed_forwards` | No | Comma-separated dependency IDs |
| `feedbacks` | No | Comma-separated feedback loop IDs |
| `rework_probability` | No | Rework probability (0-1) |
| `priority` | No | Priority (High, Medium, Low) |
| `status` | No | Status (PENDING, IN_PROGRESS, COMPLETED, BLOCKED) |

#### E3_5_tests.csv

Defines test cases.

| Column | Required | Description |
|--------|----------|-------------|
| `id` | Yes | Test ID |
| `story_id` | Yes | Parent story ID |
| `title` | Yes | Test title |
| `steps` | No | Test steps |
| `expected_result` | No | Expected result |

#### E4_3_metrics.csv

Defines project metrics and KPIs.

| Column | Required | Description |
|--------|----------|-------------|
| `id` | Yes | Metric ID |
| `name` | Yes | Metric name |
| `description` | No | Metric description |
| `target_value` | No | Target value |
| `current_value` | No | Current value |

### DACU Files

#### cost_analysis.json

Monte Carlo simulation results for each slot configuration.

```json
{
  "slot_3dev_20hrs": {
    "n_simulations": 1000,
    "duration": {
      "p50": 12.5,
      "p85": 16.2,
      "unit": "weeks"
    },
    "cost": {
      "p50": 4500,
      "p85": 5800,
      "unit": "$"
    },
    "break_even_rate": {
      "p50": 45.0,
      "p85": 52.0,
      "unit": "$/hr"
    },
    "max_safe_discount": 30,
    "team": {
      "devs": 3,
      "hours_per_week_per_dev": 20,
      "focus_factor": 0.65
    },
    "costs": {
      "labor_rate_per_hour": 10.36,
      "fixed_monthly": 700
    },
    "pricing": {
      "market_rate": 67.0
    }
  }
}
```

#### dsm_relations_clusters.json

Dependency graph with task relationships and clusters.

```json
{
  "stories": [
    {
      "id": "T-001 - Task Name",
      "pert": {
        "optimistic": 1,
        "most_likely": 2,
        "pessimistic": 3
      },
      "cluster": "Cluster A",
      "color": "#3b82f6",
      "in": ["T-005"],
      "out": ["T-002", "T-003"]
    }
  ],
  "clusters": ["Cluster A", "Cluster B"],
  "coupling_density": 0.15
}
```

#### discount_viability.csv

Discount tier analysis results.

| Column | Description |
|--------|-------------|
| `discount_pct` | Discount percentage (0, 20, 40, etc.) |
| `effective_rate` | Effective hourly rate after discount |
| `revenue_p50` | Revenue at 50th percentile |
| `revenue_p85` | Revenue at 85th percentile |
| `cost_p50` | Cost at 50th percentile |
| `cost_p85` | Cost at 85th percentile |
| `margin_p50` | Margin at 50th percentile |
| `profit_probability` | Probability of profit |
| `is_safe` | Whether discount is safe (true/false) |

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

# Authenticate with Google Drive (opens browser for Google sign-in)
uv run dsm-viewer auth
```

### Configuration

Create a YAML configuration file (see `config/sample.yaml`):

```yaml
# Data source configuration
data_source:
  type: local                    # "local" or "gdrive"
  local_path: ./input           # Path to project input directory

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
  local_path: /path/to/input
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
uv run dsm-viewer auth login
```

## Dashboard

### Overview Tab

Displays project summary including:
- Project metadata and execution info
- Stakeholder breakdown (Primary, Secondary, Stakeholders)
- Key metrics (Features, Stories, Tasks, Total Effort)
- Risk alerts for high-risk items
- MVP vs Full scope comparison

### Timeline Tab

Interactive visualization of project schedule:
- **Gantt Chart** - Task timeline with dependencies
- **DSM Matrix** - Design Structure Matrix showing task relationships

### Scope Tab

Hierarchical scope visualization:
- **Sunburst Chart** - Features → Stories → Tasks hierarchy
- **Feature Breakdown** - Effort distribution by feature
- MVP features highlighted in green

### Risk Tab

Dependency and risk analysis:
- **Network Graph** - Interactive dependency visualization
- **Feedback Loops** - Tasks with rework potential
- **Risk Metrics** - Coupling density, critical path analysis
- **High-Risk Tasks** - Tasks with multiple dependencies

### Team Tab

Workload and capacity analysis:
- **Workload by Team** - Effort distribution (DEV, QA, Design, etc.)
- **Task Distribution** - Tasks by status
- **Capacity Gauge** - Team utilization percentage
- **Priority Breakdown** - Tasks by priority level
- **Team Details Table** - Detailed workload per team

### Cost Tab

Monte Carlo simulation results:
- **Duration Distribution** - P50, P85, P95 estimates
- **Cost Distribution** - Cost ranges with confidence intervals
- **Simulation Histogram** - Full distribution visualization

### Pricing Tab

Profitability analysis:
- **Break-Even Analysis** - Minimum viable rate
- **Discount Scenarios** - Profitability at each tier
- **Safe Discount Recommendation** - Maximum safe discount
- **Margin Analysis** - Expected margins by scenario

### Cross-Methodology Tab

Side-by-side comparison:
- **DSM Planning Estimates** - Sum of PERT expected values
- **DACU Simulation Results** - Monte Carlo P50/P85
- **Variance Analysis** - Difference between methodologies
- **Confidence Intervals** - Statistical uncertainty bounds

## API Reference

### REST Endpoints

#### Project Management

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/projects` | GET | List all available projects |
| `/api/projects/{name}` | GET | Get project details |
| `/api/projects/{name}/summary` | GET | Get project summary |

#### Scope Analysis

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/scope/{project}/hierarchy` | GET | Get scope hierarchy for sunburst |
| `/api/scope/{project}/features` | GET | Get feature breakdown |

#### Risk Analysis

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/risk/{project}/network` | GET | Get dependency network graph |
| `/api/risk/{project}/feedback-loops` | GET | Get feedback loop tasks |
| `/api/risk/{project}/risk-metrics` | GET | Get risk metrics |

#### Team Analysis

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/team/{project}/workload` | GET | Get workload by team |
| `/api/team/{project}/capacity` | GET | Get capacity analysis |
| `/api/team/{project}/task-distribution` | GET | Get task distribution |

#### Dashboard

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/` | GET | Dashboard home |
| `/htmx/dashboard/{execution}/{tab}` | GET | Dashboard tab content |
| `/htmx/whatif/calculate` | POST | What-if calculation |

#### Legacy Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/executions/{project}` | GET | List project executions |
| `/api/slots/{execution}` | GET | List execution slots |

### OpenAPI Documentation

When running the server, visit:
- Swagger UI: `http://localhost:8000/docs`
- ReDoc: `http://localhost:8000/redoc`
- OpenAPI JSON: `http://localhost:8000/openapi.json`

## Development

### Project Structure

```
dsm-viewer/
├── src/dsm_viewer/
│   ├── cli.py                  # CLI entry point
│   ├── costing.py              # Cost calculation logic
│   ├── gdrive.py               # Google Drive client
│   │
│   ├── ingestion/              # Data loading and normalization
│   │   ├── schema.py           # Pydantic models for both methodologies
│   │   ├── discovery.py        # Project discovery
│   │   ├── dsm_loader.py       # DSM Planning data loader
│   │   ├── dacu_loader.py      # DACU data loader
│   │   ├── project_loader.py   # Unified local loader
│   │   ├── drive_loader.py     # Google Drive loader
│   │   ├── unified_loader.py   # Multi-source loader
│   │   └── validation.py       # Data validation
│   │
│   ├── pricing/                # Pricing analysis
│   ├── schemas/                # Legacy Pydantic models
│   ├── visualization/          # Chart generation
│   │
│   └── web/                    # FastAPI application
│       ├── app.py              # App factory
│       ├── services.py         # Data services
│       ├── routes/
│       │   ├── dashboard.py    # Dashboard routes
│       │   ├── project_api.py  # Project API
│       │   ├── scope_api.py    # Scope analysis API
│       │   ├── risk_api.py     # Risk analysis API
│       │   └── team_api.py     # Team analysis API
│       └── templates/          # Jinja2 templates
│           ├── index.html
│           └── partials/
│               ├── overview.html
│               ├── scope.html
│               ├── risk.html
│               ├── team.html
│               └── cross_methodology.html
│
├── tests/                      # Test suite
├── config/                     # Sample configurations
└── docs/                       # Documentation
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

## Troubleshooting

### Common Issues

#### "No projects found"

Ensure your input directory structure matches the expected format:
- Projects should be top-level directories
- Each project needs either DSM Planning or DACU data (or both)
- Check file naming matches expected patterns (E2_1_personas.csv, E3_4_tasks.csv, etc.)

#### "Google Drive authentication failed"

```bash
# Re-authenticate
uv run dsm-viewer auth login

# Or use gcloud
gcloud auth application-default login \
  --scopes=https://www.googleapis.com/auth/drive.readonly
```

#### Charts not rendering

Ensure you have a stable internet connection for loading ECharts from CDN, or check browser console for JavaScript errors.

## License

MIT License - see [LICENSE](LICENSE) for details.
