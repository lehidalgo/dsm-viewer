"""What-If analysis API routes for DSM Planning dashboard.

Provides server-side recalculation of costs and pricing with adjusted parameters.
Uses shared calculations module for consistency with main costing pipeline.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from fastapi import APIRouter, Depends, HTTPException

from dsm_viewer.calculations import (
    calculate_cost_percentiles,
    calculate_pricing,
    estimate_duration_scale,
)

from ..dependencies import get_input_dir
from ..schemas.whatif import (
    ComparisonMetrics,
    CostSummary,
    PricingSummary,
    WhatIfRequest,
    WhatIfResponse,
)

# Configuration constants
DEFAULT_LABOR_RATE = 50.0  # EUR/hour fallback for cost scaling calculations

router = APIRouter(prefix="/api/whatif", tags=["whatif"])


def _load_simulation_results(
    execution_path: Path, input_dir: Path, slot_config: str | None = None
) -> dict[str, Any] | None:
    """Load simulation results from an execution directory.

    Args:
        execution_path: Path to the execution directory
        input_dir: Base input directory.
        slot_config: Optional slot number to load slot-specific results
    """
    base_path = input_dir.parent / execution_path
    if not base_path.exists():
        base_path = input_dir / execution_path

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


def _load_cost_analysis(execution_path: Path, input_dir: Path) -> dict[str, Any] | None:
    """Load existing cost analysis from an execution directory.

    Searches in the execution directory and then in methodology subfolders
    (DSM and DACU folders) if not found at the root level.

    Args:
        execution_path: Path to the execution directory.
        input_dir: Base input directory.
    """
    base_path = input_dir.parent / execution_path
    if not base_path.exists():
        base_path = input_dir / execution_path

    if not base_path.exists():
        return None

    # Try direct path first
    cost_file = base_path / "cost_analysis.json"
    if cost_file.exists():
        return json.loads(cost_file.read_text(encoding="utf-8"))

    # Search in methodology subfolders (DSM and DACU folders)
    for subdir in base_path.iterdir():
        if subdir.is_dir():
            cost_file = subdir / "cost_analysis.json"
            if cost_file.exists():
                return json.loads(cost_file.read_text(encoding="utf-8"))

    return None


@router.post("/calculate", response_model=WhatIfResponse)
async def calculate_whatif(
    request: WhatIfRequest,
    input_dir: Path = Depends(get_input_dir),
) -> WhatIfResponse:
    """Calculate what-if scenario with adjusted parameters.

    Takes the original simulation results and recalculates costs
    and pricing with the provided parameter adjustments.
    """
    execution_path = Path(request.execution_path)

    # Load original cost analysis
    original_cost = _load_cost_analysis(execution_path, input_dir)
    if not original_cost:
        raise HTTPException(
            status_code=404,
            detail="No cost analysis found for this execution",
        )

    # Get the slot config to use (default to minimum slot / lowest team size)
    slot_config = request.slot_config
    if not slot_config or slot_config not in original_cost:
        slot_config = min(original_cost.keys(), key=int)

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
    sim_results = _load_simulation_results(execution_path, input_dir, slot_config)

    if sim_results and "data" in sim_results:
        df = sim_results["data"]
        # Use duration column
        duration_col = "duration" if "duration" in df.columns else df.columns[0]
        durations = df[duration_col].values

        # Recalculate with new parameters using shared calculations module
        # This ensures consistency with the main costing pipeline
        whatif_result = calculate_cost_percentiles(
            durations=durations,
            devs=request.team.devs,
            hours_per_week_per_dev=request.team.hours_per_week_per_dev,
            focus_factor=request.team.focus_factor,
            labor_rate_per_hour=request.costs.labor_rate_per_hour,
            fixed_monthly=request.costs.fixed_monthly,
        )

        whatif_summary = CostSummary(
            duration_p50=whatif_result.duration_p50,
            duration_p85=whatif_result.duration_p85,
            duration_p95=whatif_result.duration_p95,
            cost_p50=whatif_result.cost_p50,
            cost_p85=whatif_result.cost_p85,
            cost_p95=whatif_result.cost_p95,
            break_even_rate_p50=whatif_result.break_even_rate_p50,
            break_even_rate_p85=whatif_result.break_even_rate_p85,
            max_safe_discount=whatif_result.max_safe_discount,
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

        # Calculate duration scaling using shared function
        duration_scale = estimate_duration_scale(
            original_devs=orig_devs,
            original_hours_per_week=orig_team.get("hours_per_week_per_dev", 20),
            original_focus=orig_team.get("focus_factor", 0.65),
            new_devs=request.team.devs,
            new_hours_per_week=request.team.hours_per_week_per_dev,
            new_focus=request.team.focus_factor,
        )

        # Calculate cost scaling based on labor rate and duration
        labor_scale = request.costs.labor_rate_per_hour / orig_costs_cfg.get(
            "labor_rate_per_hour", DEFAULT_LABOR_RATE
        )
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

    # Calculate pricing for both scenarios using shared calculations module
    # Get original pricing config from slot data
    orig_pricing_cfg = original_slot.get("pricing", {})
    original_pricing_result = calculate_pricing(
        cost_p85=original_summary.cost_p85,
        duration_p85=original_summary.duration_p85,
        market_rate=orig_pricing_cfg.get("market_rate", 67),
        target_margin=orig_pricing_cfg.get("target_margin", 0.30),
        max_loss_risk=orig_pricing_cfg.get("max_loss_risk", 0.05),
    )
    original_pricing = PricingSummary(
        minimum_viable=original_pricing_result.minimum_viable,
        safe_price=original_pricing_result.safe_price,
        target_price=original_pricing_result.target_price,
        optimal_price=original_pricing_result.optimal_price,
    )

    # Apply discount to market rate for what-if scenario
    discount_multiplier = 1.0 - (request.discount_pct / 100.0)
    effective_market_rate = request.pricing.market_rate * discount_multiplier

    whatif_pricing_result = calculate_pricing(
        cost_p85=whatif_summary.cost_p85,
        duration_p85=whatif_summary.duration_p85,
        market_rate=effective_market_rate,
        target_margin=request.pricing.target_margin,
        max_loss_risk=request.pricing.max_loss_risk,
    )
    whatif_pricing = PricingSummary(
        minimum_viable=whatif_pricing_result.minimum_viable,
        safe_price=whatif_pricing_result.safe_price,
        target_price=whatif_pricing_result.target_price,
        optimal_price=whatif_pricing_result.optimal_price,
    )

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
        discount_pct=request.discount_pct,
    )
