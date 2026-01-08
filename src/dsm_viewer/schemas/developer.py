"""Developer weighting configuration schemas.

Provides Pydantic models for configuring developer seniority levels,
hourly rates, and cost calculations based on team composition.
"""

from __future__ import annotations

from datetime import date
from enum import Enum
from typing import Any

from pydantic import BaseModel, Field, field_validator


class SeniorityLevel(str, Enum):
    """Developer seniority levels."""

    JUNIOR = "junior"
    MID = "mid"
    SENIOR = "senior"


class SeniorityRate(BaseModel):
    """Rate configuration for a seniority level."""

    hourly_rate: float = Field(ge=0, description="Hourly rate in currency")
    currency: str = Field(default="EUR", description="Currency code")
    focus_factor_modifier: float = Field(
        default=1.0,
        ge=0.5,
        le=2.0,
        description="Modifier applied to focus factor for this seniority",
    )
    description: str = Field(default="", description="Description of this seniority level")

    model_config = {"extra": "forbid"}


class Developer(BaseModel):
    """Individual developer configuration."""

    id: str = Field(description="Unique developer identifier")
    name: str = Field(description="Developer display name")
    seniority: SeniorityLevel = Field(description="Seniority level")
    hourly_rate_override: float | None = Field(
        default=None,
        ge=0,
        description="Override hourly rate (if different from seniority default)",
    )
    team: str = Field(default="default", description="Team assignment")
    active: bool = Field(default=True, description="Whether developer is active")

    model_config = {"extra": "forbid"}


class RoundingConfig(BaseModel):
    """Rounding configuration for cost calculations."""

    cost_decimals: int = Field(default=2, ge=0, le=4, description="Decimals for cost values")
    hours_decimals: int = Field(default=2, ge=0, le=4, description="Decimals for hour values")
    rate_decimals: int = Field(default=2, ge=0, le=4, description="Decimals for rate values")

    model_config = {"extra": "forbid"}


class DeveloperWeightingConfig(BaseModel):
    """Complete developer weighting configuration."""

    enabled: bool = Field(default=False, description="Whether developer weighting is enabled")

    seniority_rates: dict[SeniorityLevel, SeniorityRate] = Field(
        default_factory=lambda: {
            SeniorityLevel.JUNIOR: SeniorityRate(
                hourly_rate=25.00,
                description="Junior developer (0-2 years experience)",
            ),
            SeniorityLevel.MID: SeniorityRate(
                hourly_rate=50.00,
                description="Mid-level developer (2-5 years experience)",
            ),
            SeniorityLevel.SENIOR: SeniorityRate(
                hourly_rate=85.00,
                description="Senior developer (5+ years experience)",
            ),
        },
        description="Hourly rates by seniority level",
    )

    developers: list[Developer] = Field(
        default_factory=list,
        description="List of individual developer configurations",
    )

    rounding: RoundingConfig = Field(
        default_factory=RoundingConfig,
        description="Rounding configuration for calculations",
    )

    currency: str = Field(default="EUR", description="Default currency code")

    effective_date: date | None = Field(
        default=None,
        description="Date from which this configuration is effective",
    )

    version: str = Field(default="1.0", description="Configuration version")

    model_config = {"extra": "forbid"}

    @field_validator("developers")
    @classmethod
    def validate_unique_developer_ids(cls, developers: list[Developer]) -> list[Developer]:
        """Ensure all developer IDs are unique."""
        seen_ids: set[str] = set()
        for dev in developers:
            if dev.id in seen_ids:
                msg = f"Duplicate developer ID: {dev.id}"
                raise ValueError(msg)
            seen_ids.add(dev.id)
        return developers

    def get_rate_for_developer(self, dev_id: str) -> float:
        """Get effective hourly rate for a developer.

        Args:
            dev_id: Developer ID.

        Returns:
            Hourly rate for the developer.
        """
        dev = self.get_developer(dev_id)
        if dev:
            if dev.hourly_rate_override is not None:
                return dev.hourly_rate_override
            return self.seniority_rates[dev.seniority].hourly_rate
        # Unknown developer - return mid rate as default
        return self.seniority_rates[SeniorityLevel.MID].hourly_rate

    def get_developer(self, dev_id: str) -> Developer | None:
        """Get developer by ID.

        Args:
            dev_id: Developer ID.

        Returns:
            Developer if found, None otherwise.
        """
        return next((d for d in self.developers if d.id == dev_id), None)

    def get_seniority_rate(self, seniority: SeniorityLevel) -> SeniorityRate:
        """Get rate configuration for a seniority level.

        Args:
            seniority: Seniority level.

        Returns:
            SeniorityRate configuration.
        """
        return self.seniority_rates.get(
            seniority,
            SeniorityRate(hourly_rate=50.00),  # Default to mid-level rate
        )

    def get_blended_rate(self, developer_ids: list[str]) -> float:
        """Calculate blended hourly rate for a group of developers.

        Args:
            developer_ids: List of developer IDs.

        Returns:
            Average hourly rate across all developers.
        """
        if not developer_ids:
            return self.seniority_rates[SeniorityLevel.MID].hourly_rate

        rates = [self.get_rate_for_developer(dev_id) for dev_id in developer_ids]
        return sum(rates) / len(rates)

    def list_developers_by_seniority(
        self,
        seniority: SeniorityLevel,
        active_only: bool = True,
    ) -> list[Developer]:
        """List developers at a specific seniority level.

        Args:
            seniority: Seniority level to filter by.
            active_only: Only include active developers.

        Returns:
            List of matching developers.
        """
        return [
            dev
            for dev in self.developers
            if dev.seniority == seniority and (not active_only or dev.active)
        ]

    def get_team_composition(self) -> dict[str, Any]:
        """Get team composition summary.

        Returns:
            Dictionary with team composition statistics.
        """
        composition: dict[SeniorityLevel, int] = dict.fromkeys(SeniorityLevel, 0)
        total_active = 0

        for dev in self.developers:
            if dev.active:
                composition[dev.seniority] += 1
                total_active += 1

        # Calculate weighted average rate
        total_rate = 0.0
        for level, count in composition.items():
            total_rate += self.seniority_rates[level].hourly_rate * count

        avg_rate = total_rate / total_active if total_active > 0 else 0

        return {
            "total_developers": len(self.developers),
            "active_developers": total_active,
            "by_seniority": {level.value: count for level, count in composition.items()},
            "average_hourly_rate": round(avg_rate, 2),
            "currency": self.currency,
        }


class TaskDeveloperAssignment(BaseModel):
    """Developer assignment for a task."""

    task_id: str = Field(description="Task identifier")
    developer_ids: list[str] = Field(description="Assigned developer IDs")
    allocation_percentages: list[float] | None = Field(
        default=None,
        description="Work allocation per developer (sums to 1.0)",
    )

    model_config = {"extra": "forbid"}

    @field_validator("allocation_percentages")
    @classmethod
    def validate_allocations(cls, allocations: list[float] | None, info: Any) -> list[float] | None:
        """Validate allocation percentages sum to 1.0."""
        if allocations is None:
            return None
        if abs(sum(allocations) - 1.0) > 0.001:
            msg = f"Allocation percentages must sum to 1.0, got {sum(allocations)}"
            raise ValueError(msg)
        return allocations

    def get_effective_allocations(self) -> list[float]:
        """Get effective allocations (equal split if not specified)."""
        if self.allocation_percentages:
            return self.allocation_percentages
        n = len(self.developer_ids)
        return [1.0 / n] * n if n > 0 else []


class DeveloperCostBreakdown(BaseModel):
    """Cost breakdown for a developer on a task or rollup."""

    developer_id: str = Field(description="Developer ID")
    developer_name: str = Field(default="", description="Developer name")
    seniority: SeniorityLevel = Field(description="Seniority level")
    hours: float = Field(ge=0, description="Hours worked")
    hourly_rate: float = Field(ge=0, description="Hourly rate used")
    cost: float = Field(ge=0, description="Total cost")

    model_config = {"extra": "forbid"}


class TaskCostResult(BaseModel):
    """Result of calculating cost for a task with developer weighting."""

    task_id: str = Field(description="Task identifier")
    total_hours: float = Field(ge=0, description="Total hours for task")
    total_cost: float = Field(ge=0, description="Total cost for task")
    blended_rate: float = Field(ge=0, description="Blended hourly rate")
    developer_breakdown: list[DeveloperCostBreakdown] = Field(
        default_factory=list,
        description="Cost breakdown by developer",
    )
    is_unassigned: bool = Field(
        default=False,
        description="Whether task has no developer assignment",
    )

    model_config = {"extra": "forbid"}


class RollupCostResult(BaseModel):
    """Result of calculating cost rollup for a group of tasks."""

    level: str = Field(description="Rollup level (project/phase/feature/story)")
    level_id: str = Field(description="Identifier for this level")
    total_hours: float = Field(ge=0, description="Total hours across all tasks")
    total_cost: float = Field(ge=0, description="Total cost across all tasks")
    task_count: int = Field(ge=0, description="Number of tasks included")
    blended_rate: float = Field(ge=0, description="Average blended hourly rate")
    by_developer: dict[str, DeveloperCostBreakdown] = Field(
        default_factory=dict,
        description="Cost breakdown by developer",
    )
    by_seniority: dict[str, float] = Field(
        default_factory=dict,
        description="Cost breakdown by seniority level",
    )
    unassigned_cost: float = Field(
        default=0,
        ge=0,
        description="Cost for tasks without developer assignment",
    )

    model_config = {"extra": "forbid"}
