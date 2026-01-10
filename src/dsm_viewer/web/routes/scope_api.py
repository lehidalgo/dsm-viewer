"""Scope API routes for hierarchical project data.

Provides REST API endpoints for feature hierarchy and scope visualization data.
"""

from __future__ import annotations

import logging
from typing import Any

from fastapi import APIRouter, Depends

from dsm_viewer.ingestion import ProjectLoader

from ..dependencies import get_loader, get_project, require_dsm_data

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/scope", tags=["scope"])


@router.get("/{project_name}/hierarchy")
async def get_scope_hierarchy(
    project_name: str,
    loader: ProjectLoader = Depends(get_loader),
) -> dict[str, Any]:
    """Get hierarchical scope data for sunburst visualization.

    Returns a tree structure: Project -> Features -> Stories -> Tasks
    """
    project = get_project(project_name)
    dsm = require_dsm_data(project)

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
async def get_features_detail(
    project_name: str,
    loader: ProjectLoader = Depends(get_loader),
) -> dict[str, Any]:
    """Get detailed feature breakdown with effort distribution."""
    project = get_project(project_name)
    dsm = require_dsm_data(project)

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


@router.get("/{project_name}/stakeholder")
async def get_stakeholder_scope(
    project_name: str,
    loader: ProjectLoader = Depends(get_loader),
) -> dict[str, Any]:
    """Get stakeholder-focused scope data for executive view.

    Returns MVP vs Future breakdown, business capabilities, and effort ranking.
    """
    project = get_project(project_name)
    dsm = require_dsm_data(project)

    # Calculate effort per feature
    task_effort_by_story: dict[str, float] = {}
    for task in dsm.tasks:
        story_id = task.story_id
        task_effort_by_story[story_id] = task_effort_by_story.get(story_id, 0) + task.pert_expected

    story_effort_by_feature: dict[str, float] = {}
    story_count_by_feature: dict[str, int] = {}
    stories_by_feature: dict[str, list[dict[str, Any]]] = {}

    for story in dsm.stories:
        feature_id = story.feature_id
        effort = task_effort_by_story.get(story.id, 0)
        story_effort_by_feature[feature_id] = story_effort_by_feature.get(feature_id, 0) + effort
        story_count_by_feature[feature_id] = story_count_by_feature.get(feature_id, 0) + 1

        # Track stories by feature for MoSCoW breakdown
        if feature_id not in stories_by_feature:
            stories_by_feature[feature_id] = []
        stories_by_feature[feature_id].append(
            {
                "id": story.id,
                "title": story.title,
                "priority": story.priority,  # MoSCoW: Must/Should/Could/Won't
                "effort_days": effort,
            }
        )

    total_effort = dsm.total_pert_expected

    # Build feature data with capabilities
    mvp_features: list[dict[str, Any]] = []
    future_features: list[dict[str, Any]] = []

    for feature in dsm.features:
        effort = story_effort_by_feature.get(feature.id, 0)
        feature_stories = stories_by_feature.get(feature.id, [])

        # Count MoSCoW priorities
        must_count = sum(1 for s in feature_stories if s["priority"] == "Must")
        should_count = sum(1 for s in feature_stories if s["priority"] == "Should")
        could_count = sum(1 for s in feature_stories if s["priority"] == "Could")

        feature_data = {
            "id": feature.id,
            "name": feature.name,
            "value_description": feature.value_description or "",
            "business_priority": feature.business_priority.value
            if feature.business_priority
            else "Medium",
            "is_mvp": feature.is_mvp,
            "effort_days": effort,
            "effort_pct": (effort / total_effort * 100) if total_effort > 0 else 0,
            "story_count": story_count_by_feature.get(feature.id, 0),
            "moscow": {
                "must": must_count,
                "should": should_count,
                "could": could_count,
            },
        }

        if feature.is_mvp:
            mvp_features.append(feature_data)
        else:
            future_features.append(feature_data)

    # Sort by effort descending
    mvp_features.sort(key=lambda f: f["effort_days"], reverse=True)
    future_features.sort(key=lambda f: f["effort_days"], reverse=True)

    # Calculate totals
    mvp_effort = sum(f["effort_days"] for f in mvp_features)
    future_effort = sum(f["effort_days"] for f in future_features)

    # Business capabilities (all features sorted by priority then effort)
    all_features = mvp_features + future_features
    priority_order = {"High": 0, "Medium": 1, "Low": 2}
    capabilities = sorted(
        all_features,
        key=lambda f: (priority_order.get(f["business_priority"], 1), -f["effort_days"]),
    )

    return {
        "summary": {
            "total_features": len(dsm.features),
            "mvp_features": len(mvp_features),
            "future_features": len(future_features),
            "total_effort_days": total_effort,
            "mvp_effort_days": mvp_effort,
            "future_effort_days": future_effort,
            "mvp_effort_pct": (mvp_effort / total_effort * 100) if total_effort > 0 else 0,
        },
        "mvp_features": mvp_features,
        "future_features": future_features,
        "capabilities": capabilities,
    }


@router.get("/{project_name}/feature/{feature_id}")
async def get_feature_detail(
    project_name: str,
    feature_id: str,
    loader: ProjectLoader = Depends(get_loader),
) -> dict[str, Any]:
    """Get detailed feature report with all stories and tasks.

    Returns complete feature breakdown for modal drill-down.
    """
    project = get_project(project_name)
    dsm = require_dsm_data(project)

    # Find the feature
    feature = next((f for f in dsm.features if f.id == feature_id), None)
    if not feature:
        return {"error": f"Feature not found: {feature_id}"}

    # Get all stories for this feature
    feature_stories = [s for s in dsm.stories if s.feature_id == feature_id]

    # Get all tasks grouped by story
    tasks_by_story: dict[str, list[dict[str, Any]]] = {}
    for task in dsm.tasks:
        if task.story_id not in tasks_by_story:
            tasks_by_story[task.story_id] = []
        tasks_by_story[task.story_id].append(
            {
                "id": task.id,
                "name": task.name,
                "team": task.team or "",
                "status": task.status.value if task.status else "PENDING",
                "optimistic": task.optimistic,
                "most_likely": task.most_likely,
                "pessimistic": task.pessimistic,
                "pert_expected": task.pert_expected,
                "pert_variance": task.pert_variance,
                "priority": task.priority.value if task.priority else "Medium",
                "feedbacks": task.feedbacks or [],
                "feed_forwards": task.feed_forwards or [],
                "rework_probability": task.rework_probability,
                "research_reference": task.research_reference or "",
                "persona_id": task.persona_id or "",
            }
        )

    # Build story details with tasks
    stories_detail: list[dict[str, Any]] = []
    total_effort = 0.0

    for story in feature_stories:
        story_tasks = tasks_by_story.get(story.id, [])
        story_effort = sum(t["pert_expected"] for t in story_tasks)
        total_effort += story_effort

        stories_detail.append(
            {
                "id": story.id,
                "title": story.title,
                "priority": story.priority,  # MoSCoW
                "acceptance_criteria": story.acceptance_criteria or "",
                "user_story": story.user_story or "",
                "story_points": story.story_points,
                "status": story.status or "",
                "invest_score": story.invest_score,
                "persona_id": story.persona_id or "",
                "dependencies": story.dependencies or [],
                "effort_days": story_effort,
                "task_count": len(story_tasks),
                "tasks": story_tasks,
            }
        )

    # Sort stories by priority (Must first) then by effort
    priority_order = {"Must": 0, "Should": 1, "Could": 2, "Won't": 3}
    stories_detail.sort(key=lambda s: (priority_order.get(s["priority"], 2), -s["effort_days"]))

    # Calculate totals
    total_project_effort = dsm.total_pert_expected
    must_effort = sum(s["effort_days"] for s in stories_detail if s["priority"] == "Must")
    should_effort = sum(s["effort_days"] for s in stories_detail if s["priority"] == "Should")
    could_effort = sum(s["effort_days"] for s in stories_detail if s["priority"] == "Could")

    return {
        "feature": {
            "id": feature.id,
            "name": feature.name,
            "project": feature.project or "",
            "value_description": feature.value_description or "",
            "kpis": feature.kpis or "",
            "expected_roi": feature.expected_roi or "",
            "business_priority": feature.business_priority.value
            if feature.business_priority
            else "Medium",
            "is_mvp": feature.is_mvp,
            "target_personas": feature.target_personas or [],
        },
        "summary": {
            "story_count": len(stories_detail),
            "task_count": sum(s["task_count"] for s in stories_detail),
            "total_effort_days": total_effort,
            "effort_pct": (total_effort / total_project_effort * 100)
            if total_project_effort > 0
            else 0,
            "must_effort": must_effort,
            "should_effort": should_effort,
            "could_effort": could_effort,
        },
        "stories": stories_detail,
    }
