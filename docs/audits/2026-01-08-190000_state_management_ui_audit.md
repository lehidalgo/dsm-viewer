# DSM Viewer State Management & UI/UX Audit
**Date**: 2026-01-08 19:00:00
**Document**: 2026-01-08-190000_state_management_ui_audit.md

---

## 1. Summary of Findings

This comprehensive audit analyzes the DSM Viewer application's state management architecture, data consistency patterns, and UI/UX design. The audit identifies critical staleness risks, proposes remediation strategies, and designs a multi-simulation comparison system.

### Key Findings

| Category | Finding | Severity |
|----------|---------|----------|
| State Management | Hybrid client-server state creates consistency gaps | P0 |
| Data Flow | What-if values lost on tab navigation (patched with 50ms hack) | P0 |
| Persistence | Page refresh loses all what-if parameters | P0 |
| UI Complexity | 14+ visible sections in Overview tab | P2 |
| Color System | 8+ different border colors with no semantic meaning | P2 |

### Recommendations Summary

1. **NOW**: Implement unified client-side state store
2. **NOW**: Replace DOM patching with skeleton + hydration pattern
3. **NEXT**: Add multi-simulation persistence and comparison
4. **LATER**: Simplify UI with progressive disclosure

---

## 2. App Navigation & State Map

### 2.1 Navigation Structure

```mermaid
flowchart TD
    subgraph Header
        PS[Project Selector]
        ES[Execution Selector]
        ONT[Open in New Tab]
    end

    subgraph Main["Main Content Area"]
        SB[Sidebar Panel]
        subgraph Tabs["Dashboard Tabs"]
            T1[Overview]
            T2[DSM]
            T3[Gantt]
            T4[Cost]
            T5[Pricing]
            T6[Data]
            T7[Guide]
        end
    end

    PS --> ES
    ES --> SB
    ES --> Tabs
    SB --> T1
    SB --> T4
    SB --> T5
```

### 2.2 Page/Tab Inventory

| ID | Page/Tab | Route | Data Dependencies |
|----|----------|-------|-------------------|
| PAGE-001 | Overview | `/htmx/dashboard/{execution}/overview` | cost_analysis.json, pricing_analysis.json, discount_viability.json |
| PAGE-002 | DSM | `/htmx/dashboard/{execution}/dsm` | dsm_relations_clusters.json, dsm_*.html files |
| PAGE-003 | Gantt | `/htmx/dashboard/{execution}/gantt` | tasks.csv |
| PAGE-004 | Cost | `/htmx/dashboard/{execution}/cost` | cost_analysis.json, discount_viability.json |
| PAGE-005 | Pricing | `/htmx/dashboard/{execution}/pricing` | pricing_analysis.json |
| PAGE-006 | Data | `/htmx/dashboard/{execution}/data` | *.csv files |
| PAGE-007 | Guide | `/htmx/dashboard/{execution}/guide` | Static content |
| PANEL-001 | Sidebar | `/htmx/dashboard/{execution}/sidebar` | cost_analysis.json |

### 2.3 State Inventory

| ID | State Entity | Storage | Scope | Subscribers |
|----|--------------|---------|-------|-------------|
| STATE-001 | `currentProject` | JS Variable | Global | Header, Execution selector |
| STATE-002 | `currentExecution` | JS Variable + URL | Global | All tabs, Sidebar |
| STATE-003 | `currentTab` | JS Variable + URL | Global | Tab navigation |
| STATE-004 | `currentSlot` | JS Variable + URL | Global | Overview, Cost, Pricing, Sidebar |
| STATE-005 | `currentDiscount` | JS Variable + URL | Global | Overview, Cost, Pricing |
| STATE-006 | `customParams` | JS Variable | Session | All tabs (via patch) |
| STATE-007 | `originalParams` | JS Variable | Session | Reset button |
| STATE-008 | `availableSlots` | JS Variable | Session | Sidebar dropdown |
| STATE-009 | `availableDiscounts` | JS Variable | Session | Sidebar dropdown |
| STATE-010 | `sidebarCollapsed` | JS Variable | Session | Sidebar toggle |

---

## 3. Parameter Change → Recalculation → UI Update Trace

### 3.1 Current Data Flow

```mermaid
sequenceDiagram
    participant User
    participant Sidebar
    participant JS as JavaScript State
    participant API as /api/whatif/calculate
    participant Tabs as Tab Content

    User->>Sidebar: Modify parameters
    User->>Sidebar: Click "Apply"
    Sidebar->>JS: collectSidebarParams()
    JS->>API: POST {team, costs, pricing}
    API->>API: calculate_cost_percentiles()
    API->>API: calculate_pricing()
    API-->>JS: {original, whatif, pricing}
    JS->>JS: customParams = response
    JS->>Tabs: updateAllCostValues()
    Note over Tabs: DOM patching via data-field selectors

    User->>JS: Switch tab
    JS->>Tabs: HTMX GET /htmx/dashboard/.../cost
    Tabs-->>JS: Server-rendered HTML (ORIGINAL values)
    JS->>JS: htmx:afterSwap event
    JS->>Tabs: updateAllCostValues() (50ms delay)
    Note over Tabs: Brief flash of stale data
```

### 3.2 API Endpoints

| Endpoint | Method | Trigger | Effect |
|----------|--------|---------|--------|
| `/api/whatif/calculate` | POST | Apply button | Recalculates costs with new params |
| `/htmx/dashboard/{execution}/{tab}` | GET | Tab click | Renders tab with original data |
| `/htmx/dashboard/{execution}/sidebar` | GET | Execution change, Reset | Reloads sidebar with original config |
| `/htmx/dashboard/{execution}/discounts` | GET | Slot change | Fetches available discount tiers |

### 3.3 Update Propagation Matrix

| Trigger | Overview | Cost | Pricing | DSM | Gantt | Data | Sidebar |
|---------|----------|------|---------|-----|-------|------|---------|
| Apply Button | Patched | Patched | Patched | N/A | N/A | N/A | Input preserved |
| Tab Switch | Re-fetched + Patched | Re-fetched + Patched | Re-fetched + Patched | Re-fetched | Re-fetched | Re-fetched | No change |
| Slot Change | Re-fetched | Re-fetched | Re-fetched | No change | No change | No change | Re-fetched |
| Discount Change | Re-fetched | Re-fetched | Re-fetched | No change | No change | No change | Input changed |
| Page Refresh | LOST | LOST | LOST | N/A | N/A | N/A | LOST |

---

## 4. Consistency Invariants Verification

### 4.1 Invariants

| ID | Invariant | Status | Evidence |
|----|-----------|--------|----------|
| INV-001 | After recalculation, all views reflect new dataset | PARTIAL | `updateAllCostValues()` patches values, but flash of stale data occurs |
| INV-002 | Navigation doesn't reintroduce cached stale values | VIOLATED | Server renders original data; JS patches after |
| INV-003 | All queries share consistent cache keys | N/A | No query cache (HTMX re-fetches every time) |
| INV-004 | Only latest response updates UI | VIOLATED | No abort controller; rapid clicks can corrupt |
| INV-005 | Errors don't show stale data as fresh | PARTIAL | Apply button shows error alert; tabs still show original |

### 4.2 Verification Code Locations

- **INV-001 implementation**: `index.html:462-529` (`updateAllCostValues()`)
- **INV-002 violation**: `index.html:627-635` (`htmx:afterSwap` handler with 50ms delay)
- **INV-004 violation**: `index.html:394-458` (`applySidebarParams()` - no AbortController)

---

## 5. Stale Data & Race Condition Risks (Prioritized)

### 5.1 Critical Risks (P0)

| ID | Risk | Root Cause | Impact | Reproduction |
|----|------|------------|--------|--------------|
| RISK-001 | Visual flash of stale values | Server renders original, JS patches after 50ms | User sees wrong values briefly | Apply params, switch tabs quickly |
| RISK-002 | Missing `data-field` = value not updated | Template missing attribute | Some values never update | Apply params, check all fields |
| RISK-003 | Page refresh loses what-if state | `customParams` in memory only | All work lost | Apply params, press F5 |

### 5.2 High Risks (P1)

| ID | Risk | Root Cause | Impact | Reproduction |
|----|------|------------|--------|--------------|
| RISK-004 | Rapid Apply causes race condition | No request cancellation | Corrupted state | Click Apply 5x quickly |
| RISK-005 | Tab switch during Apply | Fetch completes after new tab renders | Wrong tab gets patched | Apply, immediately switch tab |
| RISK-006 | Sidebar Reset refetches from server | `loadSidebar()` calls HTMX GET | Loses input values user typed | Modify inputs, click Reset |

### 5.3 Medium Risks (P2)

| ID | Risk | Root Cause | Impact | Reproduction |
|----|------|------------|--------|--------------|
| RISK-007 | URL doesn't contain what-if params | `updateUrl()` only saves slot/discount | Can't share what-if state via URL | Apply params, copy URL |
| RISK-008 | Browser back/forward breaks state | `history.replaceState` only | Confusing navigation | Navigate, use back button |
| RISK-009 | Plotly charts initialized with stale data | Charts created before patch runs | Wrong chart values | Apply params, switch to Cost tab |

### 5.4 Fix Priority Matrix

```mermaid
quadrantChart
    title Risk Prioritization
    x-axis Low Effort --> High Effort
    y-axis Low Impact --> High Impact
    quadrant-1 Do Now
    quadrant-2 Plan
    quadrant-3 Delegate
    quadrant-4 Defer
    RISK-001: [0.3, 0.9]
    RISK-002: [0.2, 0.8]
    RISK-003: [0.6, 0.9]
    RISK-004: [0.4, 0.6]
    RISK-005: [0.5, 0.5]
    RISK-006: [0.3, 0.4]
    RISK-007: [0.7, 0.5]
    RISK-008: [0.6, 0.3]
    RISK-009: [0.5, 0.4]
```

---

## 6. Minimalist UI/UX Audit (Pain Points)

### 6.1 Layout Issues

| ID | Issue | Location | Recommendation |
|----|-------|----------|----------------|
| UIR-001 | 14+ sections visible simultaneously | Overview tab | Reduce to 4 primary KPIs + expandable sections |
| UIR-002 | 4-column card grids on all sizes | Overview, Cost | Use 2-column max, stack on mobile |
| UIR-003 | Dense tables with 7+ columns | Cost, Pricing tabs | Group columns, add sticky headers |
| UIR-004 | All charts visible at once | Cost tab | Progressive disclosure with drill-down |
| UIR-005 | All sidebar sections expanded | Sidebar | Collapse non-essential by default |

### 6.2 Color System Issues

| ID | Issue | Current State | Recommendation |
|----|-------|---------------|----------------|
| UIR-006 | 8+ different card border colors | Random semantic assignment | Limit to 3: primary, success, warning |
| UIR-007 | Tab icons all different colors | 7 different icon colors | Single muted color for all |
| UIR-008 | Status colors inconsistent | Green/yellow/red used differently | Codify: green=safe, amber=caution, red=risk |
| UIR-009 | Gradient backgrounds in sidebar header | Blue gradient | Solid white for minimalism |

### 6.3 Typography Issues

| ID | Issue | Current State | Recommendation |
|----|-------|---------------|----------------|
| UIR-010 | Low hierarchy between labels and values | Similar font weights | Bold values, light labels |
| UIR-011 | Card titles compete with section headers | Same visual weight | Larger section headers |
| UIR-012 | Dense small text in tables | 12px uniformly | 14px for data, 12px for headers |

### 6.4 Information Architecture Issues

| ID | Issue | Current State | Recommendation |
|----|-------|---------------|----------------|
| UIR-013 | No primary focus area | Everything equal weight | Hero KPI area at top |
| UIR-014 | Quick Actions buried at bottom | Scroll required | Move to sidebar or tab bar |
| UIR-015 | No visual indication of what-if mode | Only sidebar border change | Persistent banner + badge |

---

## 7. Proposed Minimalist Information Architecture & Layout System

### 7.1 Proposed Navigation Structure

```mermaid
flowchart TD
    subgraph Header["Simplified Header"]
        ProjectExec[Project / Execution Selector]
        SimBadge[Simulation Badge]
        Actions[Quick Actions Menu]
    end

    subgraph Main["Main Layout"]
        subgraph Left["Left Panel (Collapsible)"]
            Params[Parameters]
            Sims[Saved Simulations]
        end
        subgraph Center["Center Content"]
            Hero[Hero KPIs]
            Content[Tab Content]
        end
    end

    Header --> Main
```

### 7.2 Proposed Tab Structure

**Combine and simplify to 4 core views:**

| New Tab | Original Tabs Merged | Focus |
|---------|---------------------|-------|
| **Overview** | Overview + Quick Actions | 4 hero KPIs + status indicators |
| **Analysis** | Cost + Pricing | All cost/pricing in single view with sub-tabs |
| **Structure** | DSM + Gantt | Project structure and timeline |
| **Data** | Data + Guide | Raw data access and methodology |

### 7.3 Design System Proposal

#### Color Palette

```css
/* Semantic Colors - Use Sparingly */
--color-primary: #3B82F6;     /* Primary actions, links */
--color-success: #10B981;     /* Positive values, safe status */
--color-warning: #F59E0B;     /* Caution, medium risk */
--color-danger: #EF4444;      /* Negative values, high risk */

/* Neutral Palette - Primary UI */
--color-text-primary: #111827;
--color-text-secondary: #6B7280;
--color-text-muted: #9CA3AF;
--color-border: #E5E7EB;
--color-bg-subtle: #F9FAFB;
```

#### Spacing Scale

```css
--space-xs: 4px;
--space-sm: 8px;
--space-md: 16px;
--space-lg: 24px;
--space-xl: 32px;
--space-2xl: 48px;
```

#### Card Hierarchy

```mermaid
flowchart LR
    subgraph Level1["Level 1: Hero Cards"]
        direction TB
        H1[Large text]
        H2[Single KPI]
        H3[No border colors]
    end

    subgraph Level2["Level 2: Data Cards"]
        direction TB
        D1[Medium text]
        D2[Related metrics]
        D3[Subtle border]
    end

    subgraph Level3["Level 3: Detail Cards"]
        direction TB
        DD1[Small text]
        DD2[Breakdown data]
        DD3[Expandable]
    end

    Level1 --> Level2 --> Level3
```

### 7.4 Layout Rules

1. **Max content width**: 1200px centered
2. **Card grid**: 2 columns max (4 on wide screens)
3. **Section spacing**: `--space-2xl` between major sections
4. **Table density**: Toggle for comfortable/compact modes
5. **Charts**: Max 1 visible per section, others behind tabs

---

## 8. Remediation Architecture (Single Source of Truth + Invalidation)

### 8.1 Target Architecture

```mermaid
flowchart TD
    subgraph Client["Client State Store"]
        Store[AppState Store]
        Store --> Original[Original Data]
        Store --> WhatIf[What-If Data]
        Store --> UI[UI State]
        Store --> Sims[Simulations]
    end

    subgraph Server["Server Data"]
        JSON[cost_analysis.json]
        API[/api/whatif/calculate]
    end

    subgraph Views["UI Components"]
        Overview[Overview Tab]
        Cost[Cost Tab]
        Pricing[Pricing Tab]
    end

    JSON -->|Initial Load| Original
    API -->|Recalculation| WhatIf
    Store -->|Subscribe| Overview
    Store -->|Subscribe| Cost
    Store -->|Subscribe| Pricing
```

### 8.2 State Store Implementation

```javascript
// Proposed AppState class (vanilla JS, no framework needed)
class AppState {
  constructor() {
    this._state = {
      // Selection
      project: null,
      execution: null,
      slot: null,
      discount: 0,

      // Data
      originalData: null,    // From server JSON
      whatIfData: null,      // From what-if calculation
      activeData: 'original', // 'original' | 'whatif'

      // Simulations
      simulations: [],       // Saved simulations
      activeSimulation: null,

      // UI
      activeTab: 'overview',
      sidebarCollapsed: false,
      isCalculating: false,
    };
    this._listeners = new Set();
  }

  get data() {
    return this._state.activeData === 'whatif'
      ? this._state.whatIfData
      : this._state.originalData;
  }

  subscribe(listener) {
    this._listeners.add(listener);
    return () => this._listeners.delete(listener);
  }

  _notify() {
    this._listeners.forEach(fn => fn(this._state));
  }

  // Actions
  setOriginalData(data) {
    this._state.originalData = data;
    this._state.activeData = 'original';
    this._notify();
  }

  applyWhatIf(result) {
    this._state.whatIfData = result;
    this._state.activeData = 'whatif';
    this._notify();
  }

  resetToOriginal() {
    this._state.whatIfData = null;
    this._state.activeData = 'original';
    this._notify();
  }
}

const appState = new AppState();
```

### 8.3 View Hydration Pattern

```javascript
// Instead of patching after HTMX swap, hydrate skeleton
document.body.addEventListener('htmx:afterSwap', (event) => {
  if (event.detail.target.id === 'tab-content') {
    hydrateTabContent(appState.data);
  }
});

function hydrateTabContent(data) {
  // Remove skeleton states
  document.querySelectorAll('[data-skeleton]').forEach(el => {
    el.classList.remove('animate-pulse', 'bg-gray-200');
  });

  // Populate all data fields from store
  Object.entries(data).forEach(([key, value]) => {
    document.querySelectorAll(`[data-field="${key}"]`).forEach(el => {
      el.textContent = formatValue(value, el.dataset.format);
    });
  });

  // Re-initialize charts with current data
  if (typeof initChartsFromStore === 'function') {
    initChartsFromStore(data);
  }
}
```

### 8.4 Invalidation Rules

| Trigger | Invalidation Action |
|---------|---------------------|
| Execution change | Clear all state, fetch original data |
| Slot change | Fetch new original data, clear what-if |
| Discount change | Update derived calculations only |
| Apply button | Store what-if result, switch to what-if mode |
| Reset button | Switch to original mode |
| Load simulation | Apply simulation's what-if data |

### 8.5 Migration Checklist

1. **Phase 1: State Store (NOW)**
   - [ ] Create `AppState` class
   - [ ] Migrate global variables to store
   - [ ] Add store subscription to all tabs

2. **Phase 2: Skeleton Pattern (NOW)**
   - [ ] Add `data-skeleton` attributes to all numeric displays
   - [ ] Add `data-field` attributes to ALL dynamic values
   - [ ] Replace `updateAllCostValues()` with `hydrateTabContent()`
   - [ ] Remove 50ms timeout hack

3. **Phase 3: Request Management (NOW)**
   - [ ] Add AbortController to what-if fetch
   - [ ] Add loading state indicator
   - [ ] Cancel pending requests on navigation

4. **Phase 4: Simulations (NEXT)**
   - [ ] Implement localStorage persistence
   - [ ] Add simulation list UI
   - [ ] Add comparison view

---

## 9. Multi-Simulation & Comparison Design

### 9.1 Simulation Data Model

```typescript
interface Simulation {
  // Identity
  id: string;                    // UUID v4
  label: string;                 // User-defined name
  createdAt: string;             // ISO 8601

  // Source
  executionPath: string;
  slotConfig: string;

  // Parameters
  params: {
    team: {
      devs: number;
      hoursPerWeekPerDev: number;
      focusFactor: number;
    };
    costs: {
      laborRatePerHour: number;
      fixedMonthly: number;
    };
    pricing: {
      marketRate: number;
      targetMargin: number;
      maxLossRisk: number;
    };
  };

  // Results
  results: {
    durationP85: number;
    costP85: number;
    breakEvenRate: number;
    maxSafeDiscount: number;
    pricing: {
      minimum: number;
      safe: number;
      target: number;
      optimal: number;
    };
  };

  // Metadata
  notes?: string;
  tags?: string[];
  isPinned?: boolean;
}
```

### 9.2 Comparison Features

| ID | Feature | Description |
|----|---------|-------------|
| COMP-001 | Side-by-side KPIs | 2-4 simulations compared in columns |
| COMP-002 | Delta indicators | Show +/- change from baseline |
| COMP-003 | Parameter diff | Highlight which params differ |
| COMP-004 | Chart overlay | Multiple simulations on same chart |
| COMP-005 | Export comparison | PDF/JSON report generation |

### 9.3 Comparison View Wireframe

```
+------------------------------------------+
| Compare Simulations              [Export] |
+------------------------------------------+
| Baseline: "Original"  vs  "Conservative"  |
|                       vs  "Aggressive"    |
+------------------------------------------+
|          | Original | Conservative | Agg. |
|----------|----------|--------------|------|
| Duration | 120 days | 150 days (+25%) | 90 |
| Cost P85 | 50,000   | 62,500 (+25%)   | 40k|
| Break-even| 52/hr   | 48/hr (-8%)     | 60 |
+------------------------------------------+
| Parameter Differences:                    |
| - devs: 3 vs 2 vs 5                       |
| - focus: 0.65 vs 0.5 vs 0.8               |
+------------------------------------------+
```

### 9.4 UX Flows

```mermaid
stateDiagram-v2
    [*] --> Exploring: Load execution
    Exploring --> Modified: Adjust params
    Modified --> Saved: Save simulation
    Saved --> Exploring: Load different sim
    Saved --> Comparing: Add to comparison
    Comparing --> Exploring: Exit comparison
    Modified --> Exploring: Reset
```

---

## 10. Testing & Regression Prevention

### 10.1 Test Matrix

| ID | Test Case | Type | Priority |
|----|-----------|------|----------|
| T-001 | What-if values persist across all tabs | E2E | P0 |
| T-002 | No flash of stale values on tab switch | Visual | P0 |
| T-003 | Page refresh restores URL state (slot/discount) | E2E | P1 |
| T-004 | Rapid Apply clicks don't corrupt state | Integration | P1 |
| T-005 | Simulation save/load roundtrip | Unit | P1 |
| T-006 | Comparison deltas calculate correctly | Unit | P1 |
| T-007 | All numeric fields have data-field attribute | Lint | P0 |
| T-008 | Charts use store data, not inline JSON | Unit | P1 |

### 10.2 E2E Test Example (Playwright)

```python
# test_state_consistency.py
import pytest
from playwright.sync_api import Page

def test_whatif_persists_across_tabs(page: Page):
    """RISK-001: Values must not flash stale data on tab switch."""
    page.goto("/")

    # Select project and execution
    page.select_option("#project-select", "test-project")
    page.wait_for_selector("#execution-select:not([disabled])")
    page.select_option("#execution-select", index=1)

    # Wait for sidebar to load
    page.wait_for_selector("#param-labor")

    # Modify parameter
    page.fill("#param-labor", "20.00")

    # Apply changes
    page.click('button:has-text("Apply")')
    page.wait_for_selector('button:has-text("Apply"):not([disabled])')

    # Get value from Overview
    overview_cost = page.text_content('[data-field="internal-cost"]')

    # Switch to Cost tab
    page.click('[data-tab="cost"]')
    page.wait_for_selector('#cost-breakdown-chart')

    # Verify value matches (no stale data)
    cost_tab_value = page.text_content('[data-field="total-cost"]')

    # Both should reflect the recalculated value
    assert overview_cost == cost_tab_value, "Values should be consistent across tabs"
```

### 10.3 Template Lint Rule

```python
# lint_data_fields.py
"""Ensure all numeric displays have data-field attributes."""
import re
from pathlib import Path

NUMERIC_PATTERNS = [
    r'\{\{\s*"[%,.0-9f]+".*format\((.*?)\)\s*\}\}',  # Jinja format filters
    r'\{\{.*\|\s*default\(\d+\).*\}\}',               # Default numeric
]

def check_data_field(template_path: Path) -> list[str]:
    """Return list of missing data-field warnings."""
    content = template_path.read_text()
    warnings = []

    for pattern in NUMERIC_PATTERNS:
        for match in re.finditer(pattern, content):
            # Check if parent element has data-field
            start = max(0, match.start() - 200)
            context = content[start:match.end()]

            if 'data-field=' not in context:
                line_num = content[:match.start()].count('\n') + 1
                warnings.append(f"{template_path}:{line_num} - Numeric value without data-field")

    return warnings
```

### 10.4 Visual Regression

```yaml
# .github/workflows/visual-regression.yml
name: Visual Regression Tests
on: [pull_request]

jobs:
  visual-test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - name: Install deps
        run: uv sync
      - name: Start server
        run: uv run dsm-viewer serve --port 8000 &
      - name: Run Percy snapshots
        env:
          PERCY_TOKEN: ${{ secrets.PERCY_TOKEN }}
        run: |
          npx @percy/cli snapshot ./tests/visual/
```

---

## 11. Implementation Roadmap (Now/Next/Later)

### NOW (Week 1-2)

| Task | Priority | Effort | Files Affected |
|------|----------|--------|----------------|
| Create AppState store class | P0 | 1 day | New: `static/js/store.js` |
| Migrate global variables to store | P0 | 1 day | `index.html` |
| Add data-field to all dynamic values | P0 | 2 days | All `partials/*.html` |
| Replace DOM patching with hydration | P0 | 2 days | `index.html` |
| Add AbortController to fetch | P1 | 0.5 day | `index.html` |
| Add loading/calculating states | P1 | 0.5 day | `sidebar.html`, `index.html` |

### NEXT (Week 3-4)

| Task | Priority | Effort | Files Affected |
|------|----------|--------|----------------|
| Implement simulation save | P1 | 2 days | `store.js`, `sidebar.html` |
| Add simulation list panel | P1 | 2 days | New: `partials/simulations.html` |
| Implement load simulation | P1 | 1 day | `store.js`, `index.html` |
| Add comparison view | P1 | 3 days | New: `partials/compare.html` |
| Add E2E tests for state consistency | P1 | 2 days | New: `tests/e2e/` |

### LATER (Week 5+)

| Task | Priority | Effort | Files Affected |
|------|----------|--------|----------------|
| Redesign Overview to 4 hero KPIs | P2 | 2 days | `overview.html` |
| Consolidate Cost + Pricing tabs | P2 | 3 days | Multiple partials |
| Implement design system tokens | P2 | 2 days | `static/styles.css`, templates |
| Add visual regression tests | P2 | 2 days | New: `tests/visual/` |
| Server-side simulation persistence | P3 | 3 days | New API routes |

---

## Appendix A: File/Component References

### Templates

| File | Purpose | Lines |
|------|---------|-------|
| `templates/index.html` | Main SPA shell + JS state | 668 |
| `templates/base.html` | HTML base, HTMX/Tailwind setup | 46 |
| `templates/partials/overview.html` | Overview tab content | 397 |
| `templates/partials/cost_analysis.html` | Cost tab content | 504 |
| `templates/partials/pricing_analysis.html` | Pricing tab content | 301 |
| `templates/partials/sidebar.html` | Parameter panel | 213 |

### Routes

| File | Purpose | Lines |
|------|---------|-------|
| `routes/dashboard.py` | Dashboard HTMX routes | 598 |
| `routes/whatif.py` | What-if calculation API | 276 |
| `routes/utils.py` | Shared route utilities | ~100 |

### Core Logic

| File | Purpose |
|------|---------|
| `calculations.py` | Shared cost/pricing calculations |
| `services.py` | File discovery services |
| `schemas/whatif.py` | What-if API schemas |

---

## Appendix B: Research-Informed Dashboard Patterns

### Sources

1. **Few, S. (2013). *Information Dashboard Design***
   - Principle: "Reduce cognitive load through progressive disclosure"
   - Application: Collapse non-essential sections by default

2. **Tufte, E. (2001). *The Visual Display of Quantitative Information***
   - Principle: "Maximize data-ink ratio"
   - Application: Remove decorative borders, reduce color variety

3. **Nielsen Norman Group: Dashboard Usability**
   - Source: https://www.nngroup.com/articles/dashboard-design/
   - Principle: "Show the most important metrics prominently at the top"
   - Application: Hero KPI area with 4 primary metrics

4. **Gestalt Principles in UI Design**
   - Principle: "Proximity and similarity for grouping"
   - Application: Group related cards visually, consistent card styling

### Patterns Applied

| Pattern | Application in DSM Viewer |
|---------|---------------------------|
| **Inverted Pyramid** | Hero KPIs → Summary → Details |
| **Card-Based Layout** | Consistent card component with 3 hierarchy levels |
| **Drill-Down Navigation** | Summary tables with row expansion |
| **Contextual Actions** | Actions appear on hover/focus |
| **Skeleton Loading** | Show structure while data loads |
| **State Indicators** | Clear visual for "modified" state |

---

*End of Audit Report*
