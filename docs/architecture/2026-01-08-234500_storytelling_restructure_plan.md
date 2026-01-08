# Storytelling Restructure Plan
**Date**: 2026-01-08 23:45:00
**Document**: 2026-01-08-234500_storytelling_restructure_plan.md

## Executive Summary

This document defines the comprehensive restructure of DSM Viewer to transform it from a data display tool into a stakeholder presentation system. Every tab will tell a coherent story, and the tab-to-tab progression will create a narrative arc that answers stakeholder questions in logical order.

---

## The Stakeholder Journey

When presenting a project to stakeholders, they naturally ask these questions in order:

```mermaid
flowchart LR
    Q1[What is this?] --> Q2[How big?]
    Q2 --> Q3[How structured?]
    Q3 --> Q4[When done?]
    Q4 --> Q5[What cost?]
    Q5 --> Q6[What charge?]
    Q6 --> Q7[What if?]
```

| Question | Tab | Answer |
|----------|-----|--------|
| What is this project? | Overview | Identity, scope, key metrics |
| How is the work structured? | Structure | Dependencies, clusters, execution order |
| When will it be done? | Timeline | Schedule, phases, milestones |
| What will it cost us? | Costs | Internal cost analysis, drivers |
| What should we charge? | Pricing | Price points, margins, viability |
| What if things change? | Scenarios | Sensitivity analysis |

---

## Tab Structure (NEW)

### Tab Order and Naming

| # | Current | New Name | Route | Purpose |
|---|---------|----------|-------|---------|
| 1 | Overview | Overview | `/overview` | Executive summary |
| 2 | DSM | Structure | `/structure` | Dependencies & execution order |
| 3 | Gantt | Timeline | `/timeline` | Schedule visualization |
| 4 | Cost | Costs | `/costs` | Internal cost breakdown |
| 5 | Pricing | Pricing | `/pricing` | Price recommendations |
| 6 | What-If | Scenarios | `/scenarios` | Parameter exploration |
| - | Guide | ~~REMOVED~~ | - | Content moved to modals |
| - | Data | ~~REMOVED~~ | - | Utility, not part of story |

### Changes Required

1. **Remove Guide tab** - All content redistributed to tab-specific info modals
2. **Remove Data tab** - Optional utility, breaks narrative flow
3. **Rename DSM → Structure** - Business-friendly terminology
4. **Rename Gantt → Timeline** - Clearer purpose
5. **Rename What-If → Scenarios** - More professional

---

## Within-Tab Story Structure

Each tab follows a consistent top-to-bottom narrative:

```
┌─────────────────────────────────────────┐
│ HEADER                                  │
│ Tab title + context (slot, discount)    │
├─────────────────────────────────────────┤
│ HERO METRICS (3-4 cards)                │
│ The key numbers that answer "bottom     │
│ line for this aspect?"                  │
├─────────────────────────────────────────┤
│ PRIMARY VISUALIZATION                   │
│ The main visual (matrix, chart, etc.)   │
├─────────────────────────────────────────┤
│ SUPPORTING DETAILS                      │
│ Breakdowns, secondary charts, tables    │
├─────────────────────────────────────────┤
│ INSIGHTS/ALERTS                         │
│ Key findings, warnings, recommendations │
├─────────────────────────────────────────┤
│ NEXT TAB TRANSITION                     │
│ Link to next tab with context           │
└─────────────────────────────────────────┘
```

---

## Tab-by-Tab Specifications

### Tab 1: Overview (Executive Summary)

**Story**: "Here's what we're building and the key numbers you need to know"

**Hero Metrics** (4 cards):
1. Duration (P85) - days
2. Cost (P85) - EUR
3. Margin - EUR at selected discount
4. Profit Probability - %

**Primary Visualization**: Scope funnel (Personas → Features → Stories → Tasks)

**Supporting Details**:
- Sub-projects breakdown
- DSM analysis summary (preview)
- Validation status

**Transition**: "Now let's look at how the work is structured → Structure tab"

---

### Tab 2: Structure (Dependencies)

**Story**: "We analyzed all task dependencies to find the optimal execution order"

**Hero Metrics** (4 cards):
1. Total Tasks
2. Dependencies
3. Clusters
4. Feedback Loops (risk indicator)

**Primary Visualization**: DSM matrix (interactive, multiple views)

**Supporting Details**:
- Execution sequence list
- Cluster breakdown
- Tearing algorithm results

**Transition**: "With the optimized order, here's when tasks will happen → Timeline tab"

---

### Tab 3: Timeline (Schedule)

**Story**: "Based on the structure, here's the project schedule"

**Hero Metrics** (4 cards):
1. Start Date (or Day 0)
2. End Date (P85)
3. Total Duration
4. Parallel Tasks (capacity utilization)

**Primary Visualization**: Gantt chart

**Supporting Details**:
- Phase breakdown
- Critical path highlighting
- Task duration distribution

**Transition**: "Given this timeline, here's what it will cost → Costs tab"

---

### Tab 4: Costs (Internal Cost Analysis)

**Story**: "Monte Carlo simulation of internal delivery costs"

**Hero Metrics** (4 cards):
1. Cost P50 (expected)
2. Cost P85 (commitment)
3. Cost P95 (worst case)
4. Max Safe Discount

**Primary Visualization**: Cost distribution chart

**Supporting Details**:
- Cost breakdown (labor vs fixed)
- Discount viability table
- Break-even analysis chart

**Transition**: "Knowing our costs, here are pricing options → Pricing tab"

---

### Tab 5: Pricing (Fixed-Price Recommendations)

**Story**: "Based on costs, here are the pricing options that ensure profitability"

**Hero Metrics** (4 cards):
1. Minimum Viable (break-even)
2. Safe Price (5% loss risk)
3. Target Price (30% margin)
4. Optimal Price (best balance)

**Primary Visualization**: Price vs Loss Probability chart

**Supporting Details**:
- Price tier comparison
- Margin analysis at each tier
- Discount sensitivity

**Transition**: "Want to explore different scenarios? → Scenarios tab"

---

### Tab 6: Scenarios (What-If Analysis)

**Story**: "Explore how changes in parameters affect the project"

**Hero Metrics**: Dynamic comparison (Original vs What-If)

**Primary Visualization**: Parameter adjustment interface with live comparison

**Supporting Details**:
- Delta indicators for each change
- Impact summary
- Recommendation based on changes

**No transition**: End of narrative arc

---

## Info Modal Content (Per Tab)

Each tab's info modal must contain:

1. **What This Tab Shows** - One paragraph summary
2. **Questions This Answers** - Bullet list of stakeholder questions
3. **Key Metrics Explained** - Table with metric definitions
4. **How to Read the Visuals** - Guide to interpreting charts/matrices
5. **What to Look For** - Key indicators of health/risk
6. **Talk Track** - Example stakeholder presentation script
7. **How This Fits the Story** - Connection to other tabs

Content sources:
- Existing tab-info.js content (expand)
- Guide tab content (redistribute)
- New storytelling context

---

## Implementation Plan

### Phase 1: Navigation Update
- [ ] Update `dashboard_nav.html` with new tab names and order
- [ ] Remove Guide tab button
- [ ] Remove Data tab button
- [ ] Update route names in navigation hrefs

### Phase 2: Route Updates
- [ ] Rename `/dsm` → `/structure` in `dashboard.py`
- [ ] Rename `/gantt` → `/timeline`
- [ ] Rename `/whatif` → `/scenarios`
- [ ] Remove `/guide` route
- [ ] Remove `/data` route
- [ ] Update all template references

### Phase 3: Template Restructure
- [ ] Update `overview.html` - add transition section
- [ ] Update `dsm_analysis.html` → rename to `structure.html`
- [ ] Update `gantt.html` → rename to `timeline.html`
- [ ] Update `cost_analysis.html` → rename to `costs.html`
- [ ] Update `pricing_analysis.html` - add transition section
- [ ] Update `whatif_form.html` → rename to `scenarios.html`

### Phase 4: Info Modal Expansion
- [ ] Expand `tab-info.js` with comprehensive content
- [ ] Include all Guide content distributed appropriately
- [ ] Add "How This Fits the Story" section to each
- [ ] Add "Talk Track" with example presentation script

### Phase 5: Testing
- [ ] Verify all routes work
- [ ] Verify info modals display correctly
- [ ] Walk through full presentation flow
- [ ] Run test suite

---

## Tab-to-Tab Narrative Script

**Opening (Overview)**:
"Let me walk you through the UAE Regulatory Citation Agent project analysis. This is a 49-day project with €5,667 internal cost. At 0% discount, we project €20,510 margin with 100% profit confidence. The project breaks down into 5 personas, 20 features, 29 stories, and 119 tasks across 3 sub-projects."

**Structure**:
"Looking at how the work fits together, we have 119 tasks with 99 dependencies. The DSM analysis identified 8 clusters of related work. We detected 3 feedback loops that represent iteration risk. The torn matrix shows the optimized execution sequence."

**Timeline**:
"Based on that structure, here's when tasks will happen. With 7 developers in parallel, the project completes in 49 days. The Gantt chart shows the critical path and where work can happen simultaneously."

**Costs**:
"Running 10,000 Monte Carlo simulations, we estimate €5,667 internal cost at P85 confidence. This breaks down into labor costs and fixed overhead. The cost distribution shows the range of possible outcomes."

**Pricing**:
"Given those costs, here are our pricing options. Minimum viable is €X (break-even). Safe price at 5% loss risk is €Y. I recommend €Z as the optimal balance of risk and competitive pricing."

**Scenarios**:
"If you'd like to explore alternatives - what if we add another developer? What if the hourly rate changes? This tab lets us test different scenarios and see their impact immediately."

---

## File Changes Summary

| File | Action |
|------|--------|
| `dashboard_nav.html` | Modify - new names, remove tabs |
| `dashboard.py` | Modify - rename routes |
| `dsm_analysis.html` | Rename to `structure.html` |
| `gantt.html` | Rename to `timeline.html` |
| `cost_analysis.html` | Rename to `costs.html` |
| `whatif_form.html` | Rename to `scenarios.html` |
| `guide.html` | Delete |
| `data_explorer.html` | Delete |
| `tab-info.js` | Modify - comprehensive content |
| `overview.html` | Modify - add transitions |
| `pricing_analysis.html` | Modify - add transitions |

---

## Success Criteria

1. **Tab-by-tab presentation**: A stakeholder can be walked through tabs 1→6 with a coherent narrative
2. **Within-tab story**: Each tab tells a complete story from top to bottom
3. **Info modals complete**: Each tab's info modal contains comprehensive explanations
4. **No Guide tab**: All methodology content lives in tab-specific modals
5. **Tests pass**: All existing tests continue to pass
6. **Consistent naming**: Tab names are business-friendly throughout
