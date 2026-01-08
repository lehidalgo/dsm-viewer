"""Chart API routes for DSM Planning web dashboard.

Provides JSON API endpoints for charts and data tables.
"""

from __future__ import annotations

import csv
from pathlib import Path
from typing import Any

from fastapi import APIRouter

router = APIRouter(prefix="/api/chart", tags=["charts"])

# These will be set by the app factory
_output_dir: Path | None = None


def configure(output_dir: Path) -> None:
    """Configure the chart API router with dependencies.

    Args:
        output_dir: Base output directory.
    """
    global _output_dir
    _output_dir = output_dir


def _find_tasks_csv(execution_path: Path) -> Path | None:
    """Find the tasks CSV file for an execution."""
    if _output_dir is None:
        return None

    base_path = _output_dir.parent / execution_path
    if not base_path.exists():
        base_path = _output_dir / execution_path

    if not base_path.exists():
        return None

    # Look for the 03_tasks_input.csv file
    tasks_csv = base_path / "03_tasks_input.csv"
    if tasks_csv.exists():
        return tasks_csv

    # Try other naming conventions
    for pattern in ["*tasks*.csv", "*input*.csv"]:
        matches = list(base_path.glob(pattern))
        if matches:
            return matches[0]

    return None


def _find_config_for_execution(execution_path: Path) -> dict[str, Any] | None:
    """Find and load config YAML for an execution."""
    if _output_dir is None:
        return None

    # Try to find config in execution directory or parent
    base_path = _output_dir.parent / execution_path
    if not base_path.exists():
        base_path = _output_dir / execution_path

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
        project_config = _output_dir.parent / "config" / f"{project_name}.yaml"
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
) -> dict[str, Any]:
    """Generate Gantt chart JSON data.

    Args:
        execution: Execution path.
        view: View mode - "dependency" or "cluster".
        color_by: Color scheme - "cluster", "priority", or "team".
        hourly_rate: Hourly rate for cost calculations.
        show_cost_overlay: Whether to show cost overlay bars.

    Returns:
        Plotly chart data and layout.
    """
    from dsm_viewer.schema.columns import build_column_mapping

    from ..charts.gantt import generate_gantt_json

    execution_path = Path(execution)
    tasks_csv = _find_tasks_csv(execution_path)

    if not tasks_csv:
        return {"error": "No tasks CSV file found for this execution"}

    # Try to find config and build column mapping
    config = _find_config_for_execution(execution_path)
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
async def chart_csv_data(execution: str, file: str) -> dict[str, Any]:
    """Load CSV file and return as JSON for data table.

    Args:
        execution: Execution path.
        file: CSV filename to load.

    Returns:
        JSON with columns and data arrays.
    """
    if _output_dir is None:
        return {"error": "Dashboard not configured"}

    execution_path = Path(execution)

    # Find base path
    base_path = _output_dir.parent / execution_path
    if not base_path.exists():
        base_path = _output_dir / execution_path

    if not base_path.exists():
        return {"error": "Execution path not found"}

    # Sanitize filename to prevent path traversal
    safe_file = Path(file).name
    csv_path = base_path / safe_file

    if not csv_path.exists() or csv_path.suffix.lower() != ".csv":
        return {"error": f"CSV file not found: {safe_file}"}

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
        return {"error": f"Failed to read CSV: {e!s}"}
