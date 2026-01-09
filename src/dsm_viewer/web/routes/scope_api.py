"""Scope API routes for hierarchical project data.

Provides REST API endpoints for feature hierarchy and scope visualization data.
"""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Any

from fastapi import APIRouter, HTTPException

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/scope", tags=["scope"])

# These will be set by the app factory
_output_dir: Path | None = None


def configure(output_dir: Path) -> None:
    """Configure the scope API with dependencies.

    Args:
        output_dir: Base output directory containing projects.
    """
    global _output_dir
    _output_dir = output_dir


@router.get("/{project_name}/hierarchy")
async def get_scope_hierarchy(project_name: str) -> dict[str, Any]:
    """Get hierarchical scope data for sunburst visualization.

    Returns a tree structure: Project -> Features -> Stories -> Tasks
    """
    if _output_dir is None:
        raise HTTPException(status_code=500, detail="Scope API not configured")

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

    dsm = project.dsm_data

    # Build hierarchy: Project -> Features -> Stories -> Tasks
    # First, create lookup maps
    story_to_feature: dict[str, str] = {}
    task_to_story: dict[str, str] = {}

    for story in dsm.stories:
        story_to_feature[story.id] = story.feature_id

    for task in dsm.tasks:
        task_to_story[task.id] = task.story_id

    # Group tasks by story
    tasks_by_story: dict[str, list[dict[str, Any]]] = {}
    for task in dsm.tasks:
        story_id = task.story_id
        if story_id not in tasks_by_story:
            tasks_by_story[story_id] = []
        task_name = task.name
        # Use team as a proxy for coloring tasks
        team_color = _get_team_color(task.team)
        tasks_by_story[story_id].append(
            {
                "name": task_name[:40] + "..." if len(task_name) > 40 else task_name,
                "value": task.pert_expected,
                "itemStyle": {"color": team_color},
                "task_id": task.id,
                "team": task.team,
                "pert": task.pert_expected,
            }
        )

    # Group stories by feature
    stories_by_feature: dict[str, list[dict[str, Any]]] = {}
    for story in dsm.stories:
        feature_id = story.feature_id
        if feature_id not in stories_by_feature:
            stories_by_feature[feature_id] = []

        story_tasks = tasks_by_story.get(story.id, [])
        story_value = sum(t["value"] for t in story_tasks) if story_tasks else 1

        stories_by_feature[feature_id].append(
            {
                "name": story.title[:35] + "..." if len(story.title) > 35 else story.title,
                "value": story_value,
                "children": story_tasks,
                "story_id": story.id,
            }
        )

    # Build feature nodes
    feature_children: list[dict[str, Any]] = []
    for feature in dsm.features:
        feature_stories = stories_by_feature.get(feature.id, [])
        feature_value = sum(s["value"] for s in feature_stories) if feature_stories else 1
        feature_name = feature.name

        feature_node = {
            "name": feature_name[:30] + "..." if len(feature_name) > 30 else feature_name,
            "value": feature_value,
            "children": feature_stories,
            "feature_id": feature.id,
            "is_mvp": feature.is_mvp,
            "itemStyle": {"color": "#22c55e" if feature.is_mvp else "#64748b"},
        }
        feature_children.append(feature_node)

    # Sort features: MVP first, then by value
    feature_children.sort(key=lambda f: (not f.get("is_mvp", False), -f["value"]))

    hierarchy = {
        "name": project.info.name,
        "children": feature_children,
        "value": sum(f["value"] for f in feature_children),
    }

    return {
        "hierarchy": hierarchy,
        "summary": {
            "feature_count": len(dsm.features),
            "mvp_count": len(dsm.mvp_features),
            "story_count": len(dsm.stories),
            "task_count": len(dsm.tasks),
            "total_pert_days": dsm.total_pert_expected,
        },
    }


@router.get("/{project_name}/features")
async def get_features_detail(project_name: str) -> dict[str, Any]:
    """Get detailed feature breakdown with effort distribution."""
    if _output_dir is None:
        raise HTTPException(status_code=500, detail="Scope API not configured")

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

    dsm = project.dsm_data

    # Calculate effort per feature
    task_effort_by_story: dict[str, float] = {}
    for task in dsm.tasks:
        story_id = task.story_id
        task_effort_by_story[story_id] = task_effort_by_story.get(story_id, 0) + task.pert_expected

    story_effort_by_feature: dict[str, float] = {}
    story_count_by_feature: dict[str, int] = {}
    for story in dsm.stories:
        feature_id = story.feature_id
        story_effort_by_feature[feature_id] = story_effort_by_feature.get(
            feature_id, 0
        ) + task_effort_by_story.get(story.id, 0)
        story_count_by_feature[feature_id] = story_count_by_feature.get(feature_id, 0) + 1

    features: list[dict[str, Any]] = []
    total_effort = dsm.total_pert_expected

    for feature in dsm.features:
        effort = story_effort_by_feature.get(feature.id, 0)
        features.append(
            {
                "id": feature.id,
                "title": feature.name,
                "description": feature.value_description,
                "is_mvp": feature.is_mvp,
                "story_count": story_count_by_feature.get(feature.id, 0),
                "effort_days": effort,
                "effort_pct": (effort / total_effort * 100) if total_effort > 0 else 0,
            }
        )

    # Sort by effort descending (cast to float for mypy)
    features.sort(key=lambda f: float(str(f["effort_days"])), reverse=True)

    return {
        "features": features,
        "total_effort": total_effort,
        "mvp_effort": sum(f["effort_days"] for f in features if f["is_mvp"]),
    }


def _get_team_color(team: str | None) -> str:
    """Get color for a team assignment."""
    team_colors = {
        "dev": "#3b82f6",  # Blue
        "qa": "#22c55e",  # Green
        "design": "#8b5cf6",  # Purple
        "devops": "#f59e0b",  # Amber
        "pm": "#ec4899",  # Pink
        "data": "#06b6d4",  # Cyan
    }
    if not team:
        return "#94a3b8"  # Default gray
    return team_colors.get(team.lower(), "#64748b")
