"""Overview Dashboard Validators.

Validates data availability for value-driven overview dashboard.
Shows informative banners when required data is missing.
"""

from dataclasses import dataclass, field
from typing import Any


@dataclass
class OverviewValidation:
    """Validation results for overview dashboard data."""

    has_milestone_dates: bool = False
    has_dependency_types: bool = False
    has_questions: bool = False
    has_cost_data: bool = False
    has_pricing_data: bool = False
    has_dsm_data: bool = False
    missing_columns: list[str] = field(default_factory=list)
    recommendations: list[str] = field(default_factory=list)

    @property
    def is_complete(self) -> bool:
        """Check if all value-driven data is available."""
        return (
            self.has_milestone_dates
            and self.has_dependency_types
            and self.has_questions
            and self.has_cost_data
        )

    @property
    def is_stakeholder_ready(self) -> bool:
        """Check if enough data exists for stakeholder presentation.

        Stakeholder view requires at least cost data for fallback estimates.
        Optional columns can be missing - we'll show graceful empty states.
        """
        return self.has_cost_data or self.has_dsm_data

    @property
    def data_quality_score(self) -> int:
        """Calculate data quality score (0-100) for analysts."""
        score = 0
        if self.has_cost_data:
            score += 25
        if self.has_pricing_data:
            score += 15
        if self.has_dsm_data:
            score += 15
        if self.has_questions:
            score += 15
        if self.has_milestone_dates:
            score += 15
        if self.has_dependency_types:
            score += 15
        return score

    @property
    def data_quality_label(self) -> str:
        """Get human-readable data quality label."""
        score = self.data_quality_score
        if score >= 85:
            return "Excellent"
        elif score >= 70:
            return "Good"
        elif score >= 50:
            return "Fair"
        else:
            return "Needs improvement"


def validate_overview_data(
    features: list[dict[str, Any]] | None,
    tasks: list[dict[str, Any]] | None,
    questions: list[dict[str, Any]] | None,
    cost_data: dict[str, Any] | None,
    pricing_data: dict[str, Any] | None,
    dsm_stats: dict[str, Any] | None,
) -> OverviewValidation:
    """Validate all data required for value-driven overview.

    Args:
        features: List of feature dictionaries from features.csv
        tasks: List of task dictionaries from tasks.csv
        questions: List of question dictionaries from questions.csv
        cost_data: Cost analysis data from cost_analysis.json
        pricing_data: Pricing data from pricing_analysis.json
        dsm_stats: DSM statistics with feedback loop counts

    Returns:
        OverviewValidation with status and recommendations
    """
    validation = OverviewValidation()
    missing = []
    recommendations = []

    # Check milestone dates in features
    has_milestones, milestone_msg = check_milestone_dates(features or [])
    validation.has_milestone_dates = has_milestones
    if not has_milestones:
        missing.append("Milestone_Date")
        recommendations.append(milestone_msg)

    # Check dependency types in tasks
    has_deps, deps_msg = check_dependency_types(tasks or [])
    validation.has_dependency_types = has_deps
    if not has_deps:
        missing.append("Dependency_Type")
        recommendations.append(deps_msg)

    # Check questions availability
    validation.has_questions = bool(questions and len(questions) > 0)
    if not validation.has_questions:
        recommendations.append("Add E2_4_questions.csv with pending decisions to track blockers")

    # Check cost data availability
    validation.has_cost_data = bool(cost_data)
    if not validation.has_cost_data:
        recommendations.append("Run Monte Carlo simulation to generate delivery estimates")

    # Check pricing data availability
    validation.has_pricing_data = bool(pricing_data)

    # Check DSM data availability
    validation.has_dsm_data = bool(dsm_stats and dsm_stats.get("total_tasks", 0) > 0)

    validation.missing_columns = missing
    validation.recommendations = recommendations

    return validation


def check_milestone_dates(features: list[dict[str, Any]]) -> tuple[bool, str]:
    """Check if any feature has Milestone_Date column.

    Args:
        features: List of feature dictionaries

    Returns:
        Tuple of (has_milestone_dates, recommendation_message)
    """
    if not features:
        return False, "Add Milestone_Date column to E2_3_features.csv for demo dates"

    # Check if any feature has a milestone_date field with a value
    for feature in features:
        # Check various possible column names
        milestone_value = (
            feature.get("milestone_date")
            or feature.get("Milestone_Date")
            or feature.get("Demo_Date")
            or feature.get("demo_date")
            or feature.get("Target_Date")
            or feature.get("target_date")
        )
        if milestone_value:
            return True, ""

    return False, "Add Milestone_Date column to E2_3_features.csv for time-to-demo"


def check_dependency_types(tasks: list[dict[str, Any]]) -> tuple[bool, str]:
    """Check if any task has Dependency_Type column.

    Args:
        tasks: List of task dictionaries

    Returns:
        Tuple of (has_dependency_types, recommendation_message)
    """
    if not tasks:
        return False, "Add Dependency_Type column to E3_4_tasks.csv"

    # Check if any task has a dependency_type field
    for task in tasks:
        dep_type = task.get("dependency_type") or task.get("Dependency_Type")
        if dep_type and dep_type.upper() in ("CLIENT", "VENDOR", "EXTERNAL"):
            return True, ""

    return (
        False,
        "Add Dependency_Type column (INTERNAL/CLIENT/VENDOR) to E3_4_tasks.csv",
    )


def check_open_questions(questions: list[dict[str, Any]]) -> tuple[bool, int]:
    """Check if there are open/pending questions.

    Args:
        questions: List of question dictionaries

    Returns:
        Tuple of (has_open_questions, count_of_open)
    """
    if not questions:
        return False, 0

    open_count = 0
    for q in questions:
        status = (q.get("status") or q.get("Status") or "").upper()
        if status in ("OPEN", "PENDING", "DEFERRED", ""):
            open_count += 1

    return open_count > 0, open_count
