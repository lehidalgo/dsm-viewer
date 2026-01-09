"""Cost estimation module for DSM Viewer.

Converts Monte Carlo duration results to cost and pricing analysis.
All calculations assume PERT estimates are in work-days (8 hours/day).
"""

from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import TYPE_CHECKING, Any

import numpy as np
import pandas as pd

from dsm_viewer.calculations import HOURS_PER_WORKDAY, WEEKS_PER_MONTH

if TYPE_CHECKING:
    from dsm_viewer.schemas.models import CostingConfig

logger = logging.getLogger(__name__)


def calculate_costs(
    durations: np.ndarray,
    devs: int,
    hours_per_week_per_dev: float,
    focus_factor: float,
    labor_rate: float,
    fixed_monthly: float,
) -> pd.DataFrame:
    """Convert duration distribution to cost distribution.

    Args:
        durations: Array of duration_days from Monte Carlo simulation.
        devs: Number of developers on the team.
        hours_per_week_per_dev: Maximum billable hours per developer per week.
        focus_factor: Productive work ratio (0-1).
        labor_rate: Minimum internal labor rate (EUR/hour).
        fixed_monthly: Total fixed monthly costs (EUR).

    Returns:
        DataFrame with cost metrics for each simulation run.
    """
    effective_hours_week = devs * hours_per_week_per_dev * focus_factor

    total_hours = durations * HOURS_PER_WORKDAY
    calendar_weeks = total_hours / effective_hours_week
    calendar_months = calendar_weeks / WEEKS_PER_MONTH

    labor_cost = total_hours * labor_rate
    fixed_cost = fixed_monthly * calendar_months
    min_total_cost = labor_cost + fixed_cost
    break_even_rate = np.where(total_hours > 0, min_total_cost / total_hours, 0)

    return pd.DataFrame(
        {
            "duration_days": durations,
            "total_hours": total_hours,
            "calendar_weeks": calendar_weeks,
            "calendar_months": calendar_months,
            "labor_cost": labor_cost,
            "fixed_cost": fixed_cost,
            "min_total_cost": min_total_cost,
            "break_even_rate": break_even_rate,
        }
    )


def analyze_discount_tiers(
    costs_df: pd.DataFrame,
    market_rate: float,
    discount_tiers: list[int],
    safe_probability: float = 0.85,
) -> pd.DataFrame:
    """Analyze profitability across discount tiers.

    Args:
        costs_df: DataFrame from calculate_costs().
        market_rate: Reference market rate (EUR/hour) at 0% discount.
        discount_tiers: List of discount percentages to analyze (0-100).
        safe_probability: Probability threshold for "safe" discount.

    Returns:
        DataFrame with profitability metrics per discount tier.
    """
    results = []
    total_runs = len(costs_df)

    for discount_pct in discount_tiers:
        discount = discount_pct / 100
        effective_rate = market_rate * (1 - discount)

        revenue = costs_df["total_hours"] * effective_rate
        margin = revenue - costs_df["min_total_cost"]
        margin_pct = np.where(revenue > 0, margin / revenue, 0)

        profitable_runs = (margin > 0).sum()
        profit_probability = profitable_runs / total_runs if total_runs > 0 else 0

        results.append(
            {
                "discount_pct": discount_pct,
                "effective_rate": round(effective_rate, 2),
                "revenue_p50": round(revenue.quantile(0.50), 2),
                "revenue_p85": round(revenue.quantile(0.85), 2),
                "cost_p50": round(costs_df["min_total_cost"].quantile(0.50), 2),
                "cost_p85": round(costs_df["min_total_cost"].quantile(0.85), 2),
                "margin_p50": round(margin.quantile(0.50), 2),
                "margin_p85": round(margin.quantile(0.85), 2),
                "margin_pct_p50": round(float(np.quantile(margin_pct, 0.50)) * 100, 1),
                "profit_probability": round(profit_probability, 3),
                "is_safe": profit_probability >= safe_probability,
            }
        )

    return pd.DataFrame(results)


def find_max_safe_discount(discount_analysis: pd.DataFrame) -> int:
    """Find highest discount that is still 'safe'.

    Args:
        discount_analysis: DataFrame from analyze_discount_tiers().

    Returns:
        Highest discount percentage that meets the safe probability threshold.
    """
    safe = discount_analysis[discount_analysis["is_safe"]]
    if safe.empty:
        return 0
    return int(safe["discount_pct"].max())


def generate_cost_summary(
    costs_df: pd.DataFrame,
    discount_analysis: pd.DataFrame,
    config: CostingConfig,
    slot_config: str,
) -> dict[str, Any]:
    """Generate summary statistics for cost analysis.

    Args:
        costs_df: DataFrame from calculate_costs().
        discount_analysis: DataFrame from analyze_discount_tiers().
        config: CostingConfig with all settings.
        slot_config: String describing the slot configuration (e.g., "2+1").

    Returns:
        Dictionary with summary statistics suitable for JSON export.
    """
    max_safe = find_max_safe_discount(discount_analysis)

    return {
        "slot_config": slot_config,
        "n_simulations": len(costs_df),
        "duration": {
            "p50": round(costs_df["duration_days"].quantile(0.50), 2),
            "p85": round(costs_df["duration_days"].quantile(0.85), 2),
            "p95": round(costs_df["duration_days"].quantile(0.95), 2),
            "unit": "days",
        },
        "cost": {
            "p50": round(costs_df["min_total_cost"].quantile(0.50), 2),
            "p85": round(costs_df["min_total_cost"].quantile(0.85), 2),
            "p95": round(costs_df["min_total_cost"].quantile(0.95), 2),
            "unit": "EUR",
        },
        "break_even_rate": {
            "p50": round(costs_df["break_even_rate"].quantile(0.50), 2),
            "p85": round(costs_df["break_even_rate"].quantile(0.85), 2),
            "unit": "EUR/hour",
        },
        "max_safe_discount": max_safe,
        "safe_probability_threshold": config.thresholds.safe_probability,
        "team": {
            "devs": config.team.devs,
            "hours_per_week_per_dev": config.team.hours_per_week_per_dev,
            "focus_factor": config.team.focus_factor,
        },
        "costs": {
            "labor_rate_per_hour": config.costs.labor_rate_per_hour,
            "fixed_monthly": config.costs.fixed_monthly,
        },
        "pricing": {
            "market_rate": config.pricing.market_rate,
        },
    }


def run_cost_analysis(
    simulation_results: dict[str, pd.DataFrame],
    config: CostingConfig,
    output_dir: Path,
) -> dict[str, dict[str, Any]]:
    """Run complete cost analysis on simulation results.

    Args:
        simulation_results: Dictionary mapping slot config strings to result DataFrames.
        config: CostingConfig with all cost estimation settings.
        output_dir: Directory to save output files.

    Returns:
        Dictionary mapping slot configs to their cost analysis summaries.
    """
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    all_summaries: dict[str, dict[str, Any]] = {}
    all_discount_analyses: list[pd.DataFrame] = []

    for slot_config, results_df in simulation_results.items():
        if results_df.empty:
            logger.warning("Slot %s: empty DataFrame, skipping cost analysis", slot_config)
            continue

        # Filter successful runs
        if "success" in results_df.columns:
            valid_df = results_df[results_df["success"]]
            if valid_df.empty:
                logger.warning("Slot %s: no successful runs, using all runs", slot_config)
                valid_df = results_df
        else:
            valid_df = results_df

        durations = valid_df["duration"].values

        # Calculate costs
        costs_df = calculate_costs(
            durations=durations,
            devs=config.team.devs,
            hours_per_week_per_dev=config.team.hours_per_week_per_dev,
            focus_factor=config.team.focus_factor,
            labor_rate=config.costs.labor_rate_per_hour,
            fixed_monthly=config.costs.fixed_monthly,
        )

        # Analyze discount tiers
        discount_analysis = analyze_discount_tiers(
            costs_df=costs_df,
            market_rate=config.pricing.market_rate,
            discount_tiers=config.pricing.discount_tiers,
            safe_probability=config.thresholds.safe_probability,
        )
        discount_analysis["slot_config"] = slot_config
        all_discount_analyses.append(discount_analysis)

        # Generate summary
        summary = generate_cost_summary(costs_df, discount_analysis, config, slot_config)
        all_summaries[slot_config] = summary

        # Log key metrics
        logger.info(
            "Slot %s: Cost P85=%.0f EUR, Break-even=%.2f EUR/h, Max safe discount=%d%%",
            slot_config,
            summary["cost"]["p85"],
            summary["break_even_rate"]["p85"],
            summary["max_safe_discount"],
        )

    # Save outputs
    if all_summaries:
        # Save summary JSON
        summary_path = output_dir / "cost_analysis.json"
        with summary_path.open("w", encoding="utf-8") as f:
            json.dump(all_summaries, f, indent=2)
        logger.info("Saved cost summary to %s", summary_path)

        # Save discount viability CSV
        if all_discount_analyses:
            discount_df = pd.concat(all_discount_analyses, ignore_index=True)
            discount_path = output_dir / "discount_viability.csv"
            discount_df.to_csv(discount_path, index=False)
            logger.info("Saved discount analysis to %s", discount_path)

    return all_summaries
