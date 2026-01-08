# Product Analytics Storytelling Architecture for DSM Viewer

**Date**: 2026-01-08 21:30:14
**Document**: 2026-01-08-213014_product_analytics_storytelling.md

---

## Table of Contents

1. [Overview: Most Relevant Information](#1-overview-most-relevant-information)
2. [Overview Layout & Narrative](#2-overview-layout--narrative)
3. [Tab Order Proposal](#3-tab-order-proposal)
4. [README/Info UX Pattern Specification](#4-readmeinfo-ux-pattern-specification)
5. [Per-Tab README Content](#5-per-tab-readme-content)
6. [Appendix: Data Requirements for Missing KPIs](#appendix-data-requirements-for-missing-kpis)

---

## 1. Overview: Most Relevant Information

### Current State Analysis

The DSM Viewer currently exposes the following data across tabs:

| Data Category | Available Metrics | Source |
|---------------|-------------------|--------|
| **Duration** | P50, P85, P95 days | `cost_analysis.json` |
| **Cost** | P50, P85, P95 EUR (internal) | `cost_analysis.json` |
| **Pricing** | Market rate, effective rate, recommended prices | `pricing_analysis.json` |
| **Margin** | Expected margin, margin %, profit probability | `discount_viability.csv` |
| **Scope** | Total tasks, clusters, dependencies, feedback loops | `dsm_relations_clusters.json` |
| **Team** | Devs, hours/week, focus factor | Configuration |
| **Risk** | Max safe discount, loss probability | Monte Carlo simulation |

### Overview Page: Decision-Relevant Information

The Overview must answer these stakeholder questions in under 2 minutes:

```mermaid
flowchart TD
    A[What are we building?] --> B[How long will it take?]
    B --> C[How much will it cost?]
    C --> D[What's the pricing strategy?]
    D --> E[What are the risks?]
    E --> F[What if assumptions change?]
```

### Recommended Overview Sections

#### OV-SEC-01: Executive Snapshot

**Stakeholder question**: "Give me the 30-second summary."

| Element | Source | Rationale |
|---------|--------|-----------|
| Project name / execution ID | URL path | Identity |
| Last calculation timestamp | File metadata | Currency |
| Duration (P85) | `cost_data[slot].duration.p85` | Primary timeline metric |
| Total Cost (P85) | `cost_data[slot].cost.p85` | Internal cost baseline |
| Expected Margin | `discount_data.margin_p85` | Profit indicator |
| Profit Probability | `discount_data.profit_probability` | Risk indicator |

**Layout**: 4 hero KPI cards in a single row (current implementation is good).

#### OV-SEC-02: Scope at a Glance

**Stakeholder question**: "What's the scope of this project?"

| Element | Source | Rationale |
|---------|--------|-----------|
| Total Tasks | `dsm_relations_clusters.json → stories.length` | Scope magnitude |
| Total Dependencies | Sum of `story.out` arrays | Complexity indicator |
| Clusters | Unique cluster count | Work package count |
| Feedback Loops | Tasks with `in` dependencies from later tasks | Risk/iteration indicator |

**Layout**: Secondary stats row (4 small cards) or collapsible details.

**Missing**: Top 5 Features/Stories by cost. **Requires**: Feature/Story-level cost attribution (see Appendix).

#### OV-SEC-03: Plan & Timeline Story

**Stakeholder question**: "When will this be done? What are the phases?"

| Element | Current Status | Source |
|---------|----------------|--------|
| Duration range (P50–P95) | Available | `cost_data[slot].duration` |
| Phase breakdown | **Partial** | `phase_timeline.html` aggregates by phase |
| Critical path | **Missing** | Requires DSM sequence analysis |
| Milestones | **Missing** | Requires milestone definitions |

**Layout**: Collapsible "Phase Breakdown & Timeline" section (current implementation).

**Enhancement needed**: Add phase-level duration and cost rollup to Overview.

#### OV-SEC-04: Cost & Pricing Composition

**Stakeholder question**: "Why does it cost this much? What's the pricing?"

| Element | Source | Rationale |
|---------|--------|-----------|
| Labor Cost | `duration.p85 * 8 * labor_rate` | Primary cost driver |
| Fixed Costs | `(duration.p85 / 20) * fixed_monthly` | Infrastructure/overhead |
| Market Rate | `pricing.market_rate` | Pricing baseline |
| Effective Rate | `discount_data.effective_rate` | After discount |
| Recommended Prices | `pricing_analysis.json → recommended_prices` | Decision guidance |

**Layout**: Collapsible "Hourly Billing Breakdown" (current implementation is effective).

#### OV-SEC-05: Risks & Sensitivities

**Stakeholder question**: "What could go wrong? What if things change?"

| Element | Source | Rationale |
|---------|--------|-----------|
| Profit Probability | `discount_data.profit_probability` | Primary risk metric |
| Max Safe Discount | `cost_data[slot].max_safe_discount` | Pricing ceiling |
| Discount vs Threshold Alert | Computed | Risk warning |
| Data Quality Score | **Missing** | Quality confidence |

**Layout**: Alert banner for risk conditions + collapsible Monte Carlo plots.

#### OV-SEC-06: Next Steps / Drill-Down

**Stakeholder question**: "Where do I go to learn more?"

| Link | Purpose |
|------|---------|
| DSM Matrix | Understand task dependencies |
| Cost Analysis | Deep dive into cost drivers |
| Pricing Analysis | Evaluate pricing options |
| What-If Analysis | Scenario planning |

**Layout**: Row of navigation buttons (current implementation).

---

## 2. Overview Layout & Narrative

### Storytelling Flow

The Overview tells this story in sequence:

```
"We're building [PROJECT] which will take approximately [DURATION] days
and cost [COST] EUR internally. At the current [DISCOUNT]% discount,
we expect [MARGIN] EUR margin with [PROBABILITY]% confidence of profit.

The project includes [TASKS] tasks organized into [CLUSTERS] work clusters,
with [DEPENDENCIES] dependencies. [FEEDBACK_LOOPS] tasks involve iteration risk.

Cost is driven by [HOURS] billable hours at [LABOR_RATE] EUR/hour internal rate,
plus [FIXED_MONTHS] months of fixed costs at [FIXED_MONTHLY] EUR/month.

At our market rate of [MARKET_RATE] EUR/hour, we can safely offer up to
[MAX_DISCOUNT]% discount while maintaining profitability.

[If discount > max_safe: WARNING - Current discount exceeds safe threshold.]

Explore DSM Matrix for dependency details, Cost Analysis for cost breakdown,
or run What-If scenarios to test alternative assumptions."
```

### Stakeholder Talk Track (30 seconds)

> "This execution shows a project estimated at [DURATION] days delivery,
> [COST] EUR internal cost. At [DISCOUNT]% discount, we're projecting
> [MARGIN] EUR margin with [PROBABILITY]% profit confidence.
> The safe discount ceiling is [MAX_DISCOUNT]%, so we have
> [HEADROOM] percentage points of buffer. Let me show you the
> cost breakdown and pricing options."

### Visual Hierarchy

```
┌─────────────────────────────────────────────────────────────┐
│ Project Overview                      [discount] · [slot]   │
├─────────────────────────────────────────────────────────────┤
│ ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────┐        │
│ │ Duration │ │   Cost   │ │  Margin  │ │ Profit % │  HERO  │
│ │  P85     │ │   P85    │ │   P85    │ │          │  KPIs  │
│ └──────────┘ └──────────┘ └──────────┘ └──────────┘        │
├─────────────────────────────────────────────────────────────┤
│ ⚠ Risk Alert (conditional)                                  │
├─────────────────────────────────────────────────────────────┤
│ ▸ Hourly Billing Breakdown (collapsible)                    │
│ ▸ Phase Breakdown & Timeline (collapsible)                  │
│ ▸ Monte Carlo Simulation Plots (collapsible)                │
│ ▸ Slot Configurations (collapsible, if multi-slot)          │
├─────────────────────────────────────────────────────────────┤
│ [DSM Matrix] [Pricing] [Cost Analysis] [What-If]  NAV BTNS  │
└─────────────────────────────────────────────────────────────┘
```

---

## 3. Tab Order Proposal

### Current Tab Order

```
Overview → DSM → Gantt → Cost → Pricing → What-If
```

### Proposed Tab Order (Stakeholder Presentation Flow)

```mermaid
flowchart LR
    A[Overview] --> B[Scope]
    B --> C[Timeline]
    C --> D[Cost]
    D --> E[Pricing]
    E --> F[Scenarios]
    F --> G[Data]
```

| Order | Tab | Purpose | Stakeholder Question |
|-------|-----|---------|---------------------|
| 1 | **Overview** | Executive summary | "What's the bottom line?" |
| 2 | **DSM** | Scope & structure | "What are we building?" |
| 3 | **Gantt** | Timeline & phases | "When will it be done?" |
| 4 | **Cost** | Cost breakdown | "Why does it cost this much?" |
| 5 | **Pricing** | Price recommendations | "What should we charge?" |
| 6 | **What-If** | Scenario analysis | "What if things change?" |
| 7 | **Data** | Raw data explorer | "Show me the details" |

### Tab Renaming Suggestions

| Current | Suggested | Rationale |
|---------|-----------|-----------|
| DSM | Scope & Dependencies | More stakeholder-friendly |
| Gantt | Timeline | Standard terminology |
| Cost | Cost Analysis | Descriptive |
| Pricing | Pricing Strategy | Action-oriented |
| What-If | Scenarios | Simpler |

### Implementation: Tab Configuration

```python
TAB_CONFIG = [
    {"id": "overview", "label": "Overview", "icon": "grid"},
    {"id": "dsm", "label": "Scope", "icon": "hierarchy"},
    {"id": "gantt", "label": "Timeline", "icon": "calendar"},
    {"id": "cost", "label": "Cost", "icon": "dollar"},
    {"id": "pricing", "label": "Pricing", "icon": "tag"},
    {"id": "whatif", "label": "Scenarios", "icon": "lightbulb"},
    {"id": "data", "label": "Data", "icon": "table"},
]
```

---

## 4. README/Info UX Pattern Specification

### Primary Pattern: Info Icon + Scrollable Modal

```mermaid
flowchart LR
    A[Tab Header] --> B[ⓘ Info Icon]
    B --> C{Click}
    C --> D[Modal Opens]
    D --> E[Scrollable README]
    E --> F[Close: ESC/X/Outside]
```

#### Visual Specification

```
┌─────────────────────────────────────────────────────────────┐
│ Tab Title                                           [ⓘ]    │
└─────────────────────────────────────────────────────────────┘
                                                      ↓ click
┌─────────────────────────────────────────────────────────────┐
│ ╔═══════════════════════════════════════════════════════╗   │
│ ║  How to Read: [Tab Name]                         [✕]  ║   │
│ ╠═══════════════════════════════════════════════════════╣   │
│ ║                                                       ║   │
│ ║  ## Purpose                                           ║   │
│ ║  One-sentence purpose statement.                      ║   │
│ ║                                                       ║   │
│ ║  ## What This Answers                                 ║   │
│ ║  - Stakeholder question 1                             ║   │
│ ║  - Stakeholder question 2                             ║   │
│ ║                                                       ║   │
│ ║  ## How to Read the KPIs                              ║   │
│ ║  | KPI | Meaning | Good/Bad |                         ║   │
│ ║  |-----|---------|----------|                         ║   │
│ ║                                                       ║   │
│ ║  ## Talk Track                                        ║   │
│ ║  > "Here's what you'd say..."                         ║   │
│ ║                                                       ║   │
│ ║  ## Next: [Link to next tab]                          ║   │
│ ║                                                       ║   │
│ ╚═══════════════════════════════════════════════════════╝   │
└─────────────────────────────────────────────────────────────┘
```

#### CSS Specification

```css
/* Info icon button */
.tab-info-btn {
  width: 1.5rem;
  height: 1.5rem;
  border-radius: 50%;
  background: transparent;
  border: 1px solid var(--ink-300);
  color: var(--ink-500);
  font-size: 0.75rem;
  cursor: pointer;
  transition: all 0.15s ease;
}

.tab-info-btn:hover {
  background: var(--ink-100);
  border-color: var(--ink-400);
  color: var(--ink-700);
}

/* Modal overlay */
.info-modal-overlay {
  position: fixed;
  inset: 0;
  background: rgba(0, 0, 0, 0.4);
  display: flex;
  align-items: center;
  justify-content: center;
  z-index: 50;
}

/* Modal content */
.info-modal {
  background: white;
  border: 1px solid var(--ink-200);
  max-width: 600px;
  max-height: 80vh;
  width: 90%;
  overflow: hidden;
  display: flex;
  flex-direction: column;
}

.info-modal-header {
  padding: 1rem 1.5rem;
  border-bottom: 1px solid var(--ink-200);
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.info-modal-body {
  padding: 1.5rem;
  overflow-y: auto;
  line-height: 1.6;
}
```

#### JavaScript Implementation

```javascript
// Tab info modal system
const TabInfo = {
  open(tabId) {
    const content = TAB_README_CONTENT[tabId];
    if (!content) return;

    const modal = document.createElement('div');
    modal.className = 'info-modal-overlay';
    modal.innerHTML = `
      <div class="info-modal">
        <div class="info-modal-header">
          <h2 class="text-lg font-medium text-ink-900">How to Read: ${content.title}</h2>
          <button onclick="TabInfo.close()" class="text-ink-400 hover:text-ink-600">
            <svg class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M6 18L18 6M6 6l12 12"/>
            </svg>
          </button>
        </div>
        <div class="info-modal-body prose prose-sm">
          ${content.html}
        </div>
      </div>
    `;

    modal.addEventListener('click', (e) => {
      if (e.target === modal) TabInfo.close();
    });

    document.body.appendChild(modal);
    document.addEventListener('keydown', TabInfo.handleEsc);
  },

  close() {
    document.querySelector('.info-modal-overlay')?.remove();
    document.removeEventListener('keydown', TabInfo.handleEsc);
  },

  handleEsc(e) {
    if (e.key === 'Escape') TabInfo.close();
  }
};
```

### Fallback Pattern: Collapsible Expander

For contexts where modals are disruptive (e.g., during active data exploration):

```html
<details class="tab-readme bg-ink-50 border-b border-ink-200">
  <summary class="px-4 py-2 cursor-pointer text-sm text-ink-600 hover:bg-ink-100">
    <span class="flex items-center gap-2">
      <svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
        <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2"
              d="M13 16h-1v-4h-1m1-4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z"/>
      </svg>
      How to read this tab
    </span>
  </summary>
  <div class="px-4 pb-4 text-sm text-ink-700">
    <!-- README content -->
  </div>
</details>
```

---

## 5. Per-Tab README Content

### TAB-01: Overview

```markdown
## Purpose
The executive summary showing project cost, timeline, and risk at a glance.

## What This Answers
- What's the bottom line on this project?
- How long will it take and how much will it cost?
- Is this project financially viable at the proposed discount?

## Key Metrics Explained

| Metric | Meaning | What to Look For |
|--------|---------|------------------|
| Duration (P85) | 85% confidence delivery timeframe | Higher = more buffer |
| Cost (P85) | Internal delivery cost at 85th percentile | Primary budget figure |
| Margin | Revenue minus cost at selected discount | Positive = profitable |
| Profit Probability | % of Monte Carlo runs profitable | >85% = safe |

## How to Interpret

**Duration P85**: "We have 85% confidence the project completes within this many days."
Use P50 for aggressive targets, P85 for commitments, P95 for worst-case planning.

**Profit Probability**: Based on 10,000 Monte Carlo simulations comparing cost distribution
against fixed revenue at the selected discount. Below 50% = more likely to lose money.

## Common Pitfalls
- Comparing P50 cost against P85 revenue creates false optimism
- Margin assumes all hours are billable at the stated rate
- Fixed costs scale with duration—longer projects absorb more overhead

## Talk Track (30 seconds)
> "This project estimates [DURATION] days at [COST] EUR internal cost.
> At [DISCOUNT]% discount, we project [MARGIN] EUR margin with [PROBABILITY]%
> profit confidence. Our safe discount ceiling is [MAX_DISCOUNT]%."

## Next Steps
- **Understand scope**: Go to DSM tab for task dependencies
- **See timeline**: Go to Gantt tab for phase breakdown
- **Analyze costs**: Go to Cost tab for detailed breakdown
```

### TAB-02: DSM (Scope & Dependencies)

```markdown
## Purpose
Visualize task dependencies using Design Structure Matrix methodology to understand
project complexity and identify iteration risks.

## What This Answers
- How are tasks related to each other?
- Which tasks can run in parallel vs. sequentially?
- Where are potential feedback loops (rework risks)?
- How is work organized into clusters?

## Key Metrics Explained

| Metric | Meaning | What to Look For |
|--------|---------|------------------|
| Total Tasks | Number of work items | Scope magnitude |
| Dependencies | Task-to-task relationships | Complexity indicator |
| Clusters | Grouped related tasks | Natural work packages |
| Feedback Loops | Back-dependencies | Iteration/rework risk |

## How to Read the Matrix

**Feedforward (below diagonal)**: Normal sequential dependencies. Task in row depends on task in column.

**Feedback (above diagonal)**: Iteration risk. Task in row needs input from a task that comes later,
creating potential rework cycles.

**Clusters**: Shaded blocks along diagonal represent groups of tightly-coupled tasks that
should be assigned to the same team or sprint.

## Matrix Views

| View | Purpose |
|------|---------|
| Base DSM | Original task order |
| Clustered DSM | Tasks grouped by dependency clusters |
| Torn Matrix (SCC) | Optimized order using strongly-connected components |
| Torn Matrix (Tarjan) | Alternative optimization using Tarjan's algorithm |

## Common Pitfalls
- High feedback count doesn't mean failure—iteration is normal in design work
- Empty clusters may indicate missing dependency data
- Very large clusters suggest scope may need decomposition

## Talk Track
> "The project contains [TASKS] tasks with [DEPS] dependencies. We've identified
> [CLUSTERS] natural work clusters. There are [FEEDBACK] tasks with iteration risk
> that may require rework. The torn matrix shows the optimal execution sequence."

## Next Steps
- **See timeline**: Go to Gantt tab for scheduled view
- **Understand costs**: Go to Cost tab to see cost drivers
```

### TAB-03: Gantt (Timeline)

```markdown
## Purpose
Visualize the project timeline showing task durations, dependencies, and
parallel work opportunities.

## What This Answers
- How long will each task take?
- What's the critical path?
- Where can work happen in parallel?
- How do dependencies affect scheduling?

## View Options Explained

| Option | Meaning |
|--------|---------|
| Dependency Order | Tasks sorted by execution sequence |
| Cluster Grouping | Tasks grouped by work cluster |
| Color by Cluster | Visual grouping by dependency cluster |
| Color by Priority | Highlight critical vs. optional tasks |
| Cost Overlay | Bar width proportional to task cost |

## How to Read the Chart

**Bar Length**: Represents PERT duration estimate (weighted average of optimistic,
most likely, and pessimistic estimates).

**Vertical Position**: Represents execution sequence based on DSM analysis.

**Arrows**: Show dependencies—tasks must complete before dependent tasks start.

**Red Arrows**: Feedback dependencies—indicate iteration risk.

## Duration Calculation

```
PERT Duration = (Optimistic + 4×MostLikely + Pessimistic) / 6
```

The chart shows expected durations. Monte Carlo simulation provides probability distributions.

## Common Pitfalls
- Gantt shows planned parallelism—actual depends on team capacity
- Dependencies assume tasks complete 100% before dependents start
- Duration doesn't include buffer for unknowns

## Talk Track
> "The timeline shows [TOTAL_DURATION] days total duration with tasks organized by
> [VIEW]. The longest sequence of dependent tasks forms the critical path at
> approximately [CRITICAL_PATH] days. We have [PARALLEL] tasks that can run in parallel."

## Next Steps
- **Understand costs**: Go to Cost tab for cost breakdown
- **See pricing**: Go to Pricing tab for price recommendations
```

### TAB-04: Cost Analysis

```markdown
## Purpose
Break down internal delivery costs by component (labor, fixed costs) and compare
across slot configurations.

## What This Answers
- Why does this project cost what it costs?
- What's the split between labor and fixed costs?
- How do different configurations compare?
- What discount levels are financially safe?

## Key Metrics Explained

| Metric | Meaning | Calculation |
|--------|---------|-------------|
| Labor Cost | Time × Rate | Hours × Labor Rate |
| Fixed Costs | Overhead | Months × Monthly Fixed |
| Total Cost | Full internal cost | Labor + Fixed |
| Break-Even Rate | Minimum hourly to cover costs | Total Cost ÷ Hours |
| Max Safe Discount | Largest discount with >85% profit probability | Monte Carlo derived |

## Cost Calculation Flow

```
1. Duration (P85) → Days
2. Hours = Days × 8
3. Labor Cost = Hours × Labor Rate (EUR/h)
4. Months = Days ÷ 20
5. Fixed Cost = Months × Fixed Monthly (EUR)
6. Total Cost = Labor Cost + Fixed Cost
```

## Percentile Interpretation

| Percentile | Meaning | Use Case |
|------------|---------|----------|
| P50 | Median outcome | Aggressive target |
| P85 | 85% confidence | Commitment baseline |
| P95 | 95% confidence | Worst-case budget |

## Common Pitfalls
- Labor rate is internal cost, not billing rate
- Fixed costs scale with duration—longer projects cost more
- Break-even rate assumes 100% billable utilization

## Talk Track
> "Internal cost at P85 is [COST] EUR, comprising [LABOR] EUR in labor and [FIXED] EUR
> in fixed costs. At our market rate of [MARKET] EUR/hour, we can offer up to
> [MAX_DISCOUNT]% discount while maintaining 85% profit confidence."

## Next Steps
- **Set pricing**: Go to Pricing tab for price recommendations
- **Test scenarios**: Go to What-If tab to adjust parameters
```

### TAB-05: Pricing Analysis

```markdown
## Purpose
Determine optimal fixed-price quotes balancing profitability risk against
competitive pricing.

## What This Answers
- What should we quote for this project?
- What's the minimum viable price?
- What price gives the best risk/reward balance?
- How does price affect loss probability?

## Price Points Explained

| Price Type | Definition | Use When |
|------------|------------|----------|
| Minimum Viable | Covers P85 cost | Defensive, must-win |
| Safe Price | Max 5% loss probability | Standard projects |
| Target Price | Achieves 30% margin target | Healthy margins |
| Optimal Price | Best risk/reward balance | Competitive bids |

## How to Read the Charts

**Price vs Loss Probability**: Shows how loss risk decreases as price increases.
The green dashed line at 5% is the "safe" threshold.

**Risk-Reward Scatter**: Each point is a price. X-axis is risk (loss probability),
Y-axis is expected profit. Larger circles = higher margin percentage.

## Discount Impact

When a discount is applied from the sidebar:
- **Effective Rate** = Market Rate × (1 - Discount%)
- **Revenue** = Hours × Effective Rate
- **Margin** = Revenue - Cost

## Common Pitfalls
- "Safe" doesn't mean guaranteed—5% loss probability means 1-in-20 projects lose money
- Expected profit is average across simulations—actual will vary
- High margins attract competition; optimal price balances margin vs. win probability

## Talk Track
> "For this project, minimum viable price is [MIN] EUR (break-even). Safe price
> at 5% loss risk is [SAFE] EUR. Our target price for 30% margin is [TARGET] EUR.
> I recommend [OPTIMAL] EUR as the optimal balance of risk and reward."

## Next Steps
- **Test assumptions**: Go to What-If tab to see how parameter changes affect pricing
- **Review raw data**: Go to Data tab to explore underlying numbers
```

### TAB-06: What-If Analysis

```markdown
## Purpose
Test alternative scenarios by adjusting team, cost, and pricing parameters
without modifying the original analysis.

## What This Answers
- How does adding developers affect duration and cost?
- What if our labor rate changes?
- How sensitive is the project to pricing assumptions?
- What parameters most impact profitability?

## Adjustable Parameters

### Team Parameters
| Parameter | Effect | Range |
|-----------|--------|-------|
| Developers | Parallelism capacity | 1-20 |
| Hours/Week | Team velocity | 10-60 |
| Focus Factor | Productive time ratio | 30-100% |

### Cost Parameters
| Parameter | Effect | Range |
|-----------|--------|-------|
| Labor Rate | Cost per hour | 5-200 EUR |
| Fixed Monthly | Overhead cost | 0-10,000 EUR |

### Pricing Parameters
| Parameter | Effect | Range |
|-----------|--------|-------|
| Market Rate | Base billing rate | 10-500 EUR |
| Target Margin | Desired profit % | 10-60% |
| Max Loss Risk | Acceptable risk | 1-20% |

## How to Use

1. Adjust sliders and inputs in the left panel
2. Click "Calculate What-If"
3. Compare Original vs What-If results
4. Note the delta (change) for each metric

## Interpreting Results

**Positive cost delta**: What-if scenario costs more
**Negative cost delta**: What-if scenario costs less
**Positive discount delta**: Can offer higher discount safely

## Common Scenarios to Test

| Scenario | Parameters to Adjust |
|----------|---------------------|
| "Add more developers" | Increase Developers |
| "Team works more hours" | Increase Hours/Week |
| "Reduce overhead" | Decrease Fixed Monthly |
| "Raise billing rate" | Increase Market Rate |
| "Aggressive pricing" | Increase Max Loss Risk |

## Common Pitfalls
- More developers doesn't always mean faster—depends on parallelizable work
- What-if uses same simulation data—only recalculates costs
- Changes are temporary—refresh to restore original

## Talk Track
> "Let me show you a scenario. If we add [N] developers, duration drops to [D] days
> but cost increases to [C] EUR because we have more labor. The optimal price
> becomes [P] EUR, a [DELTA] EUR difference."

## Next Steps
- **Lock in parameters**: Update config file with preferred values
- **Explore data**: Go to Data tab to download underlying CSVs
```

### TAB-07: Data Explorer

```markdown
## Purpose
Browse and download the raw CSV data files generated during analysis
for external reporting or validation.

## What This Answers
- What raw data was generated?
- Can I export data for external analysis?
- How can I validate the calculations?

## Available Data Files

| File | Contents |
|------|----------|
| `simulation_results_*.csv` | Monte Carlo simulation outputs |
| `discount_viability.csv` | Discount tier profitability analysis |
| `03_tasks.csv` | Task definitions with PERT estimates |
| `dsm_relations_clusters.json` | Task dependencies and clusters |
| `cost_analysis.json` | Cost calculation results |
| `pricing_analysis.json` | Pricing recommendations |

## How to Use

1. Select a CSV file from the dropdown
2. Use table search to filter rows
3. Click column headers to sort
4. Click "Download" to export original file

## Data Schema Notes

**simulation_results**: One row per simulation run with duration and cost outcomes.

**discount_viability**: One row per discount tier with revenue, margin, probability metrics.

**tasks**: One row per task with ID, description, PERT estimates (O/M/P), cluster, dependencies.

## Common Pitfalls
- Large CSVs may be slow to render in browser
- JSON files contain nested structures—best viewed in JSON viewer
- Simulation results are raw samples—use percentiles, not individual rows

## Talk Track
> "All analysis is based on these data files. The simulation_results CSV contains
> [N] Monte Carlo samples. You can download any file for offline analysis or
> validation against your own models."

## Next Steps
- **Return to summary**: Go to Overview for executive view
- **Re-run analysis**: Use CLI to regenerate with different parameters
```

---

## Appendix: Data Requirements for Missing KPIs

### A.1: Feature/Story-Level Cost Attribution

**Required for**: Top 5 Features by cost, cost breakdown by feature

**Current state**: Costs calculated at project level only

**Data requirements**:
- Task-to-Feature mapping in tasks CSV
- Feature-to-Story mapping
- Aggregation logic: `feature_cost = sum(task_cost for task in feature.tasks)`

**Implementation**:
```python
# In cost_analysis.py
def calculate_feature_costs(tasks_df, cost_data):
    task_costs = tasks_df.assign(
        task_cost=lambda df: df['pert_duration'] * cost_data['hourly_rate']
    )
    return task_costs.groupby('feature_id')['task_cost'].sum()
```

### A.2: Phase Definitions and Milestones

**Required for**: Phase timeline, milestone markers

**Current state**: Phase extraction from task naming conventions (partial)

**Data requirements**:
- Explicit phase definitions in config or data file
- Phase → Task mapping
- Milestone dates (optional)

**Schema proposal**:
```json
{
  "phases": [
    {
      "id": "discovery",
      "name": "Discovery",
      "tasks": ["US-001", "US-002"],
      "milestone": "Discovery Complete"
    }
  ]
}
```

### A.3: Data Quality Score

**Required for**: Confidence indicator, data completeness warning

**Current state**: Basic validation in data_quality routes

**Data requirements**:
- Count of tasks with missing estimates
- Count of tasks with missing dependencies
- Count of features with no tasks
- Validation rules with severity weights

**Calculation**:
```python
def calculate_quality_score(validation_results):
    total_checks = len(validation_results)
    passed_checks = sum(1 for r in validation_results if r.passed)
    return (passed_checks / total_checks) * 100
```

### A.4: Critical Path Identification

**Required for**: Critical path highlighting, duration risk analysis

**Current state**: Not implemented

**Data requirements**:
- Task dependencies (available in DSM)
- Task durations (available in tasks CSV)
- Longest-path calculation

**Algorithm**:
```python
def find_critical_path(tasks, dependencies):
    # Topological sort with path tracking
    # Return sequence of tasks on longest duration path
    pass
```

---

## Implementation Priority

| Priority | Item | Effort | Impact |
|----------|------|--------|--------|
| 1 | Info icon + modal system | Low | High |
| 2 | Tab README content | Medium | High |
| 3 | Tab order reordering | Low | Medium |
| 4 | Feature-level cost attribution | High | High |
| 5 | Data quality score | Medium | Medium |
| 6 | Critical path | High | Medium |

---

*Document generated by Claude Code for DSM Viewer product analytics redesign.*
