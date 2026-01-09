"""Project API routes for DACU Viewer.

Provides REST API endpoints for project discovery and loading using the new ingestion module.
"""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Any

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import HTMLResponse
from pydantic import BaseModel

from dsm_viewer.ingestion import (
    ProjectLoader,
    UnifiedProject,
    validate_project,
)

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/projects", tags=["projects"])
htmx_router = APIRouter(prefix="/htmx/projects", tags=["projects-htmx"])

# These will be set by the app factory
_output_dir: Path | None = None
_loader: ProjectLoader | None = None
_templates: Any = None


def configure(output_dir: Path, templates: Any) -> None:
    """Configure the project API with dependencies.

    Args:
        output_dir: Base output directory containing projects.
        templates: Jinja2 templates instance.
    """
    global _output_dir, _loader, _templates
    _output_dir = output_dir
    _loader = ProjectLoader(output_dir)
    _templates = templates


# =============================================================================
# Pydantic Response Models
# =============================================================================


class ProjectSummary(BaseModel):
    """Summary of a discovered project."""

    id: str
    name: str
    has_dsm_planning: bool
    has_dacu: bool
    dsm_planning_path: str | None
    dacu_path: str | None


class DSMSummary(BaseModel):
    """Summary of DSM Planning data."""

    feature_count: int
    task_count: int
    story_count: int
    persona_count: int
    test_count: int
    question_count: int
    metric_count: int
    mvp_feature_count: int
    total_pert_days: float


class DACUSummary(BaseModel):
    """Summary of DACU data."""

    slot_count: int
    node_count: int
    dependency_count: int
    feedback_loop_count: int
    cluster_count: int
    coupling_density: float
    discount_scenario_count: int
    safe_discount_count: int


class ProjectDetail(BaseModel):
    """Detailed project information."""

    id: str
    name: str
    code: str
    run_id: str
    source_path: str
    has_dsm_planning: bool
    has_dacu: bool
    has_complete_data: bool
    dsm_summary: DSMSummary | None = None
    dacu_summary: DACUSummary | None = None
    validation_warnings: list[str] = []


# =============================================================================
# REST API Endpoints
# =============================================================================


@router.get("", response_model=list[ProjectSummary])
async def list_projects() -> list[ProjectSummary]:
    """List all discovered projects."""
    if _loader is None:
        raise HTTPException(status_code=500, detail="Project loader not configured")

    projects = _loader.list_projects()
    return [
        ProjectSummary(
            id=p.name,
            name=p.name,
            has_dsm_planning=p.has_dsm_planning,
            has_dacu=p.has_dacu,
            dsm_planning_path=str(p.dsm_planning_path) if p.dsm_planning_path else None,
            dacu_path=str(p.dacu_path) if p.dacu_path else None,
        )
        for p in projects
    ]


@router.get("/{project_id}", response_model=ProjectDetail)
async def get_project(project_id: str) -> ProjectDetail:
    """Get detailed project information."""
    if _loader is None:
        raise HTTPException(status_code=500, detail="Project loader not configured")

    project = _loader.load_project(project_id)
    if project is None:
        raise HTTPException(status_code=404, detail=f"Project not found: {project_id}")

    return _build_project_detail(project)


@router.get("/{project_id}/validation")
async def validate_project_data(project_id: str) -> dict[str, Any]:
    """Validate project data and return issues."""
    if _loader is None:
        raise HTTPException(status_code=500, detail="Project loader not configured")

    project = _loader.load_project(project_id)
    if project is None:
        raise HTTPException(status_code=404, detail=f"Project not found: {project_id}")

    result = validate_project(project)
    return {
        "is_valid": result.is_valid,
        "error_count": len(result.errors),
        "warning_count": len(result.warnings),
        "errors": [
            {
                "category": i.category,
                "message": i.message,
                "field": i.field,
                "value": i.value,
            }
            for i in result.errors
        ],
        "warnings": [
            {
                "category": i.category,
                "message": i.message,
                "field": i.field,
                "value": i.value,
            }
            for i in result.warnings
        ],
    }


# =============================================================================
# HTMX Endpoints
# =============================================================================


@htmx_router.get("/selector", response_class=HTMLResponse)
async def project_selector(request: Request, current: str | None = None) -> HTMLResponse:
    """Render project selector dropdown."""
    if _loader is None or _templates is None:
        raise HTTPException(status_code=500, detail="Project loader not configured")

    projects = _loader.list_projects()
    return _templates.TemplateResponse(
        "partials/project_selector.html",
        {
            "request": request,
            "projects": projects,
            "current_project": current,
        },
    )


@htmx_router.get("/{project_id}/summary", response_class=HTMLResponse)
async def project_summary_card(request: Request, project_id: str) -> HTMLResponse:
    """Render project summary card."""
    if _loader is None or _templates is None:
        raise HTTPException(status_code=500, detail="Project loader not configured")

    project = _loader.load_project(project_id)
    if project is None:
        raise HTTPException(status_code=404, detail=f"Project not found: {project_id}")

    detail = _build_project_detail(project)
    return _templates.TemplateResponse(
        "partials/project_summary.html",
        {
            "request": request,
            "project": detail,
        },
    )


# =============================================================================
# Helper Functions
# =============================================================================


def _build_project_detail(project: UnifiedProject) -> ProjectDetail:
    """Build project detail from unified project."""
    dsm_summary = None
    if project.dsm_data:
        dsm = project.dsm_data
        dsm_summary = DSMSummary(
            feature_count=len(dsm.features),
            task_count=len(dsm.tasks),
            story_count=len(dsm.stories),
            persona_count=len(dsm.personas),
            test_count=len(dsm.tests),
            question_count=len(dsm.questions),
            metric_count=len(dsm.metrics),
            mvp_feature_count=len(dsm.mvp_features),
            total_pert_days=dsm.total_pert_expected,
        )

    dacu_summary = None
    if project.dacu_data:
        dacu = project.dacu_data
        safe_discounts = [d for d in dacu.discount_viability if d.is_safe]
        dacu_summary = DACUSummary(
            slot_count=len(dacu.cost_analysis),
            node_count=len(dacu.dsm_graph.nodes),
            dependency_count=dacu.dsm_graph.stats.total_dependencies,
            feedback_loop_count=dacu.dsm_graph.stats.feedback_loops,
            cluster_count=dacu.dsm_graph.stats.clusters_count,
            coupling_density=dacu.dsm_graph.stats.coupling_density,
            discount_scenario_count=len(dacu.discount_viability),
            safe_discount_count=len(safe_discounts),
        )

    # Validate and get warnings
    result = validate_project(project)
    warnings = [f"[{i.category}] {i.message}" for i in result.warnings]

    return ProjectDetail(
        id=project.info.id,
        name=project.info.name,
        code=project.info.code,
        run_id=project.info.run_id,
        source_path=project.info.source_path,
        has_dsm_planning=project.info.has_dsm_planning,
        has_dacu=project.info.has_dacu,
        has_complete_data=project.has_complete_data,
        dsm_summary=dsm_summary,
        dacu_summary=dacu_summary,
        validation_warnings=warnings,
    )
