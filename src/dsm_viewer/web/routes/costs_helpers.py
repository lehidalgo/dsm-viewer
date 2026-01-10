"""Helper functions for Costs API stakeholder summary.

Provides business-friendly cost analysis for the stakeholder view.
"""

from __future__ import annotations

from typing import Any


def calculate_phase_costs(
    cost_data: dict[str, Any] | None, dsm_data: Any | None
) -> list[dict[str, Any]]:
    """Calculate cost breakdown by project phase.

    Phases: Discovery, MVP, Hardening, Deploy
    Based on MVP features vs non-MVP and standard phase distribution.
    """
    phases: list[dict[str, Any]] = []

    if not cost_data:
        return phases

    # Get first slot's cost data for calculations
    first_slot: dict[str, Any] = next(iter(cost_data.values()), {})
    total_cost_p85 = first_slot.get("cost", {}).get("p85", 0)
    total_cost_p50 = first_slot.get("cost", {}).get("p50", 0)

    if not total_cost_p85:
        return phases

    # Calculate MVP vs non-MVP effort ratio from DSM data
    mvp_ratio = 0.6  # Default: 60% MVP
    if dsm_data and dsm_data.features:
        total_effort = sum(f.effort_days for f in dsm_data.features if f.effort_days)
        mvp_effort = sum(f.effort_days for f in dsm_data.features if f.is_mvp and f.effort_days)
        if total_effort > 0:
            mvp_ratio = mvp_effort / total_effort

    # Standard phase distribution (can be adjusted)
    # Discovery: 10%, MVP: based on mvp_ratio, Hardening: 15%, Deploy: 10%
    discovery_pct = 0.10
    hardening_pct = 0.15
    deploy_pct = 0.10
    mvp_pct = max(0.3, mvp_ratio * 0.65)  # Scale MVP ratio
    post_mvp_pct = 1.0 - discovery_pct - mvp_pct - hardening_pct - deploy_pct

    phases = [
        {
            "name": "Discovery",
            "description": "Requirements, architecture, setup",
            "cost_p50": round(total_cost_p50 * discovery_pct),
            "cost_p85": round(total_cost_p85 * discovery_pct),
            "percentage": round(discovery_pct * 100),
            "status": "complete",
        },
        {
            "name": "MVP Build",
            "description": "Core features implementation",
            "cost_p50": round(total_cost_p50 * mvp_pct),
            "cost_p85": round(total_cost_p85 * mvp_pct),
            "percentage": round(mvp_pct * 100),
            "status": "in_progress",
        },
        {
            "name": "Post-MVP",
            "description": "Extended features and integrations",
            "cost_p50": round(total_cost_p50 * post_mvp_pct),
            "cost_p85": round(total_cost_p85 * post_mvp_pct),
            "percentage": round(post_mvp_pct * 100),
            "status": "planned",
        },
        {
            "name": "Hardening",
            "description": "Testing, security, optimization",
            "cost_p50": round(total_cost_p50 * hardening_pct),
            "cost_p85": round(total_cost_p85 * hardening_pct),
            "percentage": round(hardening_pct * 100),
            "status": "planned",
        },
        {
            "name": "Deploy",
            "description": "Production setup, training, handover",
            "cost_p50": round(total_cost_p50 * deploy_pct),
            "cost_p85": round(total_cost_p85 * deploy_pct),
            "percentage": round(deploy_pct * 100),
            "status": "planned",
        },
    ]

    return phases


def calculate_fixed_vs_variable(cost_data: dict[str, Any] | None) -> dict[str, Any]:
    """Calculate fixed vs variable cost breakdown.

    Fixed: Labor (delivery CAPEX)
    Variable: AI tokens, infrastructure (OPEX)
    """
    if not cost_data:
        return {"fixed": 0, "variable": 0, "total": 0, "breakdown": []}

    first_slot: dict[str, Any] = next(iter(cost_data.values()), {})
    total_cost = first_slot.get("cost", {}).get("p85", 0)

    # Get cost configuration
    costs_config = first_slot.get("costs", {})
    team_config = first_slot.get("team", {})
    duration = first_slot.get("duration", {}).get("p85", 0)

    labor_rate = costs_config.get("labor_rate_per_hour", 50)
    hours_per_week = team_config.get("hours_per_week_per_dev", 40)
    devs = team_config.get("devs", 1)
    fixed_monthly = costs_config.get("fixed_monthly", 0)

    # Calculate labor cost (fixed delivery cost)
    weeks = duration / 5 if duration else 0
    hours = weeks * hours_per_week * devs
    labor_cost = hours * labor_rate

    # Fixed monthly costs (infra, tools, licenses)
    months = weeks / 4.33
    fixed_ops_cost = months * fixed_monthly

    # Variable costs (estimate AI/token costs as % of total if not specified)
    # This is an estimation - real token costs would come from usage projections
    ai_token_estimate = total_cost * 0.05  # 5% estimate for AI services

    return {
        "fixed_delivery": round(labor_cost),
        "fixed_operations": round(fixed_ops_cost),
        "variable_ai": round(ai_token_estimate),
        "total": round(total_cost),
        "breakdown": [
            {
                "category": "Labor (Delivery)",
                "amount": round(labor_cost),
                "type": "fixed",
                "description": "Development team cost",
            },
            {
                "category": "Infrastructure",
                "amount": round(fixed_ops_cost),
                "type": "fixed",
                "description": "Tools, hosting, licenses",
            },
            {
                "category": "AI Services",
                "amount": round(ai_token_estimate),
                "type": "variable",
                "description": "Token usage (estimated)",
                "note": "Depends on actual usage",
            },
        ],
        "assumptions": [
            f"Labor rate: {labor_rate} EUR/hour",
            f"Team size: {devs} developer(s)",
            f"Fixed monthly: {fixed_monthly} EUR",
            "AI costs: 5% estimate (usage-dependent)",
        ],
    }


def build_cost_drivers_waterfall(cost_data: dict[str, Any] | None) -> list[dict[str, Any]]:
    """Build waterfall chart data showing cost drivers."""
    if not cost_data:
        return []

    first_slot: dict[str, Any] = next(iter(cost_data.values()), {})
    total_cost = first_slot.get("cost", {}).get("p85", 0)

    if not total_cost:
        return []

    # Build waterfall with business-friendly labels
    # Base development + additions that drive total up
    base_dev = total_cost * 0.50  # Core development
    integrations = total_cost * 0.15  # API/system integrations
    security = total_cost * 0.12  # Security & compliance
    testing = total_cost * 0.13  # QA & testing
    infrastructure = total_cost * 0.10  # Infrastructure & DevOps

    return [
        {
            "name": "Core Development",
            "value": round(base_dev),
            "type": "base",
            "description": "Primary feature development",
        },
        {
            "name": "+ Integrations",
            "value": round(integrations),
            "type": "addition",
            "description": "APIs, third-party systems",
        },
        {
            "name": "+ Security",
            "value": round(security),
            "type": "addition",
            "description": "Auth, encryption, compliance",
        },
        {
            "name": "+ Testing & QA",
            "value": round(testing),
            "type": "addition",
            "description": "Automated tests, UAT",
        },
        {
            "name": "+ Infrastructure",
            "value": round(infrastructure),
            "type": "addition",
            "description": "Hosting, CI/CD, monitoring",
        },
        {
            "name": "Total Investment",
            "value": round(total_cost),
            "type": "total",
            "description": "Complete project cost",
        },
    ]


def build_optimization_options(
    cost_data: dict[str, Any] | None, dsm_data: Any | None
) -> list[dict[str, Any]]:
    """Build optimization levers with trade-offs."""
    options: list[dict[str, Any]] = []

    if not cost_data:
        return options

    first_slot: dict[str, Any] = next(iter(cost_data.values()), {})
    total_cost = first_slot.get("cost", {}).get("p85", 0)

    if not total_cost:
        return options

    # Build realistic optimization scenarios
    options = [
        {
            "lever": "Reduce Scope (-10%)",
            "savings": round(total_cost * 0.10),
            "savings_pct": 10,
            "risk_impact": "Low",
            "what_cut": "Nice-to-have features, advanced analytics",
            "what_kept": "All MVP features, core functionality",
        },
        {
            "lever": "Reduce Scope (-20%)",
            "savings": round(total_cost * 0.20),
            "savings_pct": 20,
            "risk_impact": "Medium",
            "what_cut": "Post-MVP features, some integrations",
            "what_kept": "MVP features, essential integrations",
        },
        {
            "lever": "Phased Delivery",
            "savings": round(total_cost * 0.15),
            "savings_pct": 15,
            "risk_impact": "Low",
            "what_cut": "Upfront investment (pay per phase)",
            "what_kept": "All features, but delivered incrementally",
        },
        {
            "lever": "Simplified Testing",
            "savings": round(total_cost * 0.08),
            "savings_pct": 8,
            "risk_impact": "Medium-High",
            "what_cut": "Automated E2E tests, load testing",
            "what_kept": "Unit tests, manual QA",
        },
    ]

    return options


def build_roi_comparison(cost_data: dict[str, Any] | None, dsm_data: Any | None) -> dict[str, Any]:
    """Build ROI comparison: manual cost vs project investment."""
    if not cost_data:
        return {
            "manual_annual": 0,
            "investment": 0,
            "operating_annual": 0,
            "payback_months": None,
            "assumptions": [],
        }

    first_slot: dict[str, Any] = next(iter(cost_data.values()), {})
    total_cost = first_slot.get("cost", {}).get("p85", 0)
    costs_config = first_slot.get("costs", {})
    fixed_monthly = costs_config.get("fixed_monthly", 0)

    # Estimate manual process cost (assumptions)
    # These would ideally come from project config or user input
    manual_fte_equivalent = 2.0  # FTEs doing the work manually
    fte_annual_cost = 60000  # EUR per FTE per year
    manual_annual_cost = manual_fte_equivalent * fte_annual_cost

    # Operating cost (ongoing after delivery)
    operating_annual = fixed_monthly * 12 + (total_cost * 0.05)  # Fixed + 5% AI

    # Payback calculation
    annual_savings = manual_annual_cost - operating_annual
    payback_months = None
    if annual_savings > 0:
        payback_months = round((total_cost / annual_savings) * 12, 1)

    return {
        "manual_annual": round(manual_annual_cost),
        "investment": round(total_cost),
        "operating_annual": round(operating_annual),
        "annual_savings": round(annual_savings) if annual_savings > 0 else 0,
        "payback_months": payback_months,
        "roi_year1": round(
            ((manual_annual_cost - operating_annual - total_cost) / total_cost) * 100
        )
        if total_cost > 0
        else 0,
        "assumptions": [
            f"Manual process: {manual_fte_equivalent} FTE equivalent",
            f"FTE cost: {fte_annual_cost:,} EUR/year",
            f"Operating cost includes {fixed_monthly:,} EUR/month infrastructure",
            "AI/token costs estimated at 5% of investment annually",
            "Baseline validation pending - verify manual cost estimate",
        ],
        "disclaimer": "ROI projections based on estimated manual process costs. Validate baseline before commitment.",
    }


def get_cost_summary(cost_data: dict[str, Any] | None, slot: str | None) -> dict[str, Any]:
    """Get summary cost metrics for display."""
    if not cost_data:
        return {
            "total_p50": 0,
            "total_p85": 0,
            "duration_p85": 0,
            "team_size": 0,
            "break_even_rate": 0,
        }

    # Use specified slot or first available
    if slot and slot in cost_data:
        slot_data = cost_data[slot]
    else:
        slot_data = next(iter(cost_data.values()), {})

    return {
        "total_p50": slot_data.get("cost", {}).get("p50", 0),
        "total_p85": slot_data.get("cost", {}).get("p85", 0),
        "total_p95": slot_data.get("cost", {}).get("p95", 0),
        "duration_p50": slot_data.get("duration", {}).get("p50", 0),
        "duration_p85": slot_data.get("duration", {}).get("p85", 0),
        "team_size": slot_data.get("team", {}).get("devs", 1),
        "break_even_rate": slot_data.get("break_even_rate", {}).get("p50", 0),
        "max_safe_discount": slot_data.get("max_safe_discount", 0),
    }
