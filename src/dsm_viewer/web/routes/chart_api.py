"""Chart API routes for DSM Planning web dashboard.

Provides JSON API endpoints for charts and data tables.
"""

from __future__ import annotations

import csv
from pathlib import Path
from typing import Any

from fastapi import APIRouter, Depends, HTTPException

from ..dependencies import get_input_dir
from .utils import find_tasks_csv

router = APIRouter(prefix="/api/chart", tags=["charts"])


def _resolve_base_path(execution_path: Path, input_dir: Path) -> Path | None:
    """Resolve execution path to actual base path."""
    base_path = input_dir.parent / execution_path
    if not base_path.exists():
        base_path = input_dir / execution_path
    return base_path if base_path.exists() else None


def _find_config_for_execution(execution_path: Path, input_dir: Path) -> dict[str, Any] | None:
    """Find and load config YAML for an execution."""
    # Try to find config in execution directory or parent
    base_path = input_dir.parent / execution_path
    if not base_path.exists():
        base_path = input_dir / execution_path

    if not base_path.exists():
        return None

    # Look for config files
    config_patterns = ["config.yaml", "*.yaml"]
    for pattern in config_patterns:
        matches = list(base_path.glob(pattern))
        for match in matches:
            if match.name != "config.yaml" and "config" not in match.name.lower():
                continue
            try:
                import yaml

                return yaml.safe_load(match.read_text(encoding="utf-8"))
            except (OSError, yaml.YAMLError):
                continue

    # Try project-level config (e.g., config/uae_agentic.yaml)
    project_name = execution_path.parts[1] if len(execution_path.parts) > 1 else None
    if project_name:
        project_config = input_dir.parent / "config" / f"{project_name}.yaml"
        if project_config.exists():
            try:
                import yaml

                return yaml.safe_load(project_config.read_text(encoding="utf-8"))
            except (OSError, yaml.YAMLError):
                return None

    return None


@router.get("/gantt/{execution:path}")
async def chart_gantt(
    execution: str,
    view: str = "dependency",
    color_by: str = "cluster",
    hourly_rate: float = 50.0,
    show_cost_overlay: bool = False,
    input_dir: Path = Depends(get_input_dir),
) -> dict[str, Any]:
    """Generate Gantt chart JSON data.

    Args:
        execution: Execution path.
        view: View mode - "dependency" or "cluster".
        color_by: Color scheme - "cluster", "priority", or "team".
        hourly_rate: Hourly rate for cost calculations.
        show_cost_overlay: Whether to show cost overlay bars.
        input_dir: Injected input directory.

    Returns:
        Plotly chart data and layout.
    """
    from dsm_viewer.schema.columns import build_column_mapping

    from ..charts.gantt import generate_gantt_json

    execution_path = Path(execution)
    tasks_csv = find_tasks_csv(execution_path, input_dir)

    if not tasks_csv:
        return {"error": "No tasks CSV file found for this execution"}

    # Try to find config and build column mapping
    config = _find_config_for_execution(execution_path, input_dir)
    column_mapping = build_column_mapping(config) if config else None

    return generate_gantt_json(
        tasks_csv,
        view=view,
        color_by=color_by,
        column_mapping=column_mapping,
        hourly_rate=hourly_rate,
        show_cost_overlay=show_cost_overlay,
    )


@router.get("/csv/{execution:path}")
async def chart_csv_data(
    execution: str,
    file: str,
    input_dir: Path = Depends(get_input_dir),
) -> dict[str, Any]:
    """Load CSV file and return as JSON for data table.

    Args:
        execution: Execution path.
        file: CSV filename to load.
        input_dir: Injected input directory.

    Returns:
        JSON with columns and data arrays.
    """
    execution_path = Path(execution)

    # Find base path
    base_path = input_dir.parent / execution_path
    if not base_path.exists():
        base_path = input_dir / execution_path

    if not base_path.exists():
        raise HTTPException(status_code=404, detail="Execution path not found")

    # Sanitize filename to prevent path traversal
    safe_file = Path(file).name
    csv_path = base_path / safe_file

    if not csv_path.exists() or csv_path.suffix.lower() != ".csv":
        raise HTTPException(status_code=404, detail=f"CSV file not found: {safe_file}")

    try:
        with csv_path.open(encoding="utf-8") as f:
            reader = csv.DictReader(f)
            columns = reader.fieldnames or []
            data = list(reader)

        return {
            "columns": columns,
            "data": data,
            "total": len(data),
            "filename": safe_file,
        }
    except (OSError, csv.Error) as e:
        raise HTTPException(status_code=500, detail=f"Failed to read CSV: {e!s}") from e


@router.get("/simulation-stats/{execution:path}")
async def chart_simulation_stats(
    execution: str,
    input_dir: Path = Depends(get_input_dir),
) -> dict[str, Any]:
    """Load simulation results and compute summary statistics.

    Reads simulation_results_{slot}.csv files and computes mean, P85,
    standard deviation, and confidence intervals for duration.

    Args:
        execution: Execution path.
        input_dir: Injected input directory.

    Returns:
        JSON with statistics by slot and aggregate metrics.
    """
    import math

    execution_path = Path(execution)

    # Find base path
    base_path = input_dir.parent / execution_path
    if not base_path.exists():
        base_path = input_dir / execution_path

    if not base_path.exists():
        raise HTTPException(status_code=404, detail="Execution path not found")

    # Search in base path and methodology subfolders
    search_paths = [base_path]
    for subdir in sorted(base_path.iterdir()):
        if subdir.is_dir() and not subdir.name.startswith("."):
            search_paths.append(subdir)

    # Find all simulation results CSVs
    slot_stats: list[dict[str, Any]] = []

    for search_path in search_paths:
        for csv_file in sorted(search_path.glob("simulation_results_*.csv")):
            # Extract slot number from filename
            slot_str = csv_file.stem.replace("simulation_results_", "")
            try:
                slot_num = int(slot_str)
            except ValueError:
                continue

            # Read duration values
            durations: list[float] = []
            total_runs = 0
            success_count = 0
            total_reworks = 0

            try:
                with csv_file.open(encoding="utf-8") as f:
                    reader = csv.DictReader(f)
                    for row in reader:
                        total_runs += 1
                        dur = row.get("duration")
                        if dur:
                            try:
                                durations.append(float(dur))
                            except ValueError:
                                pass
                        if row.get("success", "").lower() == "true":
                            success_count += 1
                        try:
                            total_reworks += int(row.get("total_reworks", 0))
                        except ValueError:
                            pass
            except (OSError, csv.Error):
                continue

            if not durations:
                continue

            # Compute statistics
            n = len(durations)
            mean_dur = sum(durations) / n
            sorted_dur = sorted(durations)

            # Percentiles
            p50_idx = int(n * 0.5)
            p85_idx = int(n * 0.85)
            p95_idx = int(n * 0.95)
            p50 = sorted_dur[min(p50_idx, n - 1)]
            p85 = sorted_dur[min(p85_idx, n - 1)]
            p95 = sorted_dur[min(p95_idx, n - 1)]
            min_dur = sorted_dur[0]
            max_dur = sorted_dur[-1]

            # Standard deviation
            variance = sum((x - mean_dur) ** 2 for x in durations) / n
            std_dev = math.sqrt(variance)

            # 95% confidence interval (using z=1.96 for large samples)
            ci_margin = 1.96 * std_dev / math.sqrt(n)
            ci_lower = mean_dur - ci_margin
            ci_upper = mean_dur + ci_margin

            slot_stats.append(
                {
                    "slot": slot_num,
                    "simulation_runs": total_runs,
                    "mean_duration": round(mean_dur, 1),
                    "p50_duration": round(p50, 1),
                    "p85_duration": round(p85, 1),
                    "p95_duration": round(p95, 1),
                    "min_duration": round(min_dur, 1),
                    "max_duration": round(max_dur, 1),
                    "std_deviation": round(std_dev, 1),
                    "ci_95_lower": round(ci_lower, 1),
                    "ci_95_upper": round(ci_upper, 1),
                    "success_rate": round(success_count / total_runs * 100, 1) if total_runs else 0,
                    "avg_reworks": round(total_reworks / total_runs, 2) if total_runs else 0,
                }
            )

        # Only use first search path with results
        if slot_stats:
            break

    if not slot_stats:
        return {"error": "No simulation results found", "slot_stats": []}

    # Sort by slot number
    slot_stats.sort(key=lambda x: x["slot"])

    # Compute aggregate statistics across all slots
    all_means = [s["mean_duration"] for s in slot_stats]
    all_p85s = [s["p85_duration"] for s in slot_stats]

    return {
        "slot_stats": slot_stats,
        "aggregate": {
            "slot_count": len(slot_stats),
            "min_slot": slot_stats[0]["slot"],
            "max_slot": slot_stats[-1]["slot"],
            "fastest_mean": min(all_means),
            "slowest_mean": max(all_means),
            "fastest_p85": min(all_p85s),
            "slowest_p85": max(all_p85s),
        },
    }


@router.get("/cost-analysis/{execution:path}")
async def chart_cost_analysis(
    execution: str,
    slot: str | None = None,
    input_dir: Path = Depends(get_input_dir),
) -> dict[str, Any]:
    """Load cost analysis data for visualization.

    Returns cost data structured for ECharts visualizations including:
    - Slot cost metrics (duration, costs, break-even rates)
    - Discount viability curve (profit probability vs discount %)
    - Waterfall breakdown (duration → hours → labor → fixed → total)

    Args:
        execution: Execution path.
        slot: Optional slot filter.
        input_dir: Injected input directory.

    Returns:
        JSON with cost data for charts.
    """
    from .utils import load_discount_viability, load_json_file

    execution_path = Path(execution)

    # Load cost analysis data
    cost_data = load_json_file(execution_path, "cost_analysis.json", input_dir)
    if not cost_data:
        return {"error": "No cost analysis data found", "slots": {}}

    # Filter by slot if specified
    if slot and slot in cost_data:
        cost_data = {slot: cost_data[slot]}

    # Load discount viability data
    discount_data = load_discount_viability(execution_path, input_dir, slot)

    # Build slot data for charts
    slots_response: dict[str, Any] = {}
    for slot_key, slot_data in cost_data.items():
        # Extract cost metrics (handle nested structure)
        duration = slot_data.get("duration", {})
        cost = slot_data.get("cost", {})
        duration_p50 = duration.get("p50", 0) if isinstance(duration, dict) else 0
        duration_p85 = duration.get("p85", 0) if isinstance(duration, dict) else 0
        duration_p95 = duration.get("p95", 0) if isinstance(duration, dict) else 0
        cost_p50 = cost.get("p50", 0) if isinstance(cost, dict) else 0
        cost_p85 = cost.get("p85", 0) if isinstance(cost, dict) else 0
        cost_p95 = cost.get("p95", 0) if isinstance(cost, dict) else 0

        # Get rate info for waterfall (nested structure)
        costs_config = slot_data.get("costs", {})
        team_config = slot_data.get("team", {})
        labor_rate = costs_config.get("labor_rate_per_hour", 50)
        hours_per_week = team_config.get("hours_per_week_per_dev", 40)
        devs = team_config.get("devs", 1)
        fixed_monthly = costs_config.get("fixed_monthly", 0)

        # Build waterfall data (using P85 values)
        weeks_p85 = duration_p85 / 5 if duration_p85 else 0  # Convert days to weeks
        hours_p85 = weeks_p85 * hours_per_week * devs
        labor_cost_p85 = hours_p85 * labor_rate
        months_p85 = weeks_p85 / 4.33  # Approximate weeks to months
        fixed_cost_p85 = months_p85 * fixed_monthly

        waterfall = [
            {"name": "Duration (days)", "value": round(duration_p85, 1)},
            {"name": "Hours", "value": round(hours_p85, 1)},
            {"name": "Labor Cost", "value": round(labor_cost_p85, 0)},
            {"name": "Fixed Costs", "value": round(fixed_cost_p85, 0)},
            {"name": "Total Cost", "value": round(cost_p85, 0)},
        ]

        # Get break-even rate (nested structure)
        break_even = slot_data.get("break_even_rate", {})
        break_even_val = break_even.get("p50", 0) if isinstance(break_even, dict) else 0

        slots_response[slot_key] = {
            "duration": {
                "p50": round(duration_p50, 1),
                "p85": round(duration_p85, 1),
                "p95": round(duration_p95, 1),
            },
            "cost": {
                "p50": round(cost_p50, 0),
                "p85": round(cost_p85, 0),
                "p95": round(cost_p95, 0),
            },
            "break_even_rate": break_even_val,
            "waterfall": waterfall,
        }

    # Build margin curve from discount viability data
    margin_curve: list[dict[str, Any]] = []
    for disc in sorted(discount_data, key=lambda d: d.get("discount_pct", 0)):
        margin_curve.append(
            {
                "discount_pct": disc.get("discount_pct", 0),
                "effective_rate": disc.get("effective_rate", 0),
                "profit_probability": disc.get("profit_probability", 0),
                "margin_p85": disc.get("margin_p85", 0),
                "margin_pct_p50": disc.get("margin_pct_p50", 0),
                "is_safe": disc.get("is_safe", False),
            }
        )

    # Calculate aggregate metrics
    all_costs = [s["cost"]["p85"] for s in slots_response.values()]
    all_durations = [s["duration"]["p85"] for s in slots_response.values()]

    return {
        "slots": slots_response,
        "margin_curve": margin_curve,
        "aggregate": {
            "slot_count": len(slots_response),
            "min_cost_p85": min(all_costs) if all_costs else 0,
            "max_cost_p85": max(all_costs) if all_costs else 0,
            "min_duration_p85": min(all_durations) if all_durations else 0,
            "max_duration_p85": max(all_durations) if all_durations else 0,
        },
    }
