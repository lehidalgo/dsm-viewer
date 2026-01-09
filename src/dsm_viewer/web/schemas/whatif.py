"""Pydantic schemas for What-If analysis API."""

from __future__ import annotations

from pydantic import BaseModel, Field


class TeamParams(BaseModel):
    """Team parameters for cost calculation."""

    devs: int = Field(ge=1, le=20, default=3, description="Number of developers")
    hours_per_week_per_dev: float = Field(
        ge=10, le=60, default=20, description="Hours per week per developer"
    )
    focus_factor: float = Field(ge=0.3, le=1.0, default=0.65, description="Focus factor (0.3-1.0)")


class CostsParams(BaseModel):
    """Cost parameters for cost calculation."""

    labor_rate_per_hour: float = Field(
        ge=5, le=200, default=10, description="Labor rate per hour in EUR"
    )
    fixed_monthly: float = Field(
        ge=0, le=10000, default=700, description="Fixed monthly costs in EUR"
    )


class PricingParams(BaseModel):
    """Pricing parameters for price recommendations."""

    market_rate: float = Field(ge=10, le=500, default=67, description="Market rate per hour in EUR")
    target_margin: float = Field(
        ge=0.1, le=0.6, default=0.30, description="Target margin percentage"
    )
    max_loss_risk: float = Field(
        ge=0.01, le=0.20, default=0.05, description="Maximum acceptable loss probability"
    )


class WhatIfRequest(BaseModel):
    """Request body for what-if calculation."""

    execution_path: str = Field(description="Path to the execution directory")
    slot_config: str = Field(
        default="", description="Slot configuration to use (empty for first available)"
    )
    discount_pct: float = Field(
        ge=0, le=100, default=0, description="Discount percentage to apply (0-100)"
    )
    team: TeamParams = Field(default_factory=TeamParams, description="Team parameters")
    costs: CostsParams = Field(default_factory=CostsParams, description="Cost parameters")
    pricing: PricingParams = Field(default_factory=PricingParams, description="Pricing parameters")


class CostSummary(BaseModel):
    """Summary of cost calculation results."""

    duration_p50: float = Field(description="Duration at 50th percentile (days)")
    duration_p85: float = Field(description="Duration at 85th percentile (days)")
    duration_p95: float = Field(description="Duration at 95th percentile (days)")
    cost_p50: float = Field(description="Cost at 50th percentile (EUR)")
    cost_p85: float = Field(description="Cost at 85th percentile (EUR)")
    cost_p95: float = Field(description="Cost at 95th percentile (EUR)")
    break_even_rate_p50: float = Field(description="Break-even hourly rate at P50 (EUR/h)")
    break_even_rate_p85: float = Field(description="Break-even hourly rate at P85 (EUR/h)")
    max_safe_discount: float = Field(description="Maximum safe discount percentage")


class PricingSummary(BaseModel):
    """Summary of pricing recommendations."""

    minimum_viable: float = Field(description="Minimum viable price (EUR)")
    safe_price: float = Field(description="Safe price with max 5% loss risk (EUR)")
    target_price: float = Field(description="Target price with desired margin (EUR)")
    optimal_price: float = Field(description="Optimal risk/reward price (EUR)")


class ComparisonMetrics(BaseModel):
    """Comparison between original and what-if scenarios."""

    cost_p85_delta: float = Field(description="Change in P85 cost (EUR)")
    cost_p85_delta_pct: float = Field(description="Percentage change in P85 cost")
    duration_p85_delta: float = Field(description="Change in P85 duration (days)")
    duration_p85_delta_pct: float = Field(description="Percentage change in P85 duration")
    optimal_price_delta: float = Field(description="Change in optimal price (EUR)")
    optimal_price_delta_pct: float = Field(description="Percentage change in optimal price")


class WhatIfResponse(BaseModel):
    """Response from what-if calculation."""

    original: CostSummary = Field(description="Original calculation results")
    whatif: CostSummary = Field(description="What-if calculation results")
    original_pricing: PricingSummary | None = Field(
        default=None, description="Original pricing recommendations"
    )
    whatif_pricing: PricingSummary | None = Field(
        default=None, description="What-if pricing recommendations"
    )
    comparison: ComparisonMetrics = Field(description="Comparison metrics")
    slot_config: str = Field(description="Slot configuration used")
    discount_pct: float = Field(default=0, description="Discount percentage applied")
