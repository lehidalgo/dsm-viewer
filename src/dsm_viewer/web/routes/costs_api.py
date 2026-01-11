"""Costs API routes for stakeholder-focused cost analysis.

Provides REST API endpoints for cost visualization and ROI analysis.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from fastapi import APIRouter, Depends

from ..dependencies import get_input_dir, get_project
from .costs_helpers import (
    build_cost_drivers_waterfall,
    build_optimization_options,
    build_roi_comparison,
    calculate_fixed_vs_variable,
    calculate_phase_costs,
    get_cost_summary,
)
from .utils import load_discount_viability, load_json_file

router = APIRouter(prefix="/api/costs", tags=["costs"])


@router.get("/{project_name}/stakeholder-summary")
async def get_cost_stakeholder_summary(
    project_name: str,
    slot: str | None = None,
    discount: int = 0,
    input_dir: Path = Depends(get_input_dir),
) -> dict[str, Any]:
    """Get stakeholder-focused cost summary.

    Returns data for the stakeholder view including:
    - Cost by phase breakdown
    - Fixed vs variable costs
    - Cost drivers waterfall
    - Optimization options with trade-offs
    - ROI comparison
    """
    # Load cost analysis data
    project = get_project(project_name)
    execution_path = Path(project_name)
    cost_data = load_json_file(execution_path, "cost_analysis.json", input_dir)

    # Get DSM data for feature-based calculations
    dsm_data = project.dsm_data if project else None

    # Filter by slot if specified
    filtered_cost_data: dict[str, Any] | None
    if cost_data and slot and slot in cost_data:
        filtered_cost_data = {slot: cost_data[slot]}
    else:
        filtered_cost_data = cost_data

    # Load discount viability data to get client prices
    discount_data = load_discount_viability(execution_path, input_dir, slot)
    selected_discount_data = next(
        (d for d in discount_data if int(d.get("discount_pct", -1)) == discount),
        None,
    )

    # Build stakeholder summary components
    summary = get_cost_summary(filtered_cost_data, slot, discount, selected_discount_data)
    phase_costs = calculate_phase_costs(filtered_cost_data, dsm_data)
    fixed_variable = calculate_fixed_vs_variable(filtered_cost_data)
    waterfall = build_cost_drivers_waterfall(filtered_cost_data)
    optimization = build_optimization_options(filtered_cost_data, dsm_data)
    roi = build_roi_comparison(filtered_cost_data, dsm_data)

    return {
        "summary": summary,
        "phase_costs": phase_costs,
        "fixed_variable": fixed_variable,
        "cost_drivers": waterfall,
        "optimization_options": optimization,
        "roi_comparison": roi,
        "tagline": "Controlled, defensible cost: phased delivery, clear cost drivers, and separate operating variables.",
    }


@router.get("/{project_name}/phase-breakdown")
async def get_phase_breakdown(
    project_name: str,
    slot: str | None = None,
    input_dir: Path = Depends(get_input_dir),
) -> dict[str, Any]:
    """Get cost breakdown by project phase."""
    project = get_project(project_name)
    execution_path = Path(project_name)
    cost_data = load_json_file(execution_path, "cost_analysis.json", input_dir)

    dsm_data = project.dsm_data if project else None

    if cost_data and slot and slot in cost_data:
        cost_data = {slot: cost_data[slot]}

    phases = calculate_phase_costs(cost_data, dsm_data)
    summary = get_cost_summary(cost_data, slot, 0, None)

    return {
        "phases": phases,
        "total_p85": summary.get("total_p85", 0),
        "total_p50": summary.get("total_p50", 0),
    }


@router.get("/{project_name}/optimization-options")
async def get_optimization_options(
    project_name: str,
    slot: str | None = None,
    input_dir: Path = Depends(get_input_dir),
) -> dict[str, Any]:
    """Get cost optimization options with trade-offs."""
    project = get_project(project_name)
    execution_path = Path(project_name)
    cost_data = load_json_file(execution_path, "cost_analysis.json", input_dir)

    dsm_data = project.dsm_data if project else None

    if cost_data and slot and slot in cost_data:
        cost_data = {slot: cost_data[slot]}

    options = build_optimization_options(cost_data, dsm_data)
    summary = get_cost_summary(cost_data, slot, 0, None)

    return {
        "options": options,
        "base_cost": summary.get("total_p85", 0),
    }


@router.get("/{project_name}/roi-analysis")
async def get_roi_analysis(
    project_name: str,
    slot: str | None = None,
    input_dir: Path = Depends(get_input_dir),
) -> dict[str, Any]:
    """Get ROI comparison analysis."""
    project = get_project(project_name)
    execution_path = Path(project_name)
    cost_data = load_json_file(execution_path, "cost_analysis.json", input_dir)

    dsm_data = project.dsm_data if project else None

    if cost_data and slot and slot in cost_data:
        cost_data = {slot: cost_data[slot]}

    roi = build_roi_comparison(cost_data, dsm_data)

    return roi
