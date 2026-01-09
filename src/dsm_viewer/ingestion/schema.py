"""Normalized data schema for DACU Viewer.

Provides unified Pydantic models for both DSM Planning and DACU methodology data.
"""

from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import Any

from pydantic import BaseModel, Field


class MethodologyType(str, Enum):
    """Type of planning methodology."""

    DSM_PLANNING = "dsm_planning"
    DACU = "dacu"


class TaskStatus(str, Enum):
    """Status of a task."""

    PENDING = "PENDING"
    IN_PROGRESS = "IN_PROGRESS"
    COMPLETED = "COMPLETED"
    BLOCKED = "BLOCKED"


class Priority(str, Enum):
    """Priority level."""

    HIGH = "High"
    MEDIUM = "Medium"
    LOW = "Low"


# =============================================================================
# DSM Planning Schema
# =============================================================================


class Persona(BaseModel):
    """User persona definition."""

    id: str = Field(..., description="Persona ID (e.g., P-01)")
    name: str = Field(..., description="Persona name")
    role: str = Field(..., description="Role type (Primary, Secondary, Stakeholder)")
    goals: str = Field(default="", description="Persona goals")
    pains: str = Field(default="", description="Pain points")
    behaviors: str = Field(default="", description="Behavioral patterns")
    technical_proficiency: str = Field(default="Medium", description="Technical level")
    permissions: str = Field(default="", description="System permissions")
    quote: str = Field(default="", description="Representative quote")


class SubProject(BaseModel):
    """Sub-project within the main project."""

    id: str = Field(..., description="Project ID")
    name: str = Field(..., description="Project name")
    description: str = Field(default="", description="Project description")


class Feature(BaseModel):
    """Feature/epic definition."""

    id: str = Field(..., description="Feature ID (e.g., UAE-FF-01)")
    project: str = Field(..., description="Parent project name")
    name: str = Field(..., description="Feature name")
    value_description: str = Field(default="", description="Value proposition")
    kpis: str = Field(default="", description="Key performance indicators")
    expected_roi: str = Field(default="", description="Expected ROI")
    is_mvp: bool = Field(default=False, description="Is MVP feature")
    business_priority: Priority = Field(default=Priority.MEDIUM)
    target_personas: list[str] = Field(default_factory=list)


class Story(BaseModel):
    """User story definition."""

    id: str = Field(..., description="Story ID (e.g., US-001)")
    feature_id: str = Field(..., description="Parent feature ID")
    persona_id: str = Field(..., description="Target persona ID")
    title: str = Field(..., description="Story title")
    user_story: str = Field(default="", description="User story text")
    acceptance_criteria: str = Field(default="", description="Acceptance criteria")
    priority: str = Field(default="Should", description="MoSCoW priority")
    story_points: float = Field(default=0, description="Story points")
    status: str = Field(default="Ready", description="Story status")
    invest_score: int = Field(default=0, description="INVEST score")
    dependencies: list[str] = Field(default_factory=list)


class Task(BaseModel):
    """Task with PERT estimates."""

    id: str = Field(..., description="Task ID (e.g., T-UAE-FF-01-001)")
    project: str = Field(default="", description="Project name")
    feature_id: str = Field(..., description="Parent feature ID")
    story_id: str = Field(default="", description="Parent story ID")
    persona_id: str = Field(default="", description="Actor persona ID")
    team: str = Field(default="DEV", description="Team assignment")
    name: str = Field(..., description="Task name")

    # PERT estimates (in days)
    optimistic: float = Field(default=1.0, ge=0)
    most_likely: float = Field(default=2.0, ge=0)
    pessimistic: float = Field(default=3.0, ge=0)

    # Dependencies
    feed_forwards: list[str] = Field(default_factory=list)
    feedbacks: list[str] = Field(default_factory=list)
    rework_probability: float = Field(default=0.0, ge=0, le=1)

    # Status
    priority: Priority = Field(default=Priority.MEDIUM)
    status: TaskStatus = Field(default=TaskStatus.PENDING)
    research_reference: str = Field(default="", description="Research doc reference")

    @property
    def pert_expected(self) -> float:
        """PERT expected value: (O + 4*ML + P) / 6."""
        return (self.optimistic + 4 * self.most_likely + self.pessimistic) / 6

    @property
    def pert_variance(self) -> float:
        """PERT variance: ((P - O) / 6)^2."""
        return ((self.pessimistic - self.optimistic) / 6) ** 2


class TestCase(BaseModel):
    """Test case definition."""

    id: str = Field(..., description="Test ID")
    story_id: str = Field(..., description="Parent story ID")
    title: str = Field(..., description="Test title")
    steps: str = Field(default="", description="Test steps")
    expected_result: str = Field(default="", description="Expected result")


class Question(BaseModel):
    """Open question requiring resolution."""

    id: str = Field(..., description="Question ID")
    question: str = Field(..., description="Question text")
    status: str = Field(default="Open", description="Resolution status")
    owner: str = Field(default="", description="Owner persona ID")
    answer: str = Field(default="", description="Answer if resolved")


class Metric(BaseModel):
    """Project metric definition."""

    id: str = Field(..., description="Metric ID")
    name: str = Field(..., description="Metric name")
    category: str = Field(..., description="Category (SCOPE, QUALITY, RISK, PROGRESS)")
    target_element: str = Field(default="Project", description="Target element")
    target_value: float = Field(default=0, description="Target value")
    unit: str = Field(default="count", description="Unit of measure")
    threshold_warning: float | None = Field(default=None, description="Warning threshold")
    threshold_critical: float | None = Field(default=None, description="Critical threshold")
    measurement_frequency: str = Field(default="Sprint", description="How often measured")
    owner: str = Field(default="", description="Owner persona ID")
    notes: str = Field(default="", description="Additional notes")


class EpicStatus(BaseModel):
    """Status of an execution epic."""

    status: str = Field(default="pending")
    started_at: datetime | None = Field(default=None)
    completed_at: datetime | None = Field(default=None)


class ExecutionState(BaseModel):
    """Execution workflow state."""

    version: str = Field(default="1.0")
    project_code: str = Field(default="")
    run_id: str = Field(default="")
    config_path: str = Field(default="")
    created_at: datetime | None = Field(default=None)
    updated_at: datetime | None = Field(default=None)
    epics: dict[str, EpicStatus] = Field(default_factory=dict)
    current_epic: int = Field(default=0)
    last_command: str = Field(default="")


class DSMPlanningData(BaseModel):
    """Complete DSM Planning methodology data."""

    personas: list[Persona] = Field(default_factory=list)
    projects: list[SubProject] = Field(default_factory=list)
    features: list[Feature] = Field(default_factory=list)
    stories: list[Story] = Field(default_factory=list)
    tasks: list[Task] = Field(default_factory=list)
    tests: list[TestCase] = Field(default_factory=list)
    questions: list[Question] = Field(default_factory=list)
    metrics: list[Metric] = Field(default_factory=list)
    execution_state: ExecutionState | None = Field(default=None)

    @property
    def total_pert_expected(self) -> float:
        """Total expected effort in days."""
        return sum(t.pert_expected for t in self.tasks)

    @property
    def mvp_features(self) -> list[Feature]:
        """Features marked as MVP."""
        return [f for f in self.features if f.is_mvp]


# =============================================================================
# DACU Schema
# =============================================================================


class PERTDistribution(BaseModel):
    """PERT probability distribution values."""

    p50: float = Field(..., description="50th percentile (median)")
    p85: float = Field(..., description="85th percentile")
    p95: float | None = Field(default=None, description="95th percentile")
    unit: str = Field(default="", description="Unit of measure")


class TeamConfig(BaseModel):
    """Team configuration for cost analysis."""

    devs: int = Field(default=3, description="Number of developers")
    hours_per_week_per_dev: float = Field(default=20.0)
    focus_factor: float = Field(default=0.65)


class CostConfig(BaseModel):
    """Cost configuration."""

    labor_rate_per_hour: float = Field(default=10.36)
    fixed_monthly: float = Field(default=700.0)


class PricingConfig(BaseModel):
    """Pricing configuration."""

    market_rate: float = Field(default=67.0)


class SlotCostAnalysis(BaseModel):
    """Cost analysis for a specific slot configuration."""

    slot_config: str = Field(..., description="Slot configuration ID")
    n_simulations: int = Field(default=1000)
    duration: PERTDistribution
    cost: PERTDistribution
    break_even_rate: PERTDistribution
    max_safe_discount: int = Field(default=0)
    safe_probability_threshold: float = Field(default=0.85)
    team: TeamConfig = Field(default_factory=TeamConfig)
    costs: CostConfig = Field(default_factory=CostConfig)
    pricing: PricingConfig = Field(default_factory=PricingConfig)


class DiscountScenario(BaseModel):
    """Discount viability scenario."""

    discount_pct: int = Field(..., description="Discount percentage")
    effective_rate: float = Field(..., description="Effective hourly rate")
    revenue_p50: float = Field(default=0)
    revenue_p85: float = Field(default=0)
    cost_p50: float = Field(default=0)
    cost_p85: float = Field(default=0)
    margin_p50: float = Field(default=0)
    margin_p85: float = Field(default=0)
    margin_pct_p50: float = Field(default=0)
    profit_probability: float = Field(default=0)
    is_safe: bool = Field(default=False)
    slot_config: str = Field(default="")


class PriceAnalysis(BaseModel):
    """Analysis for a specific price point."""

    price: float
    cost_p85: float
    total_hours_p85: float
    profit_expected: float
    profit_p15: float
    profit_p50: float
    profit_p85: float
    margin_expected: float
    margin_p15: float
    loss_probability: float
    loss_amount_if_loss: float


class PricingAnalysis(BaseModel):
    """Complete pricing analysis for a slot."""

    cost_basis: dict[str, float] = Field(default_factory=dict)
    recommended_prices: dict[str, float] = Field(default_factory=dict)
    price_analyses: list[PriceAnalysis] = Field(default_factory=list)
    constraints: dict[str, float] = Field(default_factory=dict)


class DSMNode(BaseModel):
    """Node in the DSM graph."""

    id: str = Field(..., description="Task ID with name")
    task_id: str = Field(default="", description="Extracted task ID")
    task_name: str = Field(default="", description="Extracted task name")
    optimistic: float = Field(default=1.0)
    most_likely: float = Field(default=2.0)
    pessimistic: float = Field(default=3.0)
    cluster: str | None = Field(default=None)
    color: str | None = Field(default=None)
    in_edges: list[str] = Field(default_factory=list)
    out_edges: list[str] = Field(default_factory=list)

    @property
    def is_feedback(self) -> bool:
        """Has incoming feedback edges (rework potential)."""
        return len(self.in_edges) > 0


class DSMStats(BaseModel):
    """DSM analysis statistics."""

    total_tasks: int = Field(default=0)
    total_dependencies: int = Field(default=0)
    feedback_loops: int = Field(default=0)
    clusters_count: int = Field(default=0)
    coupling_density: float = Field(default=0.0)


class DSMGraph(BaseModel):
    """Complete DSM graph data."""

    nodes: list[DSMNode] = Field(default_factory=list)
    clusters: list[str] = Field(default_factory=list)
    stats: DSMStats = Field(default_factory=DSMStats)


class AnalysisMetadata(BaseModel):
    """DACU analysis metadata."""

    analysis_type: str = Field(default="dsm_analysis")
    timestamp: datetime | None = Field(default=None)
    input_path: str = Field(default="")
    input_filename: str = Field(default="")
    output_directory: str = Field(default="")
    config: dict[str, Any] = Field(default_factory=dict)


class DACUData(BaseModel):
    """Complete DACU methodology data."""

    metadata: AnalysisMetadata = Field(default_factory=AnalysisMetadata)
    cost_analysis: dict[str, SlotCostAnalysis] = Field(default_factory=dict)
    dsm_graph: DSMGraph = Field(default_factory=DSMGraph)
    discount_viability: list[DiscountScenario] = Field(default_factory=list)
    pricing_analysis: dict[str, PricingAnalysis] = Field(default_factory=dict)


# =============================================================================
# Unified Project Schema
# =============================================================================


class ProjectInfo(BaseModel):
    """Project identity information."""

    id: str = Field(..., description="Unique project identifier")
    name: str = Field(..., description="Project display name")
    code: str = Field(default="", description="Project code")
    run_id: str = Field(default="", description="Execution run ID")
    source_type: str = Field(default="local", description="Data source type")
    source_path: str = Field(default="", description="Path to project data")

    # Timestamps
    created_at: datetime | None = Field(default=None)
    updated_at: datetime | None = Field(default=None)

    # Methodology availability
    has_dsm_planning: bool = Field(default=False)
    has_dacu: bool = Field(default=False)


class UnifiedProject(BaseModel):
    """Complete project with both methodology data."""

    info: ProjectInfo
    dsm_data: DSMPlanningData | None = Field(default=None)
    dacu_data: DACUData | None = Field(default=None)

    @property
    def has_complete_data(self) -> bool:
        """Has both DSM Planning and DACU data."""
        return self.dsm_data is not None and self.dacu_data is not None

    @property
    def feature_count(self) -> int:
        """Total number of features."""
        if self.dsm_data:
            return len(self.dsm_data.features)
        return 0

    @property
    def task_count(self) -> int:
        """Total number of tasks."""
        if self.dsm_data:
            return len(self.dsm_data.tasks)
        return 0
