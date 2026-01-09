"""Team API routes for workload and capacity analysis.

Provides REST API endpoints for team workload visualization and capacity planning.
"""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Any

from fastapi import APIRouter, HTTPException

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/team", tags=["team"])

# These will be set by the app factory
_output_dir: Path | None = None


def configure(output_dir: Path) -> None:
    """Configure the team API with dependencies.

    Args:
        output_dir: Base output directory containing projects.
    """
    global _output_dir
    _output_dir = output_dir


@router.get("/{project_name}/workload")
async def get_team_workload(project_name: str) -> dict[str, Any]:
    """Get workload distribution by team.

    Returns effort breakdown per team (DEV, QA, Design, etc.).
    """
    if _output_dir is None:
        raise HTTPException(status_code=500, detail="Team API not configured")

    try:
        from dsm_viewer.ingestion import ProjectLoader
    except ImportError:
        raise HTTPException(status_code=500, detail="Ingestion module not available") from None

    loader = ProjectLoader(_output_dir)
    project = loader.load_project(project_name)

    if project is None:
        raise HTTPException(status_code=404, detail=f"Project not found: {project_name}")

    if not project.dsm_data:
        raise HTTPException(
            status_code=404, detail=f"No DSM Planning data for project: {project_name}"
        )

    return _build_workload_data(project)


@router.get("/{project_name}/capacity")
async def get_team_capacity(project_name: str) -> dict[str, Any]:
    """Get team capacity analysis.

    Compares estimated effort with team capacity from cost analysis.
    """
    if _output_dir is None:
        raise HTTPException(status_code=500, detail="Team API not configured")

    try:
        from dsm_viewer.ingestion import ProjectLoader
    except ImportError:
        raise HTTPException(status_code=500, detail="Ingestion module not available") from None

    loader = ProjectLoader(_output_dir)
    project = loader.load_project(project_name)

    if project is None:
        raise HTTPException(status_code=404, detail=f"Project not found: {project_name}")

    return _build_capacity_data(project)


@router.get("/{project_name}/task-distribution")
async def get_task_distribution(project_name: str) -> dict[str, Any]:
    """Get task distribution by status and priority.

    Returns breakdown of tasks by status, priority, and team.
    """
    if _output_dir is None:
        raise HTTPException(status_code=500, detail="Team API not configured")

    try:
        from dsm_viewer.ingestion import ProjectLoader
    except ImportError:
        raise HTTPException(status_code=500, detail="Ingestion module not available") from None

    loader = ProjectLoader(_output_dir)
    project = loader.load_project(project_name)

    if project is None:
        raise HTTPException(status_code=404, detail=f"Project not found: {project_name}")

    if not project.dsm_data:
        raise HTTPException(
            status_code=404, detail=f"No DSM Planning data for project: {project_name}"
        )

    return _build_task_distribution(project)


def _build_workload_data(project: Any) -> dict[str, Any]:
    """Build workload distribution data from DSM Planning."""
    dsm = project.dsm_data
    tasks = dsm.tasks

    # Group tasks by team
    team_workload: dict[str, dict[str, Any]] = {}
    total_effort = 0.0

    for task in tasks:
        team = task.team or "Unassigned"
        effort = task.pert_expected

        if team not in team_workload:
            team_workload[team] = {
                "team": team,
                "task_count": 0,
                "effort_days": 0.0,
                "tasks": [],
            }

        team_workload[team]["task_count"] += 1
        team_workload[team]["effort_days"] += effort
        team_workload[team]["tasks"].append(
            {
                "id": task.id,
                "name": task.name,
                "effort": round(effort, 2),
            }
        )
        total_effort += effort

    # Calculate percentages and format for charts
    workload_data: list[dict[str, Any]] = []
    for team, data in sorted(team_workload.items()):
        percentage = (data["effort_days"] / total_effort * 100) if total_effort > 0 else 0
        workload_data.append(
            {
                "team": team,
                "task_count": data["task_count"],
                "effort_days": round(data["effort_days"], 2),
                "effort_percentage": round(percentage, 1),
                "color": _get_team_color(team),
            }
        )

    # Sort by effort (highest first)
    workload_data.sort(key=lambda x: -x["effort_days"])

    return {
        "teams": workload_data,
        "total_tasks": len(tasks),
        "total_effort_days": round(total_effort, 2),
        "total_effort_hours": round(total_effort * 8, 2),  # 8 hours per day
    }


def _build_capacity_data(project: Any) -> dict[str, Any]:
    """Build capacity analysis from DSM Planning and DACU data."""
    result: dict[str, Any] = {
        "has_capacity_data": False,
        "estimated_effort_days": 0.0,
        "estimated_effort_hours": 0.0,
        "team_config": None,
        "capacity_analysis": None,
    }

    # Get estimated effort from DSM Planning
    if project.dsm_data:
        total_effort = project.dsm_data.total_pert_expected
        variance = sum(t.pert_variance for t in project.dsm_data.tasks)
        std_dev = variance**0.5

        result["estimated_effort_days"] = round(total_effort, 2)
        result["estimated_effort_hours"] = round(total_effort * 8, 2)
        result["effort_std_dev_days"] = round(std_dev, 2)

    # Get team configuration from DACU
    if project.dacu_data and project.dacu_data.cost_analysis:
        first_slot = next(iter(project.dacu_data.cost_analysis.values()), None)
        if first_slot:
            team_config = first_slot.team
            result["has_capacity_data"] = True
            result["team_config"] = {
                "devs": team_config.devs,
                "hours_per_week_per_dev": team_config.hours_per_week_per_dev,
                "focus_factor": team_config.focus_factor,
                "effective_hours_per_week": round(
                    team_config.devs
                    * team_config.hours_per_week_per_dev
                    * team_config.focus_factor,
                    2,
                ),
            }

            # Calculate capacity analysis
            effective_hours_per_week = (
                team_config.devs * team_config.hours_per_week_per_dev * team_config.focus_factor
            )
            estimated_hours = result["estimated_effort_hours"]

            if effective_hours_per_week > 0:
                weeks_needed = estimated_hours / effective_hours_per_week
                result["capacity_analysis"] = {
                    "weeks_needed_p50": round(weeks_needed, 1),
                    "weeks_needed_p85": round(weeks_needed * 1.3, 1),  # +30% buffer
                    "months_needed_p50": round(weeks_needed / 4.33, 1),
                    "months_needed_p85": round((weeks_needed * 1.3) / 4.33, 1),
                    "utilization_percentage": round(
                        min(100, (estimated_hours / (effective_hours_per_week * 12)) * 100), 1
                    ),  # 12 weeks as baseline
                }

    return result


def _build_task_distribution(project: Any) -> dict[str, Any]:
    """Build task distribution by status and priority."""
    dsm = project.dsm_data
    tasks = dsm.tasks

    # Group by status
    by_status: dict[str, int] = {}
    for task in tasks:
        status = task.status.value if hasattr(task.status, "value") else str(task.status)
        by_status[status] = by_status.get(status, 0) + 1

    # Group by priority
    by_priority: dict[str, int] = {}
    for task in tasks:
        priority = task.priority.value if hasattr(task.priority, "value") else str(task.priority)
        by_priority[priority] = by_priority.get(priority, 0) + 1

    # Group by team and status for heatmap
    team_status: dict[str, dict[str, int]] = {}
    for task in tasks:
        team = task.team or "Unassigned"
        status = task.status.value if hasattr(task.status, "value") else str(task.status)

        if team not in team_status:
            team_status[team] = {}
        team_status[team][status] = team_status[team].get(status, 0) + 1

    return {
        "total_tasks": len(tasks),
        "by_status": [
            {"status": k, "count": v, "color": _get_status_color(k)}
            for k, v in sorted(by_status.items())
        ],
        "by_priority": [
            {"priority": k, "count": v, "color": _get_priority_color(k)}
            for k, v in sorted(by_priority.items())
        ],
        "team_status_matrix": [
            {"team": team, **statuses} for team, statuses in sorted(team_status.items())
        ],
    }


def _get_team_color(team: str | None) -> str:
    """Get color for a team assignment."""
    colors = {
        "DEV": "#3b82f6",  # Blue
        "QA": "#10b981",  # Green
        "Design": "#f59e0b",  # Amber
        "DevOps": "#8b5cf6",  # Purple
        "PM": "#ec4899",  # Pink
        "UX": "#06b6d4",  # Cyan
        "Backend": "#6366f1",  # Indigo
        "Frontend": "#14b8a6",  # Teal
    }
    return colors.get(team or "", "#6b7280")  # Gray default


def _get_status_color(status: str) -> str:
    """Get color for task status."""
    colors = {
        "PENDING": "#6b7280",  # Gray
        "IN_PROGRESS": "#3b82f6",  # Blue
        "COMPLETED": "#10b981",  # Green
        "BLOCKED": "#ef4444",  # Red
    }
    return colors.get(status, "#6b7280")


def _get_priority_color(priority: str) -> str:
    """Get color for task priority."""
    colors = {
        "High": "#ef4444",  # Red
        "Medium": "#f59e0b",  # Amber
        "Low": "#10b981",  # Green
    }
    return colors.get(priority, "#6b7280")
