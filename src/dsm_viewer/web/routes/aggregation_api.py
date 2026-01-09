"""Aggregation API routes for DSM Planning dashboard.

Provides endpoints for phase, feature, and story-level cost rollups.
"""

from __future__ import annotations

import csv
from pathlib import Path
from typing import Any

import pandas as pd
from fastapi import APIRouter, Depends, HTTPException

from dsm_viewer.aggregation import (
    aggregate_tasks_by_level,
    get_feature_summary,
    get_phase_summary,
    get_story_summary,
)

from ..dependencies import get_input_dir
from .utils import find_tasks_csv

router = APIRouter(prefix="/api/aggregation", tags=["aggregation"])


def _load_tasks_dataframe(execution: str, input_dir: Path) -> pd.DataFrame:
    """Load and normalize tasks CSV as DataFrame."""
    execution_path = Path(execution)
    csv_path = find_tasks_csv(execution_path, input_dir)

    if csv_path is None:
        raise HTTPException(status_code=404, detail="Tasks CSV not found")

    try:
        df = pd.read_csv(csv_path)
    except (OSError, csv.Error) as e:
        raise HTTPException(status_code=500, detail=f"Failed to read tasks CSV: {e}") from e

    # Normalize columns if needed
    # For now, assume columns match schema (no external config)
    return df


@router.get("/{execution:path}/summary")
async def get_aggregation_summary(
    execution: str,
    hourly_rate: float = 50.0,
    input_dir: Path = Depends(get_input_dir),
) -> dict[str, Any]:
    """Get full aggregation summary for an execution.

    Args:
        execution: Execution path.
        hourly_rate: Hourly rate for cost calculation.
        input_dir: Injected input directory.

    Returns:
        Complete aggregation results.
    """
    df = _load_tasks_dataframe(execution, input_dir)
    result = aggregate_tasks_by_level(df, hourly_rate)

    return result.to_dict()


@router.get("/{execution:path}/phases")
async def get_phases(
    execution: str,
    hourly_rate: float = 50.0,
    input_dir: Path = Depends(get_input_dir),
) -> dict[str, Any]:
    """Get phase-level cost summary.

    Args:
        execution: Execution path.
        hourly_rate: Hourly rate for cost calculation.
        input_dir: Injected input directory.

    Returns:
        Phase summaries.
    """
    df = _load_tasks_dataframe(execution, input_dir)
    phases = get_phase_summary(df, hourly_rate)

    return {
        "phases": phases,
        "count": len(phases),
    }


@router.get("/{execution:path}/features")
async def get_features(
    execution: str,
    hourly_rate: float = 50.0,
    phase: str | None = None,
    input_dir: Path = Depends(get_input_dir),
) -> dict[str, Any]:
    """Get feature-level cost summary.

    Args:
        execution: Execution path.
        hourly_rate: Hourly rate for cost calculation.
        phase: Optional phase filter.
        input_dir: Injected input directory.

    Returns:
        Feature summaries.
    """
    df = _load_tasks_dataframe(execution, input_dir)
    features = get_feature_summary(df, hourly_rate, phase)

    return {
        "features": features,
        "count": len(features),
        "phase_filter": phase,
    }


@router.get("/{execution:path}/stories")
async def get_stories(
    execution: str,
    hourly_rate: float = 50.0,
    feature: str | None = None,
    input_dir: Path = Depends(get_input_dir),
) -> dict[str, Any]:
    """Get story-level cost summary.

    Args:
        execution: Execution path.
        hourly_rate: Hourly rate for cost calculation.
        feature: Optional feature filter.
        input_dir: Injected input directory.

    Returns:
        Story summaries.
    """
    df = _load_tasks_dataframe(execution, input_dir)
    stories = get_story_summary(df, hourly_rate, feature)

    return {
        "stories": stories,
        "count": len(stories),
        "feature_filter": feature,
    }
