"""Data quality API routes for DSM Planning dashboard.

Provides endpoints for validating data files and reporting data quality issues.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates

from dsm_viewer.validation import (
    DataQualitySummary,
    validate_execution_data,
    validate_tasks_csv,
)

from ..dependencies import get_input_dir, get_templates

router = APIRouter(prefix="/api/quality", tags=["data-quality"])


def _resolve_execution_path(execution_path: Path, input_dir: Path) -> Path | None:
    """Resolve execution path to actual directory.

    Args:
        execution_path: Relative execution path.
        input_dir: Base input directory.
    """
    base_path = input_dir.parent / execution_path
    if base_path.exists():
        return base_path

    base_path = input_dir / execution_path
    if base_path.exists():
        return base_path

    return None


@router.get("/validate/{execution:path}")
async def validate_execution(
    execution: str,
    input_dir: Path = Depends(get_input_dir),
) -> dict[str, Any]:
    """Validate all data files in an execution directory.

    Args:
        execution: Execution path.
        input_dir: Injected input directory.

    Returns:
        DataQualitySummary as JSON.
    """
    execution_path = Path(execution)
    resolved_path = _resolve_execution_path(execution_path, input_dir)

    if resolved_path is None:
        raise HTTPException(status_code=404, detail=f"Execution not found: {execution}")

    summary = validate_execution_data(resolved_path)
    return summary.to_dict()


@router.get("/validate-tasks/{execution:path}")
async def validate_tasks(
    execution: str,
    file: str | None = None,
    input_dir: Path = Depends(get_input_dir),
) -> dict[str, Any]:
    """Validate tasks CSV file in an execution directory.

    Args:
        execution: Execution path.
        file: Optional specific filename to validate.
        input_dir: Injected input directory.

    Returns:
        ValidationResult as JSON.
    """
    execution_path = Path(execution)
    resolved_path = _resolve_execution_path(execution_path, input_dir)

    if resolved_path is None:
        raise HTTPException(status_code=404, detail=f"Execution not found: {execution}")

    # Find tasks CSV
    if file:
        tasks_file = resolved_path / file
    else:
        # Look for common patterns
        patterns = ["*tasks*.csv", "03_tasks*.csv"]
        tasks_file = None
        for pattern in patterns:
            matches = list(resolved_path.glob(pattern))
            if matches:
                tasks_file = matches[0]
                break

    if tasks_file is None or not tasks_file.exists():
        raise HTTPException(status_code=404, detail="No tasks CSV file found")

    result = validate_tasks_csv(tasks_file)
    return result.to_dict()


@router.get("/summary/{execution:path}")
async def quality_summary(
    execution: str,
    input_dir: Path = Depends(get_input_dir),
) -> dict[str, Any]:
    """Get a brief quality summary for an execution.

    Args:
        execution: Execution path.
        input_dir: Injected input directory.

    Returns:
        Brief summary with score and counts.
    """
    execution_path = Path(execution)
    resolved_path = _resolve_execution_path(execution_path, input_dir)

    if resolved_path is None:
        return {
            "execution": execution,
            "status": "not_found",
            "score": 0,
            "errors": 0,
            "warnings": 0,
        }

    summary = validate_execution_data(resolved_path)

    return {
        "execution": execution,
        "status": "valid" if summary.total_errors == 0 else "invalid",
        "score": round(summary.completeness_score, 1),
        "errors": summary.total_errors,
        "warnings": summary.total_warnings,
        "files_checked": summary.files_checked,
    }


# HTMX route for data quality panel
htmx_router = APIRouter(prefix="/htmx/quality", tags=["data-quality-htmx"])


@htmx_router.get("/{execution:path}/panel", response_class=HTMLResponse)
async def quality_panel(
    request: Request,
    execution: str,
    input_dir: Path = Depends(get_input_dir),
    templates: Jinja2Templates = Depends(get_templates),
) -> HTMLResponse:
    """Render the data quality panel for the dashboard.

    Args:
        request: FastAPI request.
        execution: Execution path.
        input_dir: Injected input directory.
        templates: Injected Jinja2 templates.

    Returns:
        HTML content for the quality panel.
    """
    execution_path = Path(execution)
    resolved_path = _resolve_execution_path(execution_path, input_dir)

    if resolved_path is None:
        summary = DataQualitySummary(execution_path=execution)
    else:
        summary = validate_execution_data(resolved_path)

    return templates.TemplateResponse(
        "partials/data_quality_panel.html",
        {
            "request": request,
            "execution": execution,
            "summary": summary.to_dict(),
            "has_issues": summary.total_errors > 0 or summary.total_warnings > 0,
        },
    )
