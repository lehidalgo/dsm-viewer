"""Risk API routes for dependency and feedback loop analysis.

Provides REST API endpoints for DSM network visualization and risk metrics.
"""

from __future__ import annotations

import logging
from typing import Any

from fastapi import APIRouter, Depends, HTTPException

from dsm_viewer.ingestion import DACUData, DSMPlanningData, ProjectLoader

from ..dependencies import get_loader, get_project
from .risk_helpers import (
    build_ai_guardrails,
    build_critical_risks,
    build_mitigation_milestones,
    build_privacy_controls,
    build_raid_items,
    calculate_risk_metrics,
    determine_overall_risk_level,
    get_risk_summary_text,
)

logger = logging.getLogger(__name__)

# Configuration constants
MAX_FEEDBACK_TASKS_DISPLAY = 20  # Maximum feedback tasks to return in API response
NODE_SIZE_BASE = 10  # Base size for network graph nodes
NODE_SIZE_MAX_BONUS = 30  # Maximum additional size based on connections
NODE_SIZE_MULTIPLIER = 3  # Size increase per connection

# Graph color scheme (Tailwind CSS palette)
COLOR_EDGE_FEEDFORWARD = "#94a3b8"  # slate-400 - normal dependencies
COLOR_EDGE_FEEDBACK = "#ef4444"  # red-500 - feedback loops (risk)
COLOR_NODE_LEAF = "#22c55e"  # green-500 - leaf nodes (no dependencies)
COLOR_NODE_DEPS = "#3b82f6"  # blue-500 - nodes with dependencies
COLOR_NODE_FEEDBACK = "#ef4444"  # red-500 - nodes involved in feedback

router = APIRouter(prefix="/api/risk", tags=["risk"])


@router.get("/{project_name}/network")
async def get_dependency_network(
    project_name: str,
    loader: ProjectLoader = Depends(get_loader),
) -> dict[str, Any]:
    """Get task dependency network for graph visualization.

    Returns nodes (tasks) and edges (dependencies) for ECharts graph.
    """
    project = get_project(project_name)

    # Prefer DACU data for richer dependency info, fall back to DSM Planning
    if project.dacu_data:
        return _build_network_from_dacu(project.dacu_data)
    elif project.dsm_data:
        return _build_network_from_dsm(project.dsm_data)
    else:
        raise HTTPException(
            status_code=404, detail=f"No dependency data for project: {project_name}"
        )


@router.get("/{project_name}/feedback-loops")
async def get_feedback_loops(
    project_name: str,
    loader: ProjectLoader = Depends(get_loader),
) -> dict[str, Any]:
    """Get detailed feedback loop analysis.

    Returns tasks involved in feedback loops and their risk metrics.
    """
    project = get_project(project_name)

    if project.dacu_data:
        return _analyze_feedback_loops_dacu(project.dacu_data)
    elif project.dsm_data:
        return _analyze_feedback_loops_dsm(project.dsm_data)
    else:
        raise HTTPException(
            status_code=404, detail=f"No dependency data for project: {project_name}"
        )


@router.get("/{project_name}/risk-metrics")
async def get_risk_metrics(
    project_name: str,
    loader: ProjectLoader = Depends(get_loader),
) -> dict[str, Any]:
    """Get aggregated risk metrics for the project."""
    project = get_project(project_name)

    metrics: dict[str, Any] = {
        "has_dacu": project.info.has_dacu,
        "has_dsm": project.info.has_dsm_planning,
    }

    if project.dacu_data:
        stats = project.dacu_data.dsm_graph.stats
        nodes = project.dacu_data.dsm_graph.nodes

        # Count high-risk nodes (those with feedback)
        feedback_nodes = [n for n in nodes if n.is_feedback]
        # Feedforward = total - feedback
        feedforward_count = stats.total_dependencies - stats.feedback_loops

        metrics.update(
            {
                "total_tasks": len(nodes),
                "total_dependencies": stats.total_dependencies,
                "feedforward_count": feedforward_count,
                "feedback_count": stats.feedback_loops,
                "cluster_count": stats.clusters_count,
                "coupling_density": stats.coupling_density,
                "high_risk_tasks": len(feedback_nodes),
                "risk_percentage": (len(feedback_nodes) / len(nodes) * 100 if nodes else 0),
            }
        )

    elif project.dsm_data:
        tasks = project.dsm_data.tasks
        total_feedforward = sum(len(t.feed_forwards) for t in tasks)
        total_feedback = sum(len(t.feedbacks) for t in tasks)
        feedback_tasks = [t for t in tasks if t.feedbacks]

        metrics.update(
            {
                "total_tasks": len(tasks),
                "total_dependencies": total_feedforward + total_feedback,
                "feedforward_count": total_feedforward,
                "feedback_count": total_feedback,
                "cluster_count": 0,  # Not available in DSM Planning data
                "coupling_density": 0.0,
                "high_risk_tasks": len(feedback_tasks),
                "risk_percentage": (len(feedback_tasks) / len(tasks) * 100 if tasks else 0),
            }
        )

    return metrics


@router.get("/{project_name}/stakeholder-summary")
async def get_stakeholder_summary(
    project_name: str,
    loader: ProjectLoader = Depends(get_loader),
) -> dict[str, Any]:
    """Get stakeholder-focused risk summary.

    Returns data for the stakeholder view including:
    - Critical risks with traffic light status
    - RAID register items
    - Privacy/AI guardrail status
    - Mitigation milestones
    - Risk scorecards
    """
    project = get_project(project_name)

    # Calculate risk metrics first
    risk_metrics = calculate_risk_metrics(project)

    # Determine overall risk level
    overall_risk_level = determine_overall_risk_level(risk_metrics)

    # Build critical risks from feedback analysis
    critical_risks = build_critical_risks(project, risk_metrics)

    # Build RAID items from questions
    raid_items = build_raid_items(project)

    # Build privacy controls status (from metrics if available)
    privacy_controls = build_privacy_controls(project)

    # Build AI guardrails status
    ai_guardrails = build_ai_guardrails(project)

    # Build mitigation milestones
    mitigation_milestones = build_mitigation_milestones(project, critical_risks)

    return {
        "overall_risk_level": overall_risk_level,
        "risk_summary": get_risk_summary_text(overall_risk_level, risk_metrics),
        "critical_risks": critical_risks,
        "raid_items": raid_items,
        "privacy_controls": privacy_controls,
        "ai_guardrails": ai_guardrails,
        "mitigation_milestones": mitigation_milestones,
        "risk_metrics": risk_metrics,
    }


def _build_network_from_dacu(dacu: DACUData) -> dict[str, Any]:
    """Build network graph data from DACU analysis."""
    nodes = dacu.dsm_graph.nodes
    stats = dacu.dsm_graph.stats

    # Build node list
    graph_nodes: list[dict[str, Any]] = []
    node_index: dict[str, int] = {}

    for i, node in enumerate(nodes):
        node_index[node.id] = i

        # Determine node category based on risk
        if node.is_feedback:
            category = 2  # High risk (feedback)
        elif node.out_edges:
            category = 1  # Has dependencies
        else:
            category = 0  # Leaf node

        # Size based on number of connections
        connection_count = len(node.out_edges) + len(node.in_edges)
        node_size = NODE_SIZE_BASE + min(
            connection_count * NODE_SIZE_MULTIPLIER, NODE_SIZE_MAX_BONUS
        )

        graph_nodes.append(
            {
                "id": str(i),
                "name": _truncate(node.id, 25),
                "full_name": node.id,
                "category": category,
                "symbolSize": node_size,
                "cluster": node.cluster or "Unclustered",
                "out_count": len(node.out_edges),
                "in_count": len(node.in_edges),
                "is_feedback": node.is_feedback,
            }
        )

    # Build edge list
    graph_edges: list[dict[str, Any]] = []
    for node in nodes:
        source_idx = node_index.get(node.id)
        if source_idx is None:
            continue

        for out_edge in node.out_edges:
            target_idx = node_index.get(out_edge)
            if target_idx is not None:
                graph_edges.append(
                    {
                        "source": str(source_idx),
                        "target": str(target_idx),
                        "lineStyle": {"color": COLOR_EDGE_FEEDFORWARD, "width": 1},
                    }
                )

        # Feedback edges (in_edges that create cycles)
        for in_edge in node.in_edges:
            # Only add if this creates a feedback loop (bidirectional)
            if in_edge in node.out_edges:
                continue  # Already added as out_edge
            source_from_idx = node_index.get(in_edge)
            if source_from_idx is not None:
                graph_edges.append(
                    {
                        "source": str(source_from_idx),
                        "target": str(source_idx),
                        "lineStyle": {"color": COLOR_EDGE_FEEDBACK, "width": 2},
                        "is_feedback": True,
                    }
                )

    return {
        "nodes": graph_nodes,
        "edges": graph_edges,
        "categories": [
            {"name": "Leaf Node", "itemStyle": {"color": COLOR_NODE_LEAF}},
            {"name": "Has Dependencies", "itemStyle": {"color": COLOR_NODE_DEPS}},
            {"name": "Feedback Risk", "itemStyle": {"color": COLOR_NODE_FEEDBACK}},
        ],
        "stats": {
            "node_count": len(graph_nodes),
            "edge_count": len(graph_edges),
            "feedback_count": stats.feedback_loops,
            "cluster_count": stats.clusters_count,
            "coupling_density": stats.coupling_density,
        },
    }


def _build_network_from_dsm(dsm: DSMPlanningData) -> dict[str, Any]:
    """Build network graph data from DSM Planning tasks."""
    tasks = dsm.tasks

    # Build task ID to index mapping
    task_index: dict[str, int] = {}
    graph_nodes: list[dict[str, Any]] = []

    for i, task in enumerate(tasks):
        task_index[task.id] = i

        # Determine category
        has_feedback = bool(task.feedbacks)
        has_deps = bool(task.feed_forwards)

        if has_feedback:
            category = 2
        elif has_deps:
            category = 1
        else:
            category = 0

        connection_count = len(task.feed_forwards) + len(task.feedbacks)
        node_size = NODE_SIZE_BASE + min(
            connection_count * NODE_SIZE_MULTIPLIER, NODE_SIZE_MAX_BONUS
        )

        graph_nodes.append(
            {
                "id": str(i),
                "name": _truncate(task.name, 25),
                "full_name": task.name,
                "task_id": task.id,
                "category": category,
                "symbolSize": node_size,
                "out_count": len(task.feed_forwards),
                "in_count": len(task.feedbacks),
                "is_feedback": has_feedback,
                "pert": task.pert_expected,
            }
        )

    # Build edges
    graph_edges: list[dict[str, Any]] = []
    feedback_count = 0

    for task in tasks:
        source_idx = task_index.get(task.id)
        if source_idx is None:
            continue

        # Feedforward edges
        for dep_id in task.feed_forwards:
            target_idx = task_index.get(dep_id)
            if target_idx is not None:
                graph_edges.append(
                    {
                        "source": str(source_idx),
                        "target": str(target_idx),
                        "lineStyle": {"color": COLOR_EDGE_FEEDFORWARD, "width": 1},
                    }
                )

        # Feedback edges
        for dep_id in task.feedbacks:
            target_idx = task_index.get(dep_id)
            if target_idx is not None:
                graph_edges.append(
                    {
                        "source": str(source_idx),
                        "target": str(target_idx),
                        "lineStyle": {"color": COLOR_EDGE_FEEDBACK, "width": 2},
                        "is_feedback": True,
                    }
                )
                feedback_count += 1

    return {
        "nodes": graph_nodes,
        "edges": graph_edges,
        "categories": [
            {"name": "Leaf Node", "itemStyle": {"color": COLOR_NODE_LEAF}},
            {"name": "Has Dependencies", "itemStyle": {"color": COLOR_NODE_DEPS}},
            {"name": "Feedback Risk", "itemStyle": {"color": COLOR_NODE_FEEDBACK}},
        ],
        "stats": {
            "node_count": len(graph_nodes),
            "edge_count": len(graph_edges),
            "feedback_count": feedback_count,
            "cluster_count": 0,
            "coupling_density": 0.0,
        },
    }


def _analyze_feedback_loops_dacu(dacu: DACUData) -> dict[str, Any]:
    """Analyze feedback loops from DACU data."""
    nodes = dacu.dsm_graph.nodes

    feedback_tasks: list[dict[str, Any]] = []
    clusters_with_feedback: set[str] = set()

    for node in nodes:
        if node.is_feedback:
            feedback_tasks.append(
                {
                    "name": node.id,
                    "cluster": node.cluster or "Unclustered",
                    "in_edges": node.in_edges,
                    "out_edges": node.out_edges,
                    "in_count": len(node.in_edges),
                    "out_count": len(node.out_edges),
                }
            )
            if node.cluster:
                clusters_with_feedback.add(node.cluster)

    # Sort by number of incoming feedback edges (highest risk first)
    feedback_tasks.sort(key=lambda x: -x["in_count"])

    return {
        "feedback_tasks": feedback_tasks[:MAX_FEEDBACK_TASKS_DISPLAY],
        "total_feedback_count": len(feedback_tasks),
        "clusters_affected": list(clusters_with_feedback),
        "cluster_count_affected": len(clusters_with_feedback),
    }


def _analyze_feedback_loops_dsm(dsm: DSMPlanningData) -> dict[str, Any]:
    """Analyze feedback loops from DSM Planning data."""
    tasks = dsm.tasks

    feedback_tasks: list[dict[str, Any]] = []

    for task in tasks:
        if task.feedbacks:
            feedback_tasks.append(
                {
                    "name": task.name,
                    "task_id": task.id,
                    "feature_id": task.feature_id,
                    "feedbacks": task.feedbacks,
                    "feed_forwards": task.feed_forwards,
                    "feedback_count": len(task.feedbacks),
                    "pert": task.pert_expected,
                    "rework_probability": task.rework_probability,
                }
            )

    # Sort by feedback count
    feedback_tasks.sort(key=lambda x: -x["feedback_count"])

    return {
        "feedback_tasks": feedback_tasks[:MAX_FEEDBACK_TASKS_DISPLAY],
        "total_feedback_count": len(feedback_tasks),
        "clusters_affected": [],
        "cluster_count_affected": 0,
    }


def _truncate(text: str, max_len: int) -> str:
    """Truncate text with ellipsis."""
    if len(text) <= max_len:
        return text
    return text[: max_len - 3] + "..."
