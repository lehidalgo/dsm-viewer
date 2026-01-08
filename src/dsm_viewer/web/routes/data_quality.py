"""Data quality API routes for DSM Planning dashboard.

Provides endpoints for validating data files and reporting data quality issues.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import HTMLResponse

from dsm_viewer.validation import (
    DataQualitySummary,
    validate_execution_data,
    validate_tasks_csv,
)

router = APIRouter(prefix="/api/quality", tags=["data-quality"])

# Will be set by app factory
_output_dir: Path | None = None
_templates: Any = None


def configure(output_dir: Path, templates: Any | None = None) -> None:
    """Configure the data quality router with dependencies.

    Args:
        output_dir: Base output directory.
        templates: Jinja2 templates instance (optional).
    """
    global _output_dir, _templates
    _output_dir = output_dir
    _templates = templates


def _resolve_execution_path(execution_path: Path) -> Path | None:
    """Resolve execution path to actual directory."""
    if _output_dir is None:
        return None

    base_path = _output_dir.parent / execution_path
    if base_path.exists():
        return base_path

    base_path = _output_dir / execution_path
    if base_path.exists():
        return base_path

    return None


@router.get("/validate/{execution:path}")
async def validate_execution(
    execution: str,
) -> dict[str, Any]:
    """Validate all data files in an execution directory.

    Args:
        execution: Execution path.

    Returns:
        DataQualitySummary as JSON.
    """
    if _output_dir is None:
        raise HTTPException(status_code=500, detail="Data quality API not configured")

    execution_path = Path(execution)
    resolved_path = _resolve_execution_path(execution_path)

    if resolved_path is None:
        raise HTTPException(status_code=404, detail=f"Execution not found: {execution}")

    summary = validate_execution_data(resolved_path)
    return summary.to_dict()


@router.get("/validate-tasks/{execution:path}")
async def validate_tasks(
    execution: str,
    file: str | None = None,
) -> dict[str, Any]:
    """Validate tasks CSV file in an execution directory.

    Args:
        execution: Execution path.
        file: Optional specific filename to validate.

    Returns:
        ValidationResult as JSON.
    """
    if _output_dir is None:
        raise HTTPException(status_code=500, detail="Data quality API not configured")

    execution_path = Path(execution)
    resolved_path = _resolve_execution_path(execution_path)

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
) -> dict[str, Any]:
    """Get a brief quality summary for an execution.

    Args:
        execution: Execution path.

    Returns:
        Brief summary with score and counts.
    """
    if _output_dir is None:
        raise HTTPException(status_code=500, detail="Data quality API not configured")

    execution_path = Path(execution)
    resolved_path = _resolve_execution_path(execution_path)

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
) -> HTMLResponse:
    """Render the data quality panel for the dashboard.

    Args:
        request: FastAPI request.
        execution: Execution path.

    Returns:
        HTML content for the quality panel.
    """
    if _templates is None or _output_dir is None:
        raise HTTPException(status_code=500, detail="Data quality panel not configured")

    execution_path = Path(execution)
    resolved_path = _resolve_execution_path(execution_path)

    if resolved_path is None:
        summary = DataQualitySummary(execution_path=execution)
    else:
        summary = validate_execution_data(resolved_path)

    return _templates.TemplateResponse(
        "partials/data_quality_panel.html",
        {
            "request": request,
            "execution": execution,
            "summary": summary.to_dict(),
            "has_issues": summary.total_errors > 0 or summary.total_warnings > 0,
        },
    )
