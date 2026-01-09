"""Aggregation module for phase and feature-level cost rollups.

Provides functions for grouping tasks by phase, feature, and story,
and calculating aggregate costs and hours.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any

from dsm_viewer.schema.columns import DACU_TASKS_SCHEMA

if TYPE_CHECKING:
    import pandas as pd


@dataclass
class PhaseAggregate:
    """Aggregate data for a single phase."""

    phase_id: str
    phase_name: str
    task_count: int = 0
    total_hours_optimistic: float = 0.0
    total_hours_likely: float = 0.0
    total_hours_pessimistic: float = 0.0
    total_hours_pert: float = 0.0
    total_cost: float = 0.0
    features: list[str] = field(default_factory=list)
    task_ids: list[str] = field(default_factory=list)

    def add_task(
        self,
        task_id: str,
        optimistic: float,
        likely: float,
        pessimistic: float,
        feature_id: str | None = None,
    ) -> None:
        """Add a task's hours to the aggregate."""
        self.task_count += 1
        self.total_hours_optimistic += optimistic
        self.total_hours_likely += likely
        self.total_hours_pessimistic += pessimistic
        # PERT formula: (O + 4*M + P) / 6
        pert_hours = (optimistic + 4 * likely + pessimistic) / 6
        self.total_hours_pert += pert_hours
        self.task_ids.append(task_id)
        if feature_id and feature_id not in self.features:
            self.features.append(feature_id)

    def calculate_cost(self, hourly_rate: float) -> None:
        """Calculate cost based on PERT hours and hourly rate."""
        self.total_cost = self.total_hours_pert * hourly_rate

    def to_dict(self) -> dict[str, Any]:
        """Convert to dictionary for JSON serialization."""
        return {
            "phase_id": self.phase_id,
            "phase_name": self.phase_name,
            "task_count": self.task_count,
            "total_hours": {
                "optimistic": round(self.total_hours_optimistic, 2),
                "likely": round(self.total_hours_likely, 2),
                "pessimistic": round(self.total_hours_pessimistic, 2),
                "pert": round(self.total_hours_pert, 2),
            },
            "total_cost": round(self.total_cost, 2),
            "feature_count": len(self.features),
            "features": self.features,
            "task_ids": self.task_ids,
        }


@dataclass
class FeatureAggregate:
    """Aggregate data for a single feature."""

    feature_id: str
    feature_name: str = ""
    phase: str = ""
    task_count: int = 0
    total_hours_optimistic: float = 0.0
    total_hours_likely: float = 0.0
    total_hours_pessimistic: float = 0.0
    total_hours_pert: float = 0.0
    total_cost: float = 0.0
    stories: list[str] = field(default_factory=list)
    task_ids: list[str] = field(default_factory=list)

    def add_task(
        self,
        task_id: str,
        optimistic: float,
        likely: float,
        pessimistic: float,
        story_id: str | None = None,
    ) -> None:
        """Add a task's hours to the aggregate."""
        self.task_count += 1
        self.total_hours_optimistic += optimistic
        self.total_hours_likely += likely
        self.total_hours_pessimistic += pessimistic
        pert_hours = (optimistic + 4 * likely + pessimistic) / 6
        self.total_hours_pert += pert_hours
        self.task_ids.append(task_id)
        if story_id and story_id not in self.stories:
            self.stories.append(story_id)

    def calculate_cost(self, hourly_rate: float) -> None:
        """Calculate cost based on PERT hours and hourly rate."""
        self.total_cost = self.total_hours_pert * hourly_rate

    def to_dict(self) -> dict[str, Any]:
        """Convert to dictionary for JSON serialization."""
        return {
            "feature_id": self.feature_id,
            "feature_name": self.feature_name,
            "phase": self.phase,
            "task_count": self.task_count,
            "total_hours": {
                "optimistic": round(self.total_hours_optimistic, 2),
                "likely": round(self.total_hours_likely, 2),
                "pessimistic": round(self.total_hours_pessimistic, 2),
                "pert": round(self.total_hours_pert, 2),
            },
            "total_cost": round(self.total_cost, 2),
            "story_count": len(self.stories),
            "stories": self.stories,
            "task_ids": self.task_ids,
        }


@dataclass
class StoryAggregate:
    """Aggregate data for a single story."""

    story_id: str
    story_name: str = ""
    feature_id: str = ""
    phase: str = ""
    task_count: int = 0
    total_hours_optimistic: float = 0.0
    total_hours_likely: float = 0.0
    total_hours_pessimistic: float = 0.0
    total_hours_pert: float = 0.0
    total_cost: float = 0.0
    task_ids: list[str] = field(default_factory=list)

    def add_task(
        self,
        task_id: str,
        optimistic: float,
        likely: float,
        pessimistic: float,
    ) -> None:
        """Add a task's hours to the aggregate."""
        self.task_count += 1
        self.total_hours_optimistic += optimistic
        self.total_hours_likely += likely
        self.total_hours_pessimistic += pessimistic
        pert_hours = (optimistic + 4 * likely + pessimistic) / 6
        self.total_hours_pert += pert_hours
        self.task_ids.append(task_id)

    def calculate_cost(self, hourly_rate: float) -> None:
        """Calculate cost based on PERT hours and hourly rate."""
        self.total_cost = self.total_hours_pert * hourly_rate

    def to_dict(self) -> dict[str, Any]:
        """Convert to dictionary for JSON serialization."""
        return {
            "story_id": self.story_id,
            "story_name": self.story_name,
            "feature_id": self.feature_id,
            "phase": self.phase,
            "task_count": self.task_count,
            "total_hours": {
                "optimistic": round(self.total_hours_optimistic, 2),
                "likely": round(self.total_hours_likely, 2),
                "pessimistic": round(self.total_hours_pessimistic, 2),
                "pert": round(self.total_hours_pert, 2),
            },
            "total_cost": round(self.total_cost, 2),
            "task_ids": self.task_ids,
        }


@dataclass
class AggregationResult:
    """Complete aggregation results at all levels."""

    by_phase: dict[str, PhaseAggregate] = field(default_factory=dict)
    by_feature: dict[str, FeatureAggregate] = field(default_factory=dict)
    by_story: dict[str, StoryAggregate] = field(default_factory=dict)
    total_tasks: int = 0
    total_hours_pert: float = 0.0
    total_cost: float = 0.0

    def to_dict(self) -> dict[str, Any]:
        """Convert to dictionary for JSON serialization."""
        return {
            "summary": {
                "total_tasks": self.total_tasks,
                "total_hours_pert": round(self.total_hours_pert, 2),
                "total_cost": round(self.total_cost, 2),
                "phase_count": len(self.by_phase),
                "feature_count": len(self.by_feature),
                "story_count": len(self.by_story),
            },
            "by_phase": {k: v.to_dict() for k, v in self.by_phase.items()},
            "by_feature": {k: v.to_dict() for k, v in self.by_feature.items()},
            "by_story": {k: v.to_dict() for k, v in self.by_story.items()},
        }


def aggregate_tasks_by_level(
    df: pd.DataFrame,
    hourly_rate: float = 50.0,
) -> AggregationResult:
    """Aggregate tasks by phase, feature, and story levels.

    Args:
        df: DataFrame with task data (using canonical column names).
        hourly_rate: Hourly rate for cost calculation.

    Returns:
        AggregationResult with rollups at all levels.
    """
    schema = DACU_TASKS_SCHEMA
    result = AggregationResult()

    # Determine available columns
    has_phase = schema.phase in df.columns
    has_feature = schema.feature_id in df.columns
    has_story = schema.story_id in df.columns

    # Use itertuples for ~10-100x speedup over iterrows
    # Pre-compute column attr names for getattr access
    col_id = schema.id
    col_optimistic = schema.optimistic
    col_likely = schema.most_likely
    col_pessimistic = schema.pessimistic
    col_phase = schema.phase
    col_feature = schema.feature_id
    col_story = schema.story_id

    for row in df.itertuples(index=False):
        task_id = str(getattr(row, col_id, "") or "")
        if not task_id:
            continue

        # Parse PERT values
        try:
            optimistic = float(getattr(row, col_optimistic, 0) or 0)
            likely = float(getattr(row, col_likely, 0) or 0)
            pessimistic = float(getattr(row, col_pessimistic, 0) or 0)
        except (ValueError, TypeError):
            continue

        pert_hours = (optimistic + 4 * likely + pessimistic) / 6
        result.total_tasks += 1
        result.total_hours_pert += pert_hours

        phase = (
            str(getattr(row, col_phase, "Unassigned") or "Unassigned")
            if has_phase
            else "Unassigned"
        )
        feature_id = str(getattr(row, col_feature, "") or "") if has_feature else ""
        story_id = str(getattr(row, col_story, "") or "") if has_story else ""

        # Aggregate by phase
        if phase not in result.by_phase:
            result.by_phase[phase] = PhaseAggregate(
                phase_id=phase,
                phase_name=phase,
            )
        result.by_phase[phase].add_task(
            task_id=task_id,
            optimistic=optimistic,
            likely=likely,
            pessimistic=pessimistic,
            feature_id=feature_id,
        )

        # Aggregate by feature
        if feature_id:
            if feature_id not in result.by_feature:
                result.by_feature[feature_id] = FeatureAggregate(
                    feature_id=feature_id,
                    feature_name=feature_id,
                    phase=phase,
                )
            result.by_feature[feature_id].add_task(
                task_id=task_id,
                optimistic=optimistic,
                likely=likely,
                pessimistic=pessimistic,
                story_id=story_id,
            )

        # Aggregate by story
        if story_id:
            if story_id not in result.by_story:
                result.by_story[story_id] = StoryAggregate(
                    story_id=story_id,
                    story_name=story_id,
                    feature_id=feature_id,
                    phase=phase,
                )
            result.by_story[story_id].add_task(
                task_id=task_id,
                optimistic=optimistic,
                likely=likely,
                pessimistic=pessimistic,
            )

    # Calculate costs
    result.total_cost = result.total_hours_pert * hourly_rate
    for phase_agg in result.by_phase.values():
        phase_agg.calculate_cost(hourly_rate)
    for feature_agg in result.by_feature.values():
        feature_agg.calculate_cost(hourly_rate)
    for story_agg in result.by_story.values():
        story_agg.calculate_cost(hourly_rate)

    return result


def get_phase_summary(
    df: pd.DataFrame,
    hourly_rate: float = 50.0,
) -> list[dict[str, Any]]:
    """Get phase-level cost summary.

    Args:
        df: DataFrame with task data.
        hourly_rate: Hourly rate for cost calculation.

    Returns:
        List of phase summaries sorted by phase ID.
    """
    result = aggregate_tasks_by_level(df, hourly_rate)
    phases = [
        {
            **p.to_dict(),
            "percentage": round(p.total_cost / result.total_cost * 100, 1)
            if result.total_cost > 0
            else 0,
        }
        for p in result.by_phase.values()
    ]
    return sorted(phases, key=lambda x: x["phase_id"])


def get_feature_summary(
    df: pd.DataFrame,
    hourly_rate: float = 50.0,
    phase_filter: str | None = None,
) -> list[dict[str, Any]]:
    """Get feature-level cost summary.

    Args:
        df: DataFrame with task data.
        hourly_rate: Hourly rate for cost calculation.
        phase_filter: Optional phase to filter by.

    Returns:
        List of feature summaries sorted by cost (descending).
    """
    result = aggregate_tasks_by_level(df, hourly_rate)
    features = [
        {
            **f.to_dict(),
            "percentage": round(f.total_cost / result.total_cost * 100, 1)
            if result.total_cost > 0
            else 0,
        }
        for f in result.by_feature.values()
        if phase_filter is None or f.phase == phase_filter
    ]
    return sorted(features, key=lambda x: x["total_cost"], reverse=True)


def get_story_summary(
    df: pd.DataFrame,
    hourly_rate: float = 50.0,
    feature_filter: str | None = None,
) -> list[dict[str, Any]]:
    """Get story-level cost summary.

    Args:
        df: DataFrame with task data.
        hourly_rate: Hourly rate for cost calculation.
        feature_filter: Optional feature to filter by.

    Returns:
        List of story summaries sorted by cost (descending).
    """
    result = aggregate_tasks_by_level(df, hourly_rate)
    stories = [
        {
            **s.to_dict(),
            "percentage": round(s.total_cost / result.total_cost * 100, 1)
            if result.total_cost > 0
            else 0,
        }
        for s in result.by_story.values()
        if feature_filter is None or s.feature_id == feature_filter
    ]
    return sorted(stories, key=lambda x: x["total_cost"], reverse=True)
