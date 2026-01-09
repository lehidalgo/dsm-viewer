# DACU Viewer Data Architecture and Visualization Plan

**Date**: 2026-01-08 23:00:00
**Document**: 2026-01-08-230000_dacu_viewer_architecture.md

---

## 1. Executive Summary

This document defines the standardized data architecture for **DACU Viewer**, a web application that visualizes project planning data from two complementary methodologies:

1. **DSM Planning** - Generates requirements, personas, features, stories, tasks, and dependencies
2. **DACU Analysis** - Performs cost simulation, pricing analysis, and risk assessment

The plan includes:
- Complete data mapping of both methodologies
- Standardized ingestion layer design
- Unified normalized schema
- 40+ visualization proposals organized by theme

---

## 2. Data Source Analysis

### 2.1 Directory Structure Convention

```
data/
├── Project_A/
│   ├── DSM_Planning/          # Or timestamp-prefixed folder
│   │   ├── E2_1_personas.csv
│   │   ├── E2_3_features.csv
│   │   ├── E3_1_stories.csv
│   │   ├── E3_4_tasks.csv
│   │   ├── E4_3_metrics.csv
│   │   ├── execution_state.json
│   │   ├── exports/
│   │   ├── tasks/
│   │   └── input/
│   └── DACU/                  # Or timestamp-prefixed folder
│       ├── cost_analysis.json
│       ├── dsm_relations_clusters.json
│       ├── discount_viability.csv
│       ├── simulation_results_*.csv
│       └── pricing_*/
├── Project_B/
│   ├── DSM_Planning/
│   └── DACU/
```

### 2.2 DSM Planning Methodology Files

| File | Purpose | Key Fields |
|------|---------|------------|
| `E2_1_personas.csv` | User personas | Persona_ID, Name, Role, Goals, Pains, Behaviors, Permissions |
| `E2_2_projects.csv` | Sub-projects | ID, Name, Description |
| `E2_3_features.csv` | Features/epics | ID, Project, Name, Value_Description, KPIs, MVP, Business_Priority, Target_Personas |
| `E2_4_questions.csv` | Open questions | ID, Question, Status, Owner |
| `E3_1_stories.csv` | User stories | Story_ID, Feature_ID, Persona_ID, Title, User_Story, Acceptance_Criteria, Priority, Story_Points |
| `E3_4_tasks.csv` | Tasks with PERT | ID, Feature_ID, Story_ID, Name, Optimistic, Most_Likely, Pessimistic, FeedForwards, Feedbacks, Rework_Probs, Priority, Status |
| `E3_5_tests.csv` | Test cases | Test_ID, Story_ID, Title, Steps, Expected_Result |
| `E4_3_metrics.csv` | Project metrics | Metric_ID, Category, Target_Value, Threshold_Warning, Threshold_Critical |
| `execution_state.json` | Workflow state | project_code, run_id, epics status, current_epic |
| `exports/*.json` | JSON exports | All entities in JSON format |
| `tasks/*_research.md` | Feature research | Technical analysis per feature |
| `tasks/*_tasks.csv` | Feature tasks | Tasks breakdown per feature |

### 2.3 DACU Methodology Files

| File | Purpose | Key Fields |
|------|---------|------------|
| `cost_analysis.json` | Cost simulation results | slot_config, duration (p50/p85/p95), cost (p50/p85/p95), break_even_rate, max_safe_discount, team config, pricing |
| `dsm_relations_clusters.json` | DSM graph data | stories[], id, metadata (O/ML/P), cluster, in[], out[] |
| `discount_viability.csv` | Discount scenarios | discount_pct, effective_rate, revenue_p50/p85, cost_p50/p85, margin_p50/p85, profit_probability, is_safe |
| `simulation_results_*.csv` | Monte Carlo raw data | Individual simulation runs |
| `pricing_*/pricing_analysis.json` | Pricing recommendations | cost_basis, recommended_prices, price_analyses[], constraints |
| `analysis_metadata.json` | Analysis config | analysis_type, timestamp, input, config |
| `dsm_torn_matrix_clusters_scc_tearing.csv` | Execution sequence | Optimized task order |

---

## 3. Standardized Ingestion Layer

### 3.1 Architecture Overview

```mermaid
flowchart TD
    subgraph Sources
        L[Local Filesystem]
        D[Google Drive]
    end

    subgraph Discovery
        PD[Project Discovery]
        MV[Methodology Validator]
    end

    subgraph Loaders
        DSM[DSM Planning Loader]
        DACU[DACU Loader]
    end

    subgraph Schema
        NS[Normalized Schema]
    end

    subgraph Cache
        FC[File Cache]
        DC[Data Cache]
    end

    L --> PD
    D --> PD
    PD --> MV
    MV --> DSM
    MV --> DACU
    DSM --> NS
    DACU --> NS
    NS --> DC
    L --> FC
    D --> FC
```

### 3.2 Project Discovery Rules

```python
class ProjectDiscovery:
    """
    Project detection rules:
    1. A valid project contains at least one methodology folder
    2. DSM Planning folder detected by: E3_4_tasks.csv OR exports/tasks.json
    3. DACU folder detected by: cost_analysis.json OR dsm_relations_clusters.json
    4. Folder naming: {timestamp}_{methodology}_{name} OR {methodology}/
    """

    DSM_MARKERS = ["E3_4_tasks.csv", "exports/tasks.json", "E2_3_features.csv"]
    DACU_MARKERS = ["cost_analysis.json", "dsm_relations_clusters.json", "discount_viability.csv"]
```

### 3.3 Unified Data Model

```python
@dataclass
class Project:
    id: str
    name: str
    code: str
    run_id: str
    created_at: datetime
    updated_at: datetime
    source_type: Literal["local", "drive"]
    source_path: str

    # Methodology availability
    has_dsm_planning: bool
    has_dacu: bool

    # Loaded data
    dsm_data: Optional[DSMPlanningData]
    dacu_data: Optional[DACUData]

@dataclass
class DSMPlanningData:
    personas: List[Persona]
    projects: List[SubProject]
    features: List[Feature]
    stories: List[Story]
    tasks: List[Task]
    tests: List[TestCase]
    metrics: List[Metric]
    questions: List[Question]
    execution_state: ExecutionState

@dataclass
class DACUData:
    metadata: AnalysisMetadata
    cost_analysis: Dict[str, SlotCostAnalysis]
    dsm_graph: DSMGraph
    discount_viability: List[DiscountScenario]
    pricing_analysis: Dict[str, PricingAnalysis]
    simulations: Dict[str, List[SimulationRun]]

@dataclass
class Task:
    id: str
    feature_id: str
    story_id: str
    persona_id: str
    team: str
    name: str
    # PERT estimates
    optimistic: float
    most_likely: float
    pessimistic: float
    pert_expected: float  # (O + 4*ML + P) / 6
    # Dependencies
    feed_forwards: List[str]
    feedbacks: List[str]
    rework_probability: float
    # Status
    priority: str
    status: str

@dataclass
class SlotCostAnalysis:
    slot_config: str
    n_simulations: int
    duration: PERTDistribution  # p50, p85, p95
    cost: PERTDistribution
    break_even_rate: PERTDistribution
    max_safe_discount: int
    team: TeamConfig
    costs: CostConfig
    pricing: PricingConfig

@dataclass
class DSMGraph:
    nodes: List[DSMNode]
    edges: List[DSMEdge]
    clusters: List[Cluster]
    stats: DSMStats

@dataclass
class DSMStats:
    total_tasks: int
    total_dependencies: int
    feedback_loops: int
    clusters_count: int
    coupling_density: float
```

### 3.4 Loader Interface

```python
from abc import ABC, abstractmethod
from pathlib import Path

class DataSourceLoader(ABC):
    """Abstract base class for data source loaders."""

    @abstractmethod
    def list_projects(self) -> List[ProjectSummary]:
        """List all available projects."""
        pass

    @abstractmethod
    def load_project(self, project_id: str) -> Project:
        """Load a complete project with all methodology data."""
        pass

    @abstractmethod
    def load_file(self, path: str) -> bytes:
        """Load raw file content."""
        pass

class LocalFileLoader(DataSourceLoader):
    """Loads projects from local filesystem."""

    def __init__(self, base_path: Path):
        self.base_path = base_path

class DriveLoader(DataSourceLoader):
    """Loads projects from Google Drive."""

    def __init__(self, credentials_path: Path, root_folder_id: str):
        self.credentials_path = credentials_path
        self.root_folder_id = root_folder_id
```

---

## 4. Visualization Catalog

### 4.1 Overview Tab Visualizations

| # | Name | Question Answered | Data Required | Interactions |
|---|------|-------------------|---------------|--------------|
| 1 | **Project Identity Card** | What project are we viewing? | execution_state.json, E2_3_features.csv | None |
| 2 | **KPI Summary Cards** | What are key project metrics? | cost_analysis.json, E4_3_metrics.csv | Click to drill-down |
| 3 | **Risk Alert Banner** | Are there critical risks? | dsm_relations_clusters.json (feedback_loops), discount_viability.csv | Dismiss, View Details |
| 4 | **Phase Progress Gauge** | How complete is each phase? | E3_4_tasks.csv (status), execution_state.json | Hover for details |
| 5 | **Cost Confidence Meter** | How confident is cost estimate? | cost_analysis.json (p50/p85/p95 spread) | None |
| 6 | **Discount Safety Indicator** | Is current discount safe? | discount_viability.csv | Change discount |

### 4.2 Timeline Tab Visualizations

| # | Name | Question Answered | Data Required | Interactions |
|---|------|-------------------|---------------|--------------|
| 7 | **Gantt Chart** | What is task schedule? | E3_4_tasks.csv (PERT dates), dsm_torn_matrix.csv (sequence) | Zoom, Pan, Click task |
| 8 | **DSM Matrix Heatmap** | What are task dependencies? | dsm_relations_clusters.json | Zoom, Highlight row/col |
| 9 | **Clustered DSM View** | What are natural work groups? | dsm_relations_clusters.json (clusters) | Toggle clusters |
| 10 | **Critical Path Highlight** | What tasks block completion? | dsm_relations_clusters.json, PERT calc | Toggle on/off |
| 11 | **Execution Sequence Timeline** | What is optimal task order? | dsm_torn_matrix_clusters_scc_tearing.csv | Scroll, Filter by feature |
| 12 | **Feedback Loop Diagram** | Which tasks cause rework? | dsm_relations_clusters.json (feedbacks) | Click loop to expand |
| 13 | **Phase Timeline Breakdown** | How long is each phase? | E3_4_tasks.csv by feature, cost_analysis.json duration | Hover for stats |
| 14 | **Milestone View** | What are key delivery dates? | E3_4_tasks.csv, derived milestones | Click milestone |

### 4.3 Cost Tab Visualizations

| # | Name | Question Answered | Data Required | Interactions |
|---|------|-------------------|---------------|--------------|
| 15 | **Cost Distribution Histogram** | What is cost probability? | simulation_results_*.csv | Change slot, zoom |
| 16 | **Cost by Feature Treemap** | Where is cost concentrated? | E3_4_tasks.csv (PERT by feature) | Click to drill-down |
| 17 | **Cost by Persona Donut** | Who consumes most effort? | E3_4_tasks.csv by persona | Toggle personas |
| 18 | **Labor vs Fixed Cost Stacked** | What is cost composition? | cost_analysis.json (team, costs) | Toggle slot |
| 19 | **Break-Even Rate Gauge** | What hourly rate breaks even? | cost_analysis.json (break_even_rate) | Change slot |
| 20 | **Cost Sensitivity Spider** | What drives cost changes? | Derived from cost_analysis.json | Adjust parameters |
| 21 | **PERT Optimistic/Pessimistic Range** | What is cost uncertainty? | E3_4_tasks.csv (O/ML/P) | Sort by variance |
| 22 | **Cumulative Cost S-Curve** | How does cost accumulate? | E3_4_tasks.csv, sequence | Compare slots |

### 4.4 Pricing Tab Visualizations

| # | Name | Question Answered | Data Required | Interactions |
|---|------|-------------------|---------------|--------------|
| 23 | **Price vs Margin Curve** | How does price affect margin? | pricing_analysis.json | Drag price slider |
| 24 | **Discount Viability Heatmap** | Which discounts are safe? | discount_viability.csv | Click cell for details |
| 25 | **Profit Probability Distribution** | What is chance of profit? | discount_viability.csv | Change discount |
| 26 | **Revenue vs Cost Area Chart** | What is the margin area? | discount_viability.csv | Compare discounts |
| 27 | **Recommended Price Ladder** | What prices should we quote? | pricing_analysis.json | Click price tier |
| 28 | **Loss Risk Meter** | What is probability of loss? | pricing_analysis.json (loss_probability) | Change price |
| 29 | **Slot Comparison Table** | How do configs compare? | cost_analysis.json (all slots) | Sort, Filter |
| 30 | **Break-Even Analysis Line** | When do we break even? | pricing_analysis.json, simulations | Overlay scenarios |

### 4.5 Scope Tab Visualizations

| # | Name | Question Answered | Data Required | Interactions |
|---|------|-------------------|---------------|--------------|
| 31 | **Feature Hierarchy Sunburst** | What is feature structure? | E2_3_features.csv, E3_1_stories.csv, E3_4_tasks.csv | Click to zoom |
| 32 | **MVP vs Full Scope Comparison** | What is MVP subset? | E2_3_features.csv (MVP flag) | Toggle MVP |
| 33 | **Story Points by Feature Bar** | Which features are largest? | E3_1_stories.csv, E3_4_tasks.csv | Sort, Filter |
| 34 | **Persona Coverage Matrix** | Which personas are served? | E2_3_features.csv, E2_1_personas.csv | Highlight persona |
| 35 | **Feature Priority Quadrant** | What should we build first? | E2_3_features.csv (priority, ROI) | Click quadrant |
| 36 | **Scope Funnel** | How does scope cascade? | Features → Stories → Tasks → Tests | Animate flow |
| 37 | **Test Coverage Heatmap** | What is test coverage? | E3_5_tests.csv, E3_1_stories.csv | Click story |

### 4.6 Risk Tab Visualizations

| # | Name | Question Answered | Data Required | Interactions |
|---|------|-------------------|---------------|--------------|
| 38 | **Risk Matrix (Impact x Probability)** | What are top risks? | E4_3_metrics.csv, derived | Click risk |
| 39 | **Feedback Loop Network** | What creates rework? | dsm_relations_clusters.json (feedbacks) | Zoom, Pan |
| 40 | **Rework Probability Histogram** | How much rework expected? | E3_4_tasks.csv (Rework_Probs) | Sort by risk |
| 41 | **Open Questions Timeline** | What needs resolution? | E2_4_questions.csv | Filter by status |
| 42 | **Dependency Depth Chart** | What is longest chain? | dsm_relations_clusters.json | Highlight path |
| 43 | **Coupling Density Gauge** | How coupled is design? | E4_3_metrics.csv (DSM_Density) | Compare to benchmarks |

### 4.7 Team Tab Visualizations

| # | Name | Question Answered | Data Required | Interactions |
|---|------|-------------------|---------------|--------------|
| 44 | **Workload by Team Member** | Who has most work? | E3_4_tasks.csv (Team), PERT | Change timeframe |
| 45 | **Skill/Persona Allocation** | What skills are needed? | E3_4_tasks.csv, E2_1_personas.csv | Group by skill |
| 46 | **Concurrent Task Load** | What is parallelism? | E3_4_tasks.csv, sequence | Animate timeline |
| 47 | **Resource Utilization Timeline** | When are resources busy? | Derived from schedule | Zoom, Pan |
| 48 | **Team Capacity vs Demand** | Can team deliver? | cost_analysis.json (team), tasks | Adjust team size |

### 4.8 Cross-Methodology Views

| # | Name | Question Answered | Data Required | Interactions |
|---|------|-------------------|---------------|--------------|
| 49 | **Requirements-to-Cost Traceability** | What costs what? | E2_3_features.csv + cost_analysis.json | Click feature |
| 50 | **Persona ROI Analysis** | Which personas give best ROI? | E2_1_personas.csv + costs per persona | Sort by ROI |
| 51 | **Planning vs Simulation Delta** | How close are estimates? | E3_4_tasks.csv PERT vs simulation_results | Scatter plot |
| 52 | **End-to-End Project Summary** | What is full picture? | All sources | Tab navigation |
| 53 | **Version Comparison** | How did plan change? | Multiple runs | Side-by-side |

---

## 5. Visualization Framework Recommendation

### 5.1 Primary Framework: Apache ECharts

**Rationale:**
- Excellent performance with large datasets
- Rich chart types (DSM heatmaps, Gantt, Sunburst, Treemap)
- Built-in interactions (zoom, pan, brush, tooltip)
- Good TypeScript support
- SSR-friendly for Next.js

### 5.2 Supplementary Libraries

| Use Case | Library | Reason |
|----------|---------|--------|
| Tables | AG Grid or TanStack Table | Advanced sorting, filtering, grouping |
| DSM Matrix | D3.js + custom | Complex interaction patterns |
| Network graphs | vis.js or Cytoscape.js | Feedback loop visualization |
| Simple gauges | Existing Tailwind components | Consistent styling |

### 5.3 UI Component Structure

```mermaid
flowchart TD
    subgraph Layout
        H[Header with Project Selector]
        N[Tab Navigation]
        S[Sidebar with Filters]
        M[Main Content Area]
    end

    subgraph ChartComponents
        C1[ChartCard - wrapper]
        C2[ChartHeader - title, actions]
        C3[ChartBody - visualization]
        C4[ChartFooter - legend, notes]
    end

    H --> N
    N --> S
    N --> M
    M --> C1
    C1 --> C2
    C1 --> C3
    C1 --> C4
```

---

## 6. Implementation Roadmap

### Phase 1: Foundation
1. Implement project discovery and validation
2. Build local filesystem loader
3. Create normalized schema parsers
4. Set up data caching layer

### Phase 2: Core Visualizations
1. Overview tab with KPI cards
2. Timeline tab with Gantt and DSM matrix
3. Cost tab with distribution charts
4. Pricing tab with discount analysis

### Phase 3: Advanced Features
1. Google Drive integration
2. Cross-methodology views
3. Scenario comparison
4. Export and sharing

### Phase 4: Polish
1. Performance optimization
2. Mobile responsiveness
3. Accessibility compliance
4. Documentation

---

## 7. Data Validation Rules

```python
class ProjectValidator:
    """Validates project data completeness and consistency."""

    def validate_dsm_planning(self, data: DSMPlanningData) -> List[ValidationError]:
        errors = []

        # Check required files
        if not data.features:
            errors.append(ValidationError("E2_3_features.csv missing or empty"))
        if not data.tasks:
            errors.append(ValidationError("E3_4_tasks.csv missing or empty"))

        # Check referential integrity
        feature_ids = {f.id for f in data.features}
        for task in data.tasks:
            if task.feature_id not in feature_ids:
                errors.append(ValidationError(f"Task {task.id} references unknown feature {task.feature_id}"))

        # Check PERT estimates
        for task in data.tasks:
            if task.optimistic > task.most_likely:
                errors.append(ValidationError(f"Task {task.id}: Optimistic > Most Likely"))
            if task.most_likely > task.pessimistic:
                errors.append(ValidationError(f"Task {task.id}: Most Likely > Pessimistic"))

        return errors

    def validate_dacu(self, data: DACUData) -> List[ValidationError]:
        errors = []

        # Check required files
        if not data.cost_analysis:
            errors.append(ValidationError("cost_analysis.json missing"))
        if not data.dsm_graph.nodes:
            errors.append(ValidationError("dsm_relations_clusters.json missing or empty"))

        # Check probability bounds
        for scenario in data.discount_viability:
            if not 0 <= scenario.profit_probability <= 1:
                errors.append(ValidationError(f"Invalid probability {scenario.profit_probability}"))

        return errors
```

---

## 8. Appendix: Sample Data Mappings

### 8.1 Feature to Visualization Mapping

```mermaid
flowchart LR
    subgraph DSM_Planning
        F[Features]
        S[Stories]
        T[Tasks]
        P[Personas]
    end

    subgraph DACU
        C[Cost Analysis]
        D[Discount]
        PR[Pricing]
        G[DSM Graph]
    end

    subgraph Visualizations
        V1[Scope Sunburst]
        V2[Cost Treemap]
        V3[Gantt Chart]
        V4[DSM Matrix]
        V5[Pricing Curve]
    end

    F --> V1
    S --> V1
    T --> V1
    T --> V2
    T --> V3
    G --> V4
    C --> V2
    D --> V5
    PR --> V5
```

### 8.2 Field Mapping Reference

| Visualization | Primary Data | Secondary Data | Computed Fields |
|---------------|--------------|----------------|-----------------|
| Gantt Chart | E3_4_tasks.csv | dsm_torn_matrix.csv | start_date, end_date, slack |
| DSM Matrix | dsm_relations_clusters.json | - | coupling_density |
| Cost Histogram | simulation_results_*.csv | - | histogram bins |
| Discount Heatmap | discount_viability.csv | - | color gradient |
| Scope Sunburst | E2_3_features.csv | E3_1_stories.csv, E3_4_tasks.csv | hierarchy depth |
| Risk Matrix | E4_3_metrics.csv | dsm_relations_clusters.json | impact_score, probability_score |

---

## 9. Conclusion

This architecture provides:

1. **Unified data access** across local and cloud storage
2. **Methodology abstraction** hiding source complexity
3. **Rich visualization catalog** (53 visualizations) covering all aspects of project planning
4. **Scalable design** supporting multiple projects and comparison views

The next step is to implement the ingestion layer and begin building the core visualization components.
