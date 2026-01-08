"""Developer weighting API routes for DSM Planning dashboard.

Provides endpoints for managing developer configuration and calculating
weighted costs based on team composition.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from fastapi import APIRouter
from pydantic import BaseModel, Field

from dsm_viewer.developer_costing import (
    calculate_pert_hours,
    create_default_config,
    estimate_scenario_cost_impact,
)
from dsm_viewer.schemas.developer import (
    DeveloperWeightingConfig,
    SeniorityLevel,
    SeniorityRate,
)

router = APIRouter(prefix="/api/developer", tags=["developer"])

# Module-level storage for session config
_output_dir: Path | None = None


def configure(output_dir: Path) -> None:
    """Configure the developer API router.

    Args:
        output_dir: Base output directory.
    """
    global _output_dir
    _output_dir = output_dir


class TeamCompositionRequest(BaseModel):
    """Request model for team composition."""

    junior: int = Field(default=0, ge=0, description="Number of junior developers")
    mid: int = Field(default=2, ge=0, description="Number of mid-level developers")
    senior: int = Field(default=1, ge=0, description="Number of senior developers")


class SeniorityRatesRequest(BaseModel):
    """Request model for seniority rates."""

    junior: float = Field(default=25.0, ge=0, description="Junior hourly rate")
    mid: float = Field(default=50.0, ge=0, description="Mid-level hourly rate")
    senior: float = Field(default=85.0, ge=0, description="Senior hourly rate")


class DeveloperConfigRequest(BaseModel):
    """Request model for developer configuration."""

    enabled: bool = Field(default=False, description="Whether weighting is enabled")
    seniority_rates: SeniorityRatesRequest = Field(default_factory=SeniorityRatesRequest)
    composition: TeamCompositionRequest = Field(default_factory=TeamCompositionRequest)


class ScenarioCompareRequest(BaseModel):
    """Request model for comparing team scenarios."""

    current_composition: TeamCompositionRequest
    new_composition: TeamCompositionRequest
    total_hours: float = Field(gt=0, description="Total project hours")
    seniority_rates: SeniorityRatesRequest = Field(default_factory=SeniorityRatesRequest)


class PertEstimateRequest(BaseModel):
    """Request model for PERT estimation."""

    optimistic: float = Field(gt=0, description="Optimistic estimate in days")
    most_likely: float = Field(gt=0, description="Most likely estimate in days")
    pessimistic: float = Field(gt=0, description="Pessimistic estimate in days")


@router.get("/config/default")
async def get_default_config() -> dict[str, Any]:
    """Get default developer weighting configuration."""
    config = create_default_config()
    return {
        "enabled": config.enabled,
        "currency": config.currency,
        "seniority_rates": {
            level.value: {
                "hourly_rate": rate.hourly_rate,
                "description": rate.description,
            }
            for level, rate in config.seniority_rates.items()
        },
        "rounding": {
            "cost_decimals": config.rounding.cost_decimals,
            "hours_decimals": config.rounding.hours_decimals,
            "rate_decimals": config.rounding.rate_decimals,
        },
    }


@router.post("/blended-rate")
async def calculate_blended_rate(request: DeveloperConfigRequest) -> dict[str, Any]:
    """Calculate blended hourly rate from team composition.

    Args:
        request: Developer configuration with composition and rates.

    Returns:
        Blended rate calculation result.
    """
    rates = request.seniority_rates
    comp = request.composition

    total_devs = comp.junior + comp.mid + comp.senior

    if total_devs == 0:
        return {
            "blended_rate": rates.mid,
            "total_developers": 0,
            "composition": {
                "junior": comp.junior,
                "mid": comp.mid,
                "senior": comp.senior,
            },
        }

    weighted_sum = rates.junior * comp.junior + rates.mid * comp.mid + rates.senior * comp.senior
    blended_rate = weighted_sum / total_devs

    return {
        "blended_rate": round(blended_rate, 2),
        "total_developers": total_devs,
        "composition": {
            "junior": comp.junior,
            "mid": comp.mid,
            "senior": comp.senior,
        },
        "weight_breakdown": {
            "junior_weight": round(comp.junior / total_devs, 3) if total_devs else 0,
            "mid_weight": round(comp.mid / total_devs, 3) if total_devs else 0,
            "senior_weight": round(comp.senior / total_devs, 3) if total_devs else 0,
        },
    }


@router.post("/scenario-compare")
async def compare_scenarios(request: ScenarioCompareRequest) -> dict[str, Any]:
    """Compare cost impact of different team compositions.

    Args:
        request: Current and new team compositions with project hours.

    Returns:
        Cost comparison metrics.
    """
    # Build config with provided rates
    config = DeveloperWeightingConfig(
        enabled=True,
        seniority_rates={
            SeniorityLevel.JUNIOR: SeniorityRate(hourly_rate=request.seniority_rates.junior),
            SeniorityLevel.MID: SeniorityRate(hourly_rate=request.seniority_rates.mid),
            SeniorityLevel.SENIOR: SeniorityRate(hourly_rate=request.seniority_rates.senior),
        },
    )

    current = {
        SeniorityLevel.JUNIOR: request.current_composition.junior,
        SeniorityLevel.MID: request.current_composition.mid,
        SeniorityLevel.SENIOR: request.current_composition.senior,
    }

    new = {
        SeniorityLevel.JUNIOR: request.new_composition.junior,
        SeniorityLevel.MID: request.new_composition.mid,
        SeniorityLevel.SENIOR: request.new_composition.senior,
    }

    impact = estimate_scenario_cost_impact(
        current_composition=current,
        new_composition=new,
        total_hours=request.total_hours,
        config=config,
    )

    return {
        "current_composition": {
            "junior": request.current_composition.junior,
            "mid": request.current_composition.mid,
            "senior": request.current_composition.senior,
        },
        "new_composition": {
            "junior": request.new_composition.junior,
            "mid": request.new_composition.mid,
            "senior": request.new_composition.senior,
        },
        "total_hours": request.total_hours,
        "impact": impact,
    }


@router.post("/pert-estimate")
async def calculate_pert_estimate(request: PertEstimateRequest) -> dict[str, Any]:
    """Calculate PERT expected hours from three-point estimate.

    Args:
        request: Optimistic, most likely, and pessimistic estimates.

    Returns:
        PERT calculation result.
    """
    hours = calculate_pert_hours(
        optimistic=request.optimistic,
        most_likely=request.most_likely,
        pessimistic=request.pessimistic,
    )

    # Calculate standard deviation (pessimistic - optimistic) / 6
    std_dev_days = (request.pessimistic - request.optimistic) / 6
    std_dev_hours = std_dev_days * 8  # 8 hours per workday

    return {
        "optimistic_days": request.optimistic,
        "most_likely_days": request.most_likely,
        "pessimistic_days": request.pessimistic,
        "expected_hours": round(hours, 2),
        "expected_days": round(hours / 8, 2),
        "std_deviation_hours": round(std_dev_hours, 2),
        "std_deviation_days": round(std_dev_days, 2),
    }
