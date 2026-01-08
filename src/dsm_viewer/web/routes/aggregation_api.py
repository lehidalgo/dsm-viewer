"""Aggregation API routes for DSM Planning dashboard.

Provides endpoints for phase, feature, and story-level cost rollups.
"""

from __future__ import annotations

import csv
from pathlib import Path
from typing import Any

import pandas as pd
from fastapi import APIRouter, HTTPException

from dsm_viewer.aggregation import (
    aggregate_tasks_by_level,
    get_feature_summary,
    get_phase_summary,
    get_story_summary,
)

router = APIRouter(prefix="/api/aggregation", tags=["aggregation"])

# Module-level storage
_output_dir: Path | None = None


def configure(output_dir: Path) -> None:
    """Configure the aggregation API router.

    Args:
        output_dir: Base output directory.
    """
    global _output_dir
    _output_dir = output_dir


def _find_tasks_csv(execution_path: Path) -> Path | None:
    """Find the tasks CSV file in an execution directory."""
    if _output_dir is None:
        return None

    # Try different path resolutions
    paths_to_try = [
        _output_dir.parent / execution_path,
        _output_dir / execution_path,
    ]

    patterns = ["*tasks*.csv", "03_tasks*.csv"]

    for base_path in paths_to_try:
        if base_path.exists():
            for pattern in patterns:
                matches = list(base_path.glob(pattern))
                if matches:
                    return matches[0]

    return None


def _load_tasks_dataframe(execution: str) -> pd.DataFrame:
    """Load and normalize tasks CSV as DataFrame."""
    execution_path = Path(execution)
    csv_path = _find_tasks_csv(execution_path)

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
) -> dict[str, Any]:
    """Get full aggregation summary for an execution.

    Args:
        execution: Execution path.
        hourly_rate: Hourly rate for cost calculation.

    Returns:
        Complete aggregation results.
    """
    if _output_dir is None:
        raise HTTPException(status_code=500, detail="Aggregation API not configured")

    df = _load_tasks_dataframe(execution)
    result = aggregate_tasks_by_level(df, hourly_rate)

    return result.to_dict()


@router.get("/{execution:path}/phases")
async def get_phases(
    execution: str,
    hourly_rate: float = 50.0,
) -> dict[str, Any]:
    """Get phase-level cost summary.

    Args:
        execution: Execution path.
        hourly_rate: Hourly rate for cost calculation.

    Returns:
        Phase summaries.
    """
    if _output_dir is None:
        raise HTTPException(status_code=500, detail="Aggregation API not configured")

    df = _load_tasks_dataframe(execution)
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
) -> dict[str, Any]:
    """Get feature-level cost summary.

    Args:
        execution: Execution path.
        hourly_rate: Hourly rate for cost calculation.
        phase: Optional phase filter.

    Returns:
        Feature summaries.
    """
    if _output_dir is None:
        raise HTTPException(status_code=500, detail="Aggregation API not configured")

    df = _load_tasks_dataframe(execution)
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
) -> dict[str, Any]:
    """Get story-level cost summary.

    Args:
        execution: Execution path.
        hourly_rate: Hourly rate for cost calculation.
        feature: Optional feature filter.

    Returns:
        Story summaries.
    """
    if _output_dir is None:
        raise HTTPException(status_code=500, detail="Aggregation API not configured")

    df = _load_tasks_dataframe(execution)
    stories = get_story_summary(df, hourly_rate, feature)

    return {
        "stories": stories,
        "count": len(stories),
        "feature_filter": feature,
    }
