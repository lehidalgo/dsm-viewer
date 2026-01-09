"""Ingestion module for DACU Viewer.

Provides loaders and schemas for both DSM Planning and DACU methodology data.
"""

from .dacu_loader import DACULoader, load_dacu
from .discovery import DiscoveredProject, MethodologyMarkers, ProjectDiscovery, discover_projects
from .drive_loader import (
    DriveDataLoader,
    DriveProject,
    DriveProjectDiscovery,
    DriveProjectLoader,
    to_discovered_project,
)
from .dsm_loader import DSMPlanningLoader, load_dsm_planning
from .project_loader import ProjectLoader, load_project
from .schema import (
    AnalysisMetadata,
    CostConfig,
    DACUData,
    DiscountScenario,
    DSMGraph,
    DSMNode,
    DSMPlanningData,
    DSMStats,
    EpicStatus,
    ExecutionState,
    Feature,
    MethodologyType,
    Metric,
    Persona,
    PERTDistribution,
    PriceAnalysis,
    PricingAnalysis,
    PricingConfig,
    Priority,
    ProjectInfo,
    Question,
    SlotCostAnalysis,
    Story,
    SubProject,
    Task,
    TaskStatus,
    TeamConfig,
    TestCase,
    UnifiedProject,
)
from .unified_loader import UnifiedProjectLoader, create_loader
from .validation import (
    DataValidator,
    ValidationIssue,
    ValidationResult,
    ValidationSeverity,
    validate_project,
)

__all__ = [
    # Discovery
    "DiscoveredProject",
    "MethodologyMarkers",
    "ProjectDiscovery",
    "discover_projects",
    # DSM Planning Loader
    "DSMPlanningLoader",
    "load_dsm_planning",
    # DACU Loader
    "DACULoader",
    "load_dacu",
    # Project Loader
    "ProjectLoader",
    "load_project",
    # Drive Loader
    "DriveProject",
    "DriveProjectDiscovery",
    "DriveDataLoader",
    "DriveProjectLoader",
    "to_discovered_project",
    # Unified Loader
    "UnifiedProjectLoader",
    "create_loader",
    # Enums
    "MethodologyType",
    "TaskStatus",
    "Priority",
    # DSM Planning Schema
    "DSMPlanningData",
    "Persona",
    "SubProject",
    "Feature",
    "Story",
    "Task",
    "TestCase",
    "Question",
    "Metric",
    "EpicStatus",
    "ExecutionState",
    # DACU Schema
    "PERTDistribution",
    "TeamConfig",
    "CostConfig",
    "PricingConfig",
    "SlotCostAnalysis",
    "DiscountScenario",
    "PriceAnalysis",
    "PricingAnalysis",
    "DSMNode",
    "DSMStats",
    "DSMGraph",
    "AnalysisMetadata",
    "DACUData",
    # Unified Schema
    "ProjectInfo",
    "UnifiedProject",
    # Validation
    "DataValidator",
    "ValidationIssue",
    "ValidationResult",
    "ValidationSeverity",
    "validate_project",
]
