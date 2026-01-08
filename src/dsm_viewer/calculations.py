"""Shared calculation functions for DSM Viewer.

This module contains constants and calculation functions used by both
the main costing module and the what-if API. Centralizing these ensures
consistency across all cost calculations.

All calculations assume PERT estimates are in work-days (8 hours/day).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import numpy as np

# =============================================================================
# Constants - Single Source of Truth
# =============================================================================

HOURS_PER_WORKDAY = 8
"""Standard working hours per day."""

WORKING_DAYS_PER_WEEK = 5
"""Standard working days per week."""

WEEKS_PER_MONTH = 4.33
"""Average weeks per month (52/12)."""

WORKING_DAYS_PER_MONTH = 21.67
"""Average working days per month (WORKING_DAYS_PER_WEEK * WEEKS_PER_MONTH)."""


# =============================================================================
# Data Classes for Calculation Results
# =============================================================================


@dataclass
class CostCalculationResult:
    """Result of a cost calculation for a single simulation or scenario."""

    duration_days: float
    total_hours: float
    calendar_weeks: float
    calendar_months: float
    labor_cost: float
    fixed_cost: float
    total_cost: float
    break_even_rate: float


@dataclass
class CostPercentiles:
    """Percentile summary of cost calculations."""

    duration_p50: float
    duration_p85: float
    duration_p95: float
    cost_p50: float
    cost_p85: float
    cost_p95: float
    break_even_rate_p50: float
    break_even_rate_p85: float
    max_safe_discount: float


@dataclass
class PricingResult:
    """Pricing recommendation result."""

    minimum_viable: float
    safe_price: float
    target_price: float
    optimal_price: float


# =============================================================================
# Core Calculation Functions
# =============================================================================


def calculate_effective_hours_per_week(
    devs: int,
    hours_per_week_per_dev: float,
    focus_factor: float,
) -> float:
    """Calculate team's effective working hours per week.

    Args:
        devs: Number of developers on the team.
        hours_per_week_per_dev: Maximum billable hours per developer per week.
        focus_factor: Productive work ratio (0-1).

    Returns:
        Effective team hours per week.
    """
    return devs * hours_per_week_per_dev * focus_factor


def duration_to_hours(duration_days: float | np.ndarray) -> float | np.ndarray:
    """Convert duration in days to total hours.

    Args:
        duration_days: Duration in working days.

    Returns:
        Total hours (duration * HOURS_PER_WORKDAY).
    """
    return duration_days * HOURS_PER_WORKDAY


def duration_to_calendar_weeks(
    duration_days: float | np.ndarray,
    effective_hours_per_week: float,
) -> float | np.ndarray:
    """Convert duration to calendar weeks based on team capacity.

    Args:
        duration_days: Duration in working days.
        effective_hours_per_week: Team's effective hours per week.

    Returns:
        Calendar weeks required.
    """
    total_hours = duration_to_hours(duration_days)
    return total_hours / effective_hours_per_week if effective_hours_per_week > 0 else 0


def duration_to_calendar_months(
    duration_days: float | np.ndarray,
    effective_hours_per_week: float,
) -> float | np.ndarray:
    """Convert duration to calendar months based on team capacity.

    Args:
        duration_days: Duration in working days.
        effective_hours_per_week: Team's effective hours per week.

    Returns:
        Calendar months required.
    """
    calendar_weeks = duration_to_calendar_weeks(duration_days, effective_hours_per_week)
    return calendar_weeks / WEEKS_PER_MONTH


def calculate_labor_cost(
    duration_days: float | np.ndarray,
    labor_rate_per_hour: float,
) -> float | np.ndarray:
    """Calculate labor cost from duration.

    Args:
        duration_days: Duration in working days.
        labor_rate_per_hour: Hourly labor rate (EUR/hour).

    Returns:
        Total labor cost.
    """
    total_hours = duration_to_hours(duration_days)
    return total_hours * labor_rate_per_hour


def calculate_fixed_cost(
    duration_days: float | np.ndarray,
    fixed_monthly: float,
    effective_hours_per_week: float,
) -> float | np.ndarray:
    """Calculate fixed costs based on duration.

    Args:
        duration_days: Duration in working days.
        fixed_monthly: Fixed monthly overhead costs (EUR).
        effective_hours_per_week: Team's effective hours per week.

    Returns:
        Total fixed costs.
    """
    calendar_months = duration_to_calendar_months(duration_days, effective_hours_per_week)
    return fixed_monthly * calendar_months


def calculate_total_cost(
    duration_days: float | np.ndarray,
    devs: int,
    hours_per_week_per_dev: float,
    focus_factor: float,
    labor_rate_per_hour: float,
    fixed_monthly: float,
) -> tuple[float | np.ndarray, dict[str, Any]]:
    """Calculate total cost with full breakdown.

    Args:
        duration_days: Duration in working days (scalar or array).
        devs: Number of developers on the team.
        hours_per_week_per_dev: Maximum billable hours per developer per week.
        focus_factor: Productive work ratio (0-1).
        labor_rate_per_hour: Hourly labor rate (EUR/hour).
        fixed_monthly: Fixed monthly overhead costs (EUR).

    Returns:
        Tuple of (total_cost, breakdown_dict).
    """
    effective_hours_week = calculate_effective_hours_per_week(
        devs, hours_per_week_per_dev, focus_factor
    )

    total_hours = duration_to_hours(duration_days)
    calendar_weeks = duration_to_calendar_weeks(duration_days, effective_hours_week)
    calendar_months = calendar_weeks / WEEKS_PER_MONTH

    labor_cost = total_hours * labor_rate_per_hour
    fixed_cost = fixed_monthly * calendar_months
    total_cost = labor_cost + fixed_cost

    # Handle division by zero for break-even rate
    break_even_rate: float | np.ndarray
    if isinstance(total_hours, np.ndarray):
        break_even_rate = np.where(total_hours > 0, total_cost / total_hours, 0)
    else:
        break_even_rate = total_cost / total_hours if total_hours > 0 else 0.0

    breakdown = {
        "duration_days": duration_days,
        "total_hours": total_hours,
        "calendar_weeks": calendar_weeks,
        "calendar_months": calendar_months,
        "labor_cost": labor_cost,
        "fixed_cost": fixed_cost,
        "total_cost": total_cost,
        "break_even_rate": break_even_rate,
        "effective_hours_per_week": effective_hours_week,
    }

    return total_cost, breakdown


def calculate_percentiles(
    values: np.ndarray,
    percentiles: tuple[int, ...] = (50, 85, 95),
) -> dict[str, float]:
    """Calculate percentiles for an array of values.

    Args:
        values: Array of values.
        percentiles: Tuple of percentile values to calculate.

    Returns:
        Dict mapping percentile names to values.
    """
    return {f"p{p}": float(np.percentile(values, p)) for p in percentiles}


def calculate_cost_percentiles(
    durations: np.ndarray,
    devs: int,
    hours_per_week_per_dev: float,
    focus_factor: float,
    labor_rate_per_hour: float,
    fixed_monthly: float,
) -> CostPercentiles:
    """Calculate cost percentiles from duration distribution.

    Args:
        durations: Array of duration values from Monte Carlo simulation.
        devs: Number of developers on the team.
        hours_per_week_per_dev: Maximum billable hours per developer per week.
        focus_factor: Productive work ratio (0-1).
        labor_rate_per_hour: Hourly labor rate (EUR/hour).
        fixed_monthly: Fixed monthly overhead costs (EUR).

    Returns:
        CostPercentiles with P50/P85/P95 values.
    """
    _, breakdown = calculate_total_cost(
        durations,
        devs,
        hours_per_week_per_dev,
        focus_factor,
        labor_rate_per_hour,
        fixed_monthly,
    )

    total_costs = breakdown["total_cost"]
    break_even_rates = breakdown["break_even_rate"]

    # Calculate percentiles
    duration_pcts = calculate_percentiles(durations)
    cost_pcts = calculate_percentiles(total_costs)
    break_even_pcts = calculate_percentiles(break_even_rates, (50, 85))

    # Max safe discount: margin between P50 and P85 as percentage
    if cost_pcts["p85"] > 0:
        margin = (cost_pcts["p85"] - cost_pcts["p50"]) / cost_pcts["p85"]
        max_safe_discount = max(0, min(100, margin * 100))
    else:
        max_safe_discount = 0

    return CostPercentiles(
        duration_p50=duration_pcts["p50"],
        duration_p85=duration_pcts["p85"],
        duration_p95=duration_pcts["p95"],
        cost_p50=cost_pcts["p50"],
        cost_p85=cost_pcts["p85"],
        cost_p95=cost_pcts["p95"],
        break_even_rate_p50=break_even_pcts["p50"],
        break_even_rate_p85=break_even_pcts["p85"],
        max_safe_discount=max_safe_discount,
    )


def calculate_pricing(
    cost_p85: float,
    duration_p85: float,
    market_rate: float,
    target_margin: float = 0.30,
    max_loss_risk: float = 0.05,
) -> PricingResult:
    """Calculate pricing recommendations.

    Args:
        cost_p85: P85 cost estimate (EUR).
        duration_p85: P85 duration estimate (days).
        market_rate: Reference market rate (EUR/hour).
        target_margin: Target profit margin (0-1).
        max_loss_risk: Maximum acceptable loss probability.

    Returns:
        PricingResult with price recommendations.
    """
    # Estimated hours at P85
    hours_p85 = duration_to_hours(duration_p85)

    # Minimum viable: just cover P85 cost
    minimum_viable = cost_p85

    # Safe price: P85 cost + buffer for risk
    risk_buffer = 1.0 + max_loss_risk
    safe_price = cost_p85 * risk_buffer

    # Target price: cost / (1 - margin)
    if target_margin < 1:
        target_price = cost_p85 / (1 - target_margin)
    else:
        target_price = cost_p85 * 2

    # Optimal price: balance between market rate and target
    # hours_p85 is float since duration_p85 is float input
    market_based = float(hours_p85) * market_rate
    optimal_price = (target_price + market_based) / 2

    return PricingResult(
        minimum_viable=minimum_viable,
        safe_price=safe_price,
        target_price=target_price,
        optimal_price=optimal_price,
    )


def estimate_duration_scale(
    original_devs: int,
    original_hours_per_week: float,
    original_focus: float,
    new_devs: int,
    new_hours_per_week: float,
    new_focus: float,
) -> float:
    """Estimate how duration scales with team capacity changes.

    Duration changes inversely with team capacity.

    Args:
        original_devs: Original number of developers.
        original_hours_per_week: Original hours per week per dev.
        original_focus: Original focus factor.
        new_devs: New number of developers.
        new_hours_per_week: New hours per week per dev.
        new_focus: New focus factor.

    Returns:
        Duration scaling factor (> 1 means longer, < 1 means shorter).
    """
    original_capacity = original_devs * original_hours_per_week * original_focus
    new_capacity = new_devs * new_hours_per_week * new_focus

    if new_capacity > 0:
        return original_capacity / new_capacity
    return 1.0
