"""Developer-weighted cost calculation module.

Provides functions for calculating costs based on developer seniority
and individual hourly rates.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from dsm_viewer.calculations import HOURS_PER_WORKDAY
from dsm_viewer.schemas.developer import (
    DeveloperCostBreakdown,
    DeveloperWeightingConfig,
    RollupCostResult,
    SeniorityLevel,
    TaskCostResult,
    TaskDeveloperAssignment,
)

if TYPE_CHECKING:
    from collections.abc import Sequence


def calculate_task_cost_weighted(
    task_hours: float,
    assignment: TaskDeveloperAssignment | None,
    config: DeveloperWeightingConfig,
) -> TaskCostResult:
    """Calculate weighted cost for a task based on assigned developers.

    Args:
        task_hours: Total hours for the task.
        assignment: Developer assignment for the task (None if unassigned).
        config: Developer weighting configuration.

    Returns:
        TaskCostResult with total cost and breakdown.
    """
    if assignment is None or not assignment.developer_ids:
        # No developer assigned - use mid rate as fallback
        mid_rate = config.seniority_rates[SeniorityLevel.MID].hourly_rate
        total_cost = task_hours * mid_rate

        return TaskCostResult(
            task_id=assignment.task_id if assignment else "unknown",
            total_hours=task_hours,
            total_cost=round(total_cost, config.rounding.cost_decimals),
            blended_rate=mid_rate,
            developer_breakdown=[],
            is_unassigned=True,
        )

    allocations = assignment.get_effective_allocations()
    breakdown: list[DeveloperCostBreakdown] = []
    total_cost = 0.0

    for dev_id, allocation in zip(assignment.developer_ids, allocations, strict=True):
        dev = config.get_developer(dev_id)
        rate = config.get_rate_for_developer(dev_id)
        dev_hours = task_hours * allocation
        dev_cost = dev_hours * rate

        total_cost += dev_cost

        breakdown.append(
            DeveloperCostBreakdown(
                developer_id=dev_id,
                developer_name=dev.name if dev else dev_id,
                seniority=dev.seniority if dev else SeniorityLevel.MID,
                hours=round(dev_hours, config.rounding.hours_decimals),
                hourly_rate=rate,
                cost=round(dev_cost, config.rounding.cost_decimals),
            )
        )

    blended_rate = total_cost / task_hours if task_hours > 0 else 0

    return TaskCostResult(
        task_id=assignment.task_id,
        total_hours=round(task_hours, config.rounding.hours_decimals),
        total_cost=round(total_cost, config.rounding.cost_decimals),
        blended_rate=round(blended_rate, config.rounding.rate_decimals),
        developer_breakdown=breakdown,
        is_unassigned=False,
    )


def calculate_rollup_cost_weighted(
    task_results: Sequence[TaskCostResult],
    level: str,
    level_id: str,
    config: DeveloperWeightingConfig,
) -> RollupCostResult:
    """Calculate cost rollup for a group of tasks with developer weighting.

    Args:
        task_results: List of TaskCostResult from individual tasks.
        level: Rollup level name (e.g., "project", "phase", "feature").
        level_id: Identifier for this rollup level.
        config: Developer weighting configuration.

    Returns:
        RollupCostResult with totals and breakdowns.
    """
    total_hours = 0.0
    total_cost = 0.0
    unassigned_cost = 0.0
    by_developer: dict[str, DeveloperCostBreakdown] = {}
    by_seniority: dict[str, float] = {level.value: 0.0 for level in SeniorityLevel}

    for result in task_results:
        total_hours += result.total_hours
        total_cost += result.total_cost

        if result.is_unassigned:
            unassigned_cost += result.total_cost
        else:
            for dev_breakdown in result.developer_breakdown:
                dev_id = dev_breakdown.developer_id

                if dev_id not in by_developer:
                    by_developer[dev_id] = DeveloperCostBreakdown(
                        developer_id=dev_id,
                        developer_name=dev_breakdown.developer_name,
                        seniority=dev_breakdown.seniority,
                        hours=0,
                        hourly_rate=dev_breakdown.hourly_rate,
                        cost=0,
                    )

                # Accumulate hours and cost
                by_developer[dev_id] = DeveloperCostBreakdown(
                    developer_id=dev_id,
                    developer_name=dev_breakdown.developer_name,
                    seniority=dev_breakdown.seniority,
                    hours=round(
                        by_developer[dev_id].hours + dev_breakdown.hours,
                        config.rounding.hours_decimals,
                    ),
                    hourly_rate=dev_breakdown.hourly_rate,
                    cost=round(
                        by_developer[dev_id].cost + dev_breakdown.cost,
                        config.rounding.cost_decimals,
                    ),
                )

                # Track by seniority
                seniority_key = dev_breakdown.seniority.value
                by_seniority[seniority_key] += dev_breakdown.cost

    # Round seniority totals
    by_seniority = {k: round(v, config.rounding.cost_decimals) for k, v in by_seniority.items()}

    blended_rate = total_cost / total_hours if total_hours > 0 else 0

    return RollupCostResult(
        level=level,
        level_id=level_id,
        total_hours=round(total_hours, config.rounding.hours_decimals),
        total_cost=round(total_cost, config.rounding.cost_decimals),
        task_count=len(task_results),
        blended_rate=round(blended_rate, config.rounding.rate_decimals),
        by_developer=by_developer,
        by_seniority=by_seniority,
        unassigned_cost=round(unassigned_cost, config.rounding.cost_decimals),
    )


def calculate_pert_hours(
    optimistic: float,
    most_likely: float,
    pessimistic: float,
) -> float:
    """Calculate PERT expected hours from three-point estimate.

    Args:
        optimistic: Optimistic estimate in days.
        most_likely: Most likely estimate in days.
        pessimistic: Pessimistic estimate in days.

    Returns:
        Expected hours using PERT formula.
    """
    pert_days = (optimistic + 4 * most_likely + pessimistic) / 6
    return pert_days * HOURS_PER_WORKDAY


def estimate_scenario_cost_impact(
    current_composition: dict[SeniorityLevel, int],
    new_composition: dict[SeniorityLevel, int],
    total_hours: float,
    config: DeveloperWeightingConfig,
) -> dict[str, float]:
    """Estimate cost impact of changing team composition.

    Args:
        current_composition: Current developer count by seniority.
        new_composition: New developer count by seniority.
        total_hours: Total project hours.
        config: Developer weighting configuration.

    Returns:
        Dictionary with cost comparison metrics.
    """

    def calculate_blended_rate(composition: dict[SeniorityLevel, int]) -> float:
        total_devs = sum(composition.values())
        if total_devs == 0:
            return config.seniority_rates[SeniorityLevel.MID].hourly_rate

        weighted_sum = sum(
            config.seniority_rates[level].hourly_rate * count
            for level, count in composition.items()
        )
        return weighted_sum / total_devs

    current_rate = calculate_blended_rate(current_composition)
    new_rate = calculate_blended_rate(new_composition)

    current_cost = total_hours * current_rate
    new_cost = total_hours * new_rate
    cost_delta = new_cost - current_cost
    cost_delta_pct = (cost_delta / current_cost * 100) if current_cost > 0 else 0

    return {
        "current_blended_rate": round(current_rate, 2),
        "new_blended_rate": round(new_rate, 2),
        "rate_delta": round(new_rate - current_rate, 2),
        "current_cost": round(current_cost, 2),
        "new_cost": round(new_cost, 2),
        "cost_delta": round(cost_delta, 2),
        "cost_delta_pct": round(cost_delta_pct, 1),
    }


def create_default_config() -> DeveloperWeightingConfig:
    """Create a default developer weighting configuration.

    Returns:
        DeveloperWeightingConfig with default values.
    """
    return DeveloperWeightingConfig(
        enabled=True,
        currency="EUR",
        version="1.0",
    )
