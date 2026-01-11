"""Data preparation helpers for dashboard routes.

Extracts complex data loading logic to keep route handlers lean.
"""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Any

from .overview_metrics import (
    get_client_dependencies,
    get_delivery_estimates,
    get_first_milestone_with_fallback,
    get_pending_decisions,
    get_scenario_prices,
    get_top_risk,
)
from .overview_validators import validate_overview_data
from .utils import (
    calculate_pert_totals,
    find_simulation_files,
    load_csv_counts,
    load_discount_viability,
    load_execution_report,
    load_features_by_project,
    load_features_list,
    load_json_file,
    load_projects_summary,
    load_questions,
    load_tasks_list,
)

logger = logging.getLogger(__name__)


def prepare_overview_data(
    execution_path: Path,
    input_dir: Path,
    slot: str | None = None,
    discount: str | None = None,
) -> dict[str, Any]:
    """Prepare all data needed for the overview dashboard.

    Args:
        execution_path: Path to execution directory.
        input_dir: Base input directory.
        slot: Optional slot filter.
        discount: Optional discount percentage.

    Returns:
        Dictionary with all overview template data.
    """
    # Load execution report for project metadata
    execution_report = load_execution_report(execution_path, input_dir)

    # Load cost analysis data
    cost_data = load_json_file(execution_path, "cost_analysis.json", input_dir)

    # Default to minimum slot (lowest team size) if not specified
    slots = list(cost_data.keys()) if cost_data else []
    selected_slot = slot or (min(slots, key=int) if slots else None)

    # Load pricing data for selected slot or first available
    pricing_data = _load_pricing_data(execution_path, input_dir, selected_slot)

    # Load discount viability data
    discount_data = load_discount_viability(execution_path, input_dir, selected_slot)
    selected_discount = int(discount) if discount else 0
    selected_discount_data = next(
        (d for d in discount_data if int(d.get("discount_pct", -1)) == selected_discount),
        None,
    )

    # Load scope counts from CSV files
    csv_counts = load_csv_counts(execution_path, input_dir)

    # Load sub-projects summary
    projects_summary = load_projects_summary(execution_path, input_dir)

    # Load features grouped by project
    features_by_project = load_features_by_project(execution_path, input_dir)

    # Calculate PERT totals from tasks
    pert_totals = calculate_pert_totals(execution_path, input_dir)

    # Build summary metrics
    summary = _build_summary_metrics(cost_data, slot, selected_discount, selected_discount_data)

    # Find simulation files (filtered by slot if specified)
    simulation_data = find_simulation_files(execution_path, input_dir, slot)

    # Load DSM analysis stats
    dsm_stats = _load_dsm_stats(execution_path, input_dir, summary)

    # Extract project info from execution report
    project_info, validation_status = _extract_report_data(
        execution_report, csv_counts, projects_summary, dsm_stats
    )

    # Try to load cross-methodology data from unified ingestion module
    # Use execution path name as the project identifier
    project_name = execution_path.name if execution_path.name else None
    cross_data = prepare_cross_methodology_data(input_dir, project_name)

    # Load raw data for value-driven overview
    questions = load_questions(execution_path, input_dir)
    features_list = load_features_list(execution_path, input_dir)
    tasks_list = load_tasks_list(execution_path, input_dir)

    # Validate data availability for value-driven dashboard
    overview_validation = validate_overview_data(
        features=features_list,
        tasks=tasks_list,
        questions=questions,
        cost_data=cost_data,
        pricing_data=pricing_data,
        dsm_stats=dsm_stats,
    )

    # Extract value-driven metrics (with stakeholder-friendly fallbacks)
    first_milestone = get_first_milestone_with_fallback(features_list, cost_data, slot)
    delivery_estimates = get_delivery_estimates(cost_data, slot)
    top_risk = get_top_risk(dsm_stats, questions)
    pending_decisions = get_pending_decisions(questions)
    client_dependencies = get_client_dependencies(tasks_list)
    scenario_prices = get_scenario_prices(pricing_data)

    return {
        "summary": summary,
        "cost_data": cost_data,
        "pricing_data": pricing_data,
        "simulation_plots": simulation_data.get("plots", []),
        "has_simulation": bool(simulation_data.get("plots")),
        "selected_slot": slot,
        "selected_discount": selected_discount,
        "selected_discount_data": selected_discount_data,
        "project_info": project_info,
        "csv_counts": csv_counts,
        "projects_summary": projects_summary,
        "features_by_project": features_by_project,
        "pert_totals": pert_totals,
        "dsm_stats": dsm_stats,
        "validation_status": validation_status,
        "cross_methodology": cross_data,
        # Value-driven overview data
        "overview_validation": overview_validation,
        "first_milestone": first_milestone,
        "delivery_estimates": delivery_estimates,
        "top_risk": top_risk,
        "pending_decisions": pending_decisions,
        "client_dependencies": client_dependencies,
        "scenario_prices": scenario_prices,
        "questions": questions,
    }


def _load_pricing_data(
    execution_path: Path, input_dir: Path, slot: str | None
) -> dict[str, Any] | None:
    """Load pricing data for selected slot or first available."""
    pricing_data = None
    if slot:
        pricing_data = load_json_file(
            execution_path / f"pricing_{slot}",
            "pricing_analysis.json",
            input_dir,
        )
    if not pricing_data:
        for slot_dir in ["pricing_1", "pricing_0", ""]:
            pricing_data = load_json_file(
                execution_path / slot_dir if slot_dir else execution_path,
                "pricing_analysis.json",
                input_dir,
            )
            if pricing_data:
                break
    return pricing_data


def _build_summary_metrics(
    cost_data: dict[str, Any] | None,
    slot: str | None,
    selected_discount: int,
    selected_discount_data: dict[str, Any] | None,
) -> dict[str, Any]:
    """Build summary metrics dictionary."""
    summary: dict[str, Any] = {
        "has_cost_data": cost_data is not None,
        "has_pricing_data": False,
        "cost_p85": None,
        "duration_p85": None,
        "hours_p85": None,
        "market_rate": None,
        "max_safe_discount": None,
        "slot_configs": [],
        "total_tasks": 0,
        "selected_slot": slot,
        "selected_discount": selected_discount,
        "discount_data": selected_discount_data,
    }

    if cost_data:
        # Get slot-specific or minimum slot config data
        if slot and slot in cost_data:
            slot_data: dict[str, Any] = cost_data[slot]
        else:
            # Default to minimum slot (lowest team size)
            min_slot = min(cost_data.keys(), key=int) if cost_data else None
            slot_data = cost_data.get(min_slot, {}) if min_slot else {}

        if isinstance(slot_data, dict):
            summary["cost_p85"] = slot_data.get("cost", {}).get("p85")
            summary["duration_p85"] = slot_data.get("duration", {}).get("p85")
            summary["max_safe_discount"] = slot_data.get("max_safe_discount")
            summary["slot_configs"] = list(cost_data.keys())
            summary["market_rate"] = slot_data.get("pricing", {}).get("market_rate")
            # Calculate hours from duration (8 hours/workday)
            if summary["duration_p85"]:
                summary["hours_p85"] = summary["duration_p85"] * 8

    return summary


def _load_dsm_stats(
    execution_path: Path, input_dir: Path, summary: dict[str, Any]
) -> dict[str, Any]:
    """Load DSM analysis statistics."""
    dsm_relations = load_json_file(execution_path, "dsm_relations_clusters.json", input_dir)
    dsm_stats: dict[str, Any] = {}

    if dsm_relations:
        stories = dsm_relations.get("stories", [])
        summary["total_tasks"] = len(stories) if isinstance(stories, list) else 0

        # Calculate DSM statistics
        total_deps = 0
        feedback_count = 0
        clusters: set[str] = set()
        for story in stories if isinstance(stories, list) else []:
            if isinstance(story, dict):
                out_deps = story.get("out", [])
                total_deps += len(out_deps) if isinstance(out_deps, list) else 0
                cluster = story.get("cluster")
                if cluster:
                    clusters.add(cluster)
                in_deps = story.get("in", [])
                if isinstance(in_deps, list) and in_deps:
                    feedback_count += 1

        dsm_stats = {
            "total_tasks": summary["total_tasks"],
            "total_dependencies": total_deps,
            "clusters": len(clusters),
            "feedback_loops": feedback_count,
        }

    return dsm_stats


def _extract_report_data(
    execution_report: dict[str, Any] | None,
    csv_counts: dict[str, int],
    projects_summary: list[dict[str, Any]],
    dsm_stats: dict[str, Any],
) -> tuple[dict[str, Any], dict[str, Any]]:
    """Extract project info and validation status from execution report."""
    project_info: dict[str, Any] = {}
    validation_status: dict[str, Any] = {}

    if execution_report:
        project_data = execution_report.get("project", {})
        project_info = {
            "name": project_data.get("name", ""),
            "code": project_data.get("code", ""),
            "run_id": execution_report.get("run_id", ""),
            "started_at": execution_report.get("started_at", ""),
            "completed_at": execution_report.get("completed_at", ""),
        }

        # Extract report summary counts (update csv_counts in place)
        report_summary = execution_report.get("summary", {})
        if report_summary:
            csv_counts["personas"] = csv_counts.get(
                "personas", report_summary.get("personas_count", 0)
            )
            csv_counts["features"] = csv_counts.get(
                "features", report_summary.get("features_defined", 0)
            )
            csv_counts["stories"] = csv_counts.get(
                "stories", report_summary.get("stories_generated", 0)
            )
            csv_counts["tasks"] = csv_counts.get("tasks", report_summary.get("tasks_created", 0))

        # Extract sub-projects from report if not loaded from CSV
        if not projects_summary:
            projects_summary.extend(execution_report.get("projects", []))

        # Extract validation status
        validation_steps = execution_report.get("validation", {}).get("steps", [])
        passed = sum(1 for s in validation_steps if s.get("status") == "passed")
        failed = sum(1 for s in validation_steps if s.get("status") == "failed")
        warned = sum(1 for s in validation_steps if s.get("status") == "warned")
        validation_status = {
            "total": len(validation_steps),
            "passed": passed,
            "failed": failed,
            "warned": warned,
            "steps": validation_steps[:5],  # First 5 steps for display
        }

        # Use DSM analysis from report if available
        report_dsm = execution_report.get("dsm_analysis", {})
        if report_dsm and not dsm_stats:
            dsm_stats.update(
                {
                    "total_tasks": report_dsm.get("tasks", 0),
                    "total_dependencies": report_dsm.get("feedforward_dependencies", 0),
                    "clusters": report_dsm.get("clusters", 0),
                    "feedback_loops": report_dsm.get("feedback_loops", 0),
                }
            )

    return project_info, validation_status


# =============================================================================
# Cross-Methodology Data Helpers
# =============================================================================


def prepare_cross_methodology_data(
    input_dir: Path,
    project_name: str | None = None,
) -> dict[str, Any]:
    """Prepare cross-methodology metrics using the unified ingestion module.

    Args:
        input_dir: Base input directory containing projects.
        project_name: Optional project name to load. If None, tries to auto-detect.

    Returns:
        Dictionary with cross-methodology metrics and validation status.
    """
    try:
        from dsm_viewer.ingestion import ProjectLoader, validate_project
    except ImportError:
        logger.warning("Ingestion module not available, skipping cross-methodology data")
        return {"available": False, "error": "Ingestion module not available"}

    try:
        loader = ProjectLoader(input_dir)
        projects = loader.list_projects()

        if not projects:
            return {"available": False, "error": "No projects found"}

        # Use specified project or first available
        target_project = project_name or projects[0].name
        project = loader.load_project(target_project)

        if project is None:
            return {"available": False, "error": f"Project not found: {target_project}"}

        # Build cross-methodology metrics
        result: dict[str, Any] = {
            "available": True,
            "project_name": project.info.name,
            "project_code": project.info.code,
            "has_dsm_planning": project.info.has_dsm_planning,
            "has_dacu": project.info.has_dacu,
            "has_complete_data": project.has_complete_data,
        }

        # DSM Planning metrics
        if project.dsm_data:
            dsm = project.dsm_data
            # Compute standard deviation from task variances
            total_variance = sum(t.pert_variance for t in dsm.tasks)
            pert_std = total_variance**0.5 if total_variance > 0 else 0.0
            result["dsm_metrics"] = {
                "feature_count": len(dsm.features),
                "mvp_feature_count": len(dsm.mvp_features),
                "task_count": len(dsm.tasks),
                "story_count": len(dsm.stories),
                "persona_count": len(dsm.personas),
                "test_count": len(dsm.tests),
                "question_count": len(dsm.questions),
                "metric_count": len(dsm.metrics),
                "total_pert_days": dsm.total_pert_expected,
                "pert_std": pert_std,
            }

        # DACU metrics
        if project.dacu_data:
            dacu = project.dacu_data
            safe_discounts = [d for d in dacu.discount_viability if d.is_safe]
            result["dacu_metrics"] = {
                "slot_count": len(dacu.cost_analysis),
                "node_count": len(dacu.dsm_graph.nodes),
                "dependency_count": dacu.dsm_graph.stats.total_dependencies,
                "feedback_loop_count": dacu.dsm_graph.stats.feedback_loops,
                "cluster_count": dacu.dsm_graph.stats.clusters_count,
                "coupling_density": dacu.dsm_graph.stats.coupling_density,
                "discount_scenario_count": len(dacu.discount_viability),
                "safe_discount_count": len(safe_discounts),
                "max_safe_discount": max(
                    (d.discount_pct for d in safe_discounts),
                    default=0,
                ),
            }

        # Cross-methodology consistency metrics (when both available)
        if project.has_complete_data and project.dsm_data and project.dacu_data:
            dsm_task_count = len(project.dsm_data.tasks)
            dacu_node_count = len(project.dacu_data.dsm_graph.nodes)

            result["cross_metrics"] = {
                "task_coverage": min(dacu_node_count / dsm_task_count, 1.0)
                if dsm_task_count > 0
                else 0.0,
                "dsm_tasks": dsm_task_count,
                "dacu_nodes": dacu_node_count,
                "data_consistent": dsm_task_count == dacu_node_count,
            }

        # Validation status
        validation_result = validate_project(project)
        result["validation"] = {
            "is_valid": validation_result.is_valid,
            "error_count": len(validation_result.errors),
            "warning_count": len(validation_result.warnings),
            "errors": [
                {"category": i.category, "message": i.message} for i in validation_result.errors[:5]
            ],
            "warnings": [
                {"category": i.category, "message": i.message}
                for i in validation_result.warnings[:5]
            ],
        }

        return result

    except Exception as e:
        logger.exception("Error preparing cross-methodology data")
        return {"available": False, "error": str(e)}


def get_available_projects(input_dir: Path) -> list[dict[str, Any]]:
    """Get list of available projects with their data availability status.

    Args:
        input_dir: Base input directory containing projects.

    Returns:
        List of project summaries with data availability flags.
    """
    try:
        from dsm_viewer.ingestion import ProjectLoader
    except ImportError:
        return []

    try:
        loader = ProjectLoader(input_dir)
        projects = loader.list_projects()
        return [
            {
                "name": p.name,
                "has_dsm_planning": p.has_dsm_planning,
                "has_dacu": p.has_dacu,
                "has_complete_data": p.has_dsm_planning and p.has_dacu,
            }
            for p in projects
        ]
    except Exception:
        logger.exception("Error listing projects")
        return []


# =============================================================================
# Scope Data Helpers
# =============================================================================


def prepare_scope_data(
    execution_path: Path,
    input_dir: Path,
) -> dict[str, Any]:
    """Prepare stakeholder scope data for the scope dashboard.

    Args:
        execution_path: Path to execution directory.
        input_dir: Base input directory.

    Returns:
        Dictionary with stakeholder scope template data.
    """
    project_name = execution_path.name if execution_path.name else None

    if not project_name:
        return {"stakeholder_scope": None}

    try:
        from dsm_viewer.ingestion import ProjectLoader
    except ImportError:
        logger.warning("Ingestion module not available")
        return {"stakeholder_scope": None}

    try:
        loader = ProjectLoader(input_dir)
        project = loader.load_project(project_name)

        if project is None or project.dsm_data is None:
            return {"stakeholder_scope": None}

        dsm = project.dsm_data

        # Calculate effort per feature (same logic as scope_api.py)
        task_effort_by_story: dict[str, float] = {}
        for task in dsm.tasks:
            story_id = task.story_id
            task_effort_by_story[story_id] = (
                task_effort_by_story.get(story_id, 0) + task.pert_expected
            )

        story_effort_by_feature: dict[str, float] = {}
        story_count_by_feature: dict[str, int] = {}
        stories_by_feature: dict[str, list[dict[str, Any]]] = {}

        for story in dsm.stories:
            feature_id = story.feature_id
            effort = task_effort_by_story.get(story.id, 0)
            story_effort_by_feature[feature_id] = (
                story_effort_by_feature.get(feature_id, 0) + effort
            )
            story_count_by_feature[feature_id] = story_count_by_feature.get(feature_id, 0) + 1

            if feature_id not in stories_by_feature:
                stories_by_feature[feature_id] = []
            stories_by_feature[feature_id].append(
                {
                    "id": story.id,
                    "title": story.title,
                    "priority": story.priority,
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

        stakeholder_scope = {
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

        return {"stakeholder_scope": stakeholder_scope}

    except Exception as e:
        logger.exception("Error preparing scope data")
        return {"stakeholder_scope": None, "scope_error": str(e)}
