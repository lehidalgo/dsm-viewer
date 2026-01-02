"""What-If analysis API routes for DSM Planning dashboard.

Provides server-side recalculation of costs and pricing with adjusted parameters.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import numpy as np
from fastapi import APIRouter, HTTPException

from ..schemas.whatif import (
    ComparisonMetrics,
    CostSummary,
    PricingSummary,
    WhatIfRequest,
    WhatIfResponse,
)

router = APIRouter(prefix="/api/whatif", tags=["whatif"])

# Will be set by app factory
_output_dir: Path | None = None


def configure(output_dir: Path) -> None:
    """Configure the what-if router with dependencies."""
    global _output_dir
    _output_dir = output_dir


def _load_simulation_results(
    execution_path: Path, slot_config: str | None = None
) -> dict[str, Any] | None:
    """Load simulation results from an execution directory.

    Args:
        execution_path: Path to the execution directory
        slot_config: Optional slot number to load slot-specific results
    """
    if _output_dir is None:
        return None

    base_path = _output_dir.parent / execution_path
    if not base_path.exists():
        base_path = _output_dir / execution_path

    if not base_path.exists():
        return None

    # Look for slot-specific simulation file first
    sim_file = None
    if slot_config:
        slot_file = base_path / f"simulation_results_{slot_config}.csv"
        if slot_file.exists():
            sim_file = slot_file

    # Fall back to generic simulation_results.csv
    if sim_file is None:
        sim_file = base_path / "simulation_results.csv"
        if not sim_file.exists():
            # Try finding it with a pattern
            matches = list(base_path.glob("*simulation*.csv"))
            if matches:
                sim_file = matches[0]
            else:
                return None

    # Load CSV and return as dict
    import pandas as pd

    df = pd.read_csv(sim_file)
    return {"path": str(sim_file), "data": df}


def _load_cost_analysis(execution_path: Path) -> dict[str, Any] | None:
    """Load existing cost analysis from an execution directory."""
    if _output_dir is None:
        return None

    base_path = _output_dir.parent / execution_path
    if not base_path.exists():
        base_path = _output_dir / execution_path

    cost_file = base_path / "cost_analysis.json"
    if not cost_file.exists():
        return None

    return json.loads(cost_file.read_text(encoding="utf-8"))


def _calculate_costs_from_durations(
    durations: np.ndarray,
    team_params: dict[str, Any],
    cost_params: dict[str, Any],
) -> dict[str, Any]:
    """Calculate costs from duration distribution.

    Simplified version of costing.calculate_costs for the what-if API.
    """
    devs = team_params["devs"]
    hours_per_week = team_params["hours_per_week_per_dev"]
    focus_factor = team_params["focus_factor"]
    labor_rate = cost_params["labor_rate_per_hour"]
    fixed_monthly = cost_params["fixed_monthly"]

    # Calculate costs for each simulation
    # Duration is in days, convert to weeks and months
    weeks = durations / 5  # 5 working days per week
    months = durations / 20  # 20 working days per month

    # Labor cost: team hours * rate, adjusted by focus factor
    # Total effective hours = devs * hours_per_week * weeks * focus_factor
    effective_hours = devs * hours_per_week * weeks * focus_factor
    labor_costs = effective_hours * labor_rate

    # Fixed costs: months * fixed_monthly
    fixed_costs = months * fixed_monthly

    # Total costs
    total_costs = labor_costs + fixed_costs

    # Calculate percentiles
    cost_percentiles = {
        "p50": float(np.percentile(total_costs, 50)),
        "p85": float(np.percentile(total_costs, 85)),
        "p95": float(np.percentile(total_costs, 95)),
    }

    duration_percentiles = {
        "p50": float(np.percentile(durations, 50)),
        "p85": float(np.percentile(durations, 85)),
        "p95": float(np.percentile(durations, 95)),
    }

    # Break-even rate calculation
    # rate = cost / (hours * (1 - margin))
    hours_p50 = duration_percentiles["p50"] * 8
    hours_p85 = duration_percentiles["p85"] * 8

    break_even_p50 = cost_percentiles["p50"] / hours_p50 if hours_p50 > 0 else 0
    break_even_p85 = cost_percentiles["p85"] / hours_p85 if hours_p85 > 0 else 0

    # Max safe discount
    margin = (cost_percentiles["p85"] - cost_percentiles["p50"]) / cost_percentiles["p85"]
    max_safe_discount = max(0, min(100, margin * 100))

    return {
        "duration": duration_percentiles,
        "cost": cost_percentiles,
        "break_even_rate": {"p50": break_even_p50, "p85": break_even_p85},
        "max_safe_discount": max_safe_discount,
    }


def _calculate_pricing(
    cost_p85: float,
    duration_p85: float,
    pricing_params: dict[str, Any],
) -> dict[str, float]:
    """Calculate pricing recommendations.

    Simplified version of pricing.recommend_prices for the what-if API.
    """
    market_rate = pricing_params["market_rate"]
    target_margin = pricing_params["target_margin"]
    max_loss_risk = pricing_params["max_loss_risk"]

    # Estimated hours at P85
    hours_p85 = duration_p85 * 8

    # Minimum viable: just cover P85 cost
    minimum_viable = cost_p85

    # Safe price: P85 cost + buffer for risk
    risk_buffer = 1.0 + max_loss_risk
    safe_price = cost_p85 * risk_buffer

    # Target price: cost / (1 - margin)
    target_price = cost_p85 / (1 - target_margin) if target_margin < 1 else cost_p85 * 2

    # Optimal price: balance between market rate and target
    market_based = hours_p85 * market_rate
    optimal_price = (target_price + market_based) / 2

    return {
        "minimum_viable": minimum_viable,
        "safe_price": safe_price,
        "target_price": target_price,
        "optimal_price": optimal_price,
    }


@router.post("/calculate", response_model=WhatIfResponse)
async def calculate_whatif(request: WhatIfRequest) -> WhatIfResponse:
    """Calculate what-if scenario with adjusted parameters.

    Takes the original simulation results and recalculates costs
    and pricing with the provided parameter adjustments.
    """
    execution_path = Path(request.execution_path)

    # Load original cost analysis
    original_cost = _load_cost_analysis(execution_path)
    if not original_cost:
        raise HTTPException(
            status_code=404,
            detail="No cost analysis found for this execution",
        )

    # Get the slot config to use
    slot_config = request.slot_config
    if not slot_config or slot_config not in original_cost:
        slot_config = next(iter(original_cost.keys()))

    original_slot = original_cost[slot_config]

    # Build original summary
    original_summary = CostSummary(
        duration_p50=original_slot.get("duration", {}).get("p50", 0),
        duration_p85=original_slot.get("duration", {}).get("p85", 0),
        duration_p95=original_slot.get("duration", {}).get("p95", 0),
        cost_p50=original_slot.get("cost", {}).get("p50", 0),
        cost_p85=original_slot.get("cost", {}).get("p85", 0),
        cost_p95=original_slot.get("cost", {}).get("p95", 0),
        break_even_rate_p50=original_slot.get("break_even_rate", {}).get("p50", 0),
        break_even_rate_p85=original_slot.get("break_even_rate", {}).get("p85", 0),
        max_safe_discount=original_slot.get("max_safe_discount", 0),
    )

    # Load simulation results for recalculation (use slot-specific file)
    sim_results = _load_simulation_results(execution_path, slot_config)

    if sim_results and "data" in sim_results:
        df = sim_results["data"]
        # Use duration column
        duration_col = "duration" if "duration" in df.columns else df.columns[0]
        durations = df[duration_col].values

        # Recalculate with new parameters
        whatif_result = _calculate_costs_from_durations(
            durations,
            team_params=request.team.model_dump(),
            cost_params=request.costs.model_dump(),
        )

        whatif_summary = CostSummary(
            duration_p50=whatif_result["duration"]["p50"],
            duration_p85=whatif_result["duration"]["p85"],
            duration_p95=whatif_result["duration"]["p95"],
            cost_p50=whatif_result["cost"]["p50"],
            cost_p85=whatif_result["cost"]["p85"],
            cost_p95=whatif_result["cost"]["p95"],
            break_even_rate_p50=whatif_result["break_even_rate"]["p50"],
            break_even_rate_p85=whatif_result["break_even_rate"]["p85"],
            max_safe_discount=whatif_result["max_safe_discount"],
        )
    else:
        # Fallback: estimate based on parameter ratios
        # This is a rough approximation when simulation data isn't available
        orig_team = original_slot.get("team", {})
        orig_costs_cfg = original_slot.get("costs", {})

        # Use slot number as original team size (slot N = N developers)
        # This ensures consistency since simulations are run per-slot with that team size
        try:
            orig_devs = int(slot_config)
        except (ValueError, TypeError):
            orig_devs = orig_team.get("devs", 3)

        # Calculate scaling factors
        labor_scale = request.costs.labor_rate_per_hour / orig_costs_cfg.get(
            "labor_rate_per_hour", 10
        )
        team_scale = (request.team.devs * request.team.hours_per_week_per_dev) / (
            orig_devs * orig_team.get("hours_per_week_per_dev", 20)
        )
        focus_scale = request.team.focus_factor / orig_team.get("focus_factor", 0.65)

        # Duration changes inversely with team capacity
        duration_scale = 1.0 / (team_scale * focus_scale) if team_scale > 0 else 1.0

        # Cost changes with labor rate and duration
        cost_scale = labor_scale * duration_scale

        whatif_summary = CostSummary(
            duration_p50=original_summary.duration_p50 * duration_scale,
            duration_p85=original_summary.duration_p85 * duration_scale,
            duration_p95=original_summary.duration_p95 * duration_scale,
            cost_p50=original_summary.cost_p50 * cost_scale,
            cost_p85=original_summary.cost_p85 * cost_scale,
            cost_p95=original_summary.cost_p95 * cost_scale,
            break_even_rate_p50=original_summary.break_even_rate_p50 * labor_scale,
            break_even_rate_p85=original_summary.break_even_rate_p85 * labor_scale,
            max_safe_discount=original_summary.max_safe_discount,
        )

    # Calculate pricing for both scenarios
    original_pricing_data = _calculate_pricing(
        original_summary.cost_p85,
        original_summary.duration_p85,
        {"market_rate": 67, "target_margin": 0.30, "max_loss_risk": 0.05},
    )
    original_pricing = PricingSummary(**original_pricing_data)

    whatif_pricing_data = _calculate_pricing(
        whatif_summary.cost_p85,
        whatif_summary.duration_p85,
        request.pricing.model_dump(),
    )
    whatif_pricing = PricingSummary(**whatif_pricing_data)

    # Calculate comparison metrics
    cost_delta = whatif_summary.cost_p85 - original_summary.cost_p85
    cost_delta_pct = (
        (cost_delta / original_summary.cost_p85 * 100) if original_summary.cost_p85 > 0 else 0
    )

    duration_delta = whatif_summary.duration_p85 - original_summary.duration_p85
    duration_delta_pct = (
        (duration_delta / original_summary.duration_p85 * 100)
        if original_summary.duration_p85 > 0
        else 0
    )

    price_delta = whatif_pricing.optimal_price - original_pricing.optimal_price
    price_delta_pct = (
        (price_delta / original_pricing.optimal_price * 100)
        if original_pricing.optimal_price > 0
        else 0
    )

    comparison = ComparisonMetrics(
        cost_p85_delta=cost_delta,
        cost_p85_delta_pct=cost_delta_pct,
        duration_p85_delta=duration_delta,
        duration_p85_delta_pct=duration_delta_pct,
        optimal_price_delta=price_delta,
        optimal_price_delta_pct=price_delta_pct,
    )

    return WhatIfResponse(
        original=original_summary,
        whatif=whatif_summary,
        original_pricing=original_pricing,
        whatif_pricing=whatif_pricing,
        comparison=comparison,
        slot_config=slot_config,
    )
