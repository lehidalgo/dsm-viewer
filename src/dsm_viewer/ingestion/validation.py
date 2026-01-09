"""Data validation rules for DACU Viewer.

Provides comprehensive validation for DSM Planning and DACU data.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from enum import Enum

from .schema import DACUData, DSMPlanningData, UnifiedProject

logger = logging.getLogger(__name__)


class ValidationSeverity(str, Enum):
    """Severity level for validation issues."""

    ERROR = "error"
    WARNING = "warning"
    INFO = "info"


@dataclass
class ValidationIssue:
    """A single validation issue."""

    severity: ValidationSeverity
    category: str
    message: str
    field: str | None = None
    value: str | None = None


@dataclass
class ValidationResult:
    """Result of validation with all issues found."""

    issues: list[ValidationIssue]

    @property
    def is_valid(self) -> bool:
        """Check if validation passed (no errors)."""
        return not any(i.severity == ValidationSeverity.ERROR for i in self.issues)

    @property
    def errors(self) -> list[ValidationIssue]:
        """Get all error-level issues."""
        return [i for i in self.issues if i.severity == ValidationSeverity.ERROR]

    @property
    def warnings(self) -> list[ValidationIssue]:
        """Get all warning-level issues."""
        return [i for i in self.issues if i.severity == ValidationSeverity.WARNING]

    def add_error(
        self,
        category: str,
        message: str,
        field: str | None = None,
        value: str | None = None,
    ) -> None:
        """Add an error-level issue."""
        self.issues.append(
            ValidationIssue(
                severity=ValidationSeverity.ERROR,
                category=category,
                message=message,
                field=field,
                value=value,
            )
        )

    def add_warning(
        self,
        category: str,
        message: str,
        field: str | None = None,
        value: str | None = None,
    ) -> None:
        """Add a warning-level issue."""
        self.issues.append(
            ValidationIssue(
                severity=ValidationSeverity.WARNING,
                category=category,
                message=message,
                field=field,
                value=value,
            )
        )


class DataValidator:
    """Validates DSM Planning and DACU data."""

    def validate_project(self, project: UnifiedProject) -> ValidationResult:
        """Validate a complete project.

        Args:
            project: Project to validate.

        Returns:
            ValidationResult with all issues found.
        """
        result = ValidationResult(issues=[])

        # Validate project info
        self._validate_project_info(project, result)

        # Validate DSM Planning data if present
        if project.dsm_data:
            self._validate_dsm_data(project.dsm_data, result)
        else:
            result.add_warning("completeness", "Missing DSM Planning data")

        # Validate DACU data if present
        if project.dacu_data:
            self._validate_dacu_data(project.dacu_data, result)
        else:
            result.add_warning("completeness", "Missing DACU data")

        # Cross-validate if both datasets present
        if project.dsm_data and project.dacu_data:
            self._cross_validate(project.dsm_data, project.dacu_data, result)

        return result

    def _validate_project_info(self, project: UnifiedProject, result: ValidationResult) -> None:
        """Validate project info fields."""
        if not project.info.id:
            result.add_error("project_info", "Project ID is required", field="id")

        if not project.info.name:
            result.add_error("project_info", "Project name is required", field="name")

    def _validate_dsm_data(self, data: DSMPlanningData, result: ValidationResult) -> None:
        """Validate DSM Planning data."""
        # Check required data
        if not data.features:
            result.add_warning("dsm_planning", "No features defined")

        if not data.tasks:
            result.add_warning("dsm_planning", "No tasks defined")

        if not data.personas:
            result.add_warning("dsm_planning", "No personas defined")

        # Validate features
        self._validate_features(data, result)

        # Validate tasks
        self._validate_tasks(data, result)

        # Validate stories
        self._validate_stories(data, result)

    def _validate_features(self, data: DSMPlanningData, result: ValidationResult) -> None:
        """Validate feature definitions."""
        feature_ids = set()

        for feature in data.features:
            # Check for duplicate IDs
            if feature.id in feature_ids:
                result.add_error(
                    "features",
                    f"Duplicate feature ID: {feature.id}",
                    field="id",
                    value=feature.id,
                )
            feature_ids.add(feature.id)

            # Check for missing required fields
            if not feature.name:
                result.add_warning(
                    "features",
                    f"Feature {feature.id} has no name",
                    field="name",
                )

            # Validate persona references
            persona_ids = {p.id for p in data.personas}
            for persona_id in feature.target_personas:
                if persona_id and persona_id not in persona_ids:
                    result.add_warning(
                        "features",
                        f"Feature {feature.id} references unknown persona: {persona_id}",
                        field="target_personas",
                        value=persona_id,
                    )

    def _validate_tasks(self, data: DSMPlanningData, result: ValidationResult) -> None:
        """Validate task definitions."""
        task_ids = set()
        feature_ids = {f.id for f in data.features}

        for task in data.tasks:
            # Check for duplicate IDs
            if task.id in task_ids:
                result.add_error(
                    "tasks",
                    f"Duplicate task ID: {task.id}",
                    field="id",
                    value=task.id,
                )
            task_ids.add(task.id)

            # Validate PERT estimates
            if task.optimistic > task.most_likely:
                result.add_warning(
                    "tasks",
                    f"Task {task.id}: optimistic > most_likely",
                    field="optimistic",
                    value=f"{task.optimistic} > {task.most_likely}",
                )

            if task.most_likely > task.pessimistic:
                result.add_warning(
                    "tasks",
                    f"Task {task.id}: most_likely > pessimistic",
                    field="most_likely",
                    value=f"{task.most_likely} > {task.pessimistic}",
                )

            # Validate feature reference
            if task.feature_id and task.feature_id not in feature_ids:
                result.add_warning(
                    "tasks",
                    f"Task {task.id} references unknown feature: {task.feature_id}",
                    field="feature_id",
                    value=task.feature_id,
                )

            # Validate rework probability
            if task.rework_probability < 0 or task.rework_probability > 1:
                result.add_error(
                    "tasks",
                    f"Task {task.id}: rework_probability must be between 0 and 1",
                    field="rework_probability",
                    value=str(task.rework_probability),
                )

        # Validate dependencies
        for task in data.tasks:
            for dep_id in task.feed_forwards:
                if dep_id not in task_ids:
                    result.add_warning(
                        "tasks",
                        f"Task {task.id} has unknown feedforward: {dep_id}",
                        field="feed_forwards",
                        value=dep_id,
                    )

            for dep_id in task.feedbacks:
                if dep_id not in task_ids:
                    result.add_warning(
                        "tasks",
                        f"Task {task.id} has unknown feedback: {dep_id}",
                        field="feedbacks",
                        value=dep_id,
                    )

    def _validate_stories(self, data: DSMPlanningData, result: ValidationResult) -> None:
        """Validate story definitions."""
        story_ids = set()
        feature_ids = {f.id for f in data.features}
        persona_ids = {p.id for p in data.personas}

        for story in data.stories:
            # Check for duplicate IDs
            if story.id in story_ids:
                result.add_error(
                    "stories",
                    f"Duplicate story ID: {story.id}",
                    field="id",
                    value=story.id,
                )
            story_ids.add(story.id)

            # Validate feature reference
            if story.feature_id and story.feature_id not in feature_ids:
                result.add_warning(
                    "stories",
                    f"Story {story.id} references unknown feature: {story.feature_id}",
                    field="feature_id",
                    value=story.feature_id,
                )

            # Validate persona reference
            if story.persona_id and story.persona_id not in persona_ids:
                result.add_warning(
                    "stories",
                    f"Story {story.id} references unknown persona: {story.persona_id}",
                    field="persona_id",
                    value=story.persona_id,
                )

    def _validate_dacu_data(self, data: DACUData, result: ValidationResult) -> None:
        """Validate DACU data."""
        # Validate cost analysis
        self._validate_cost_analysis(data, result)

        # Validate DSM graph
        self._validate_dsm_graph(data, result)

        # Validate discount viability
        self._validate_discount_viability(data, result)

    def _validate_cost_analysis(self, data: DACUData, result: ValidationResult) -> None:
        """Validate cost analysis data."""
        if not data.cost_analysis:
            result.add_warning("dacu", "No cost analysis data")
            return

        for slot_id, slot in data.cost_analysis.items():
            # Validate PERT distribution consistency
            if slot.duration.p50 > slot.duration.p85:
                result.add_warning(
                    "cost_analysis",
                    f"Slot {slot_id}: duration p50 > p85",
                    field="duration",
                )

            if slot.cost.p50 > slot.cost.p85:
                result.add_warning(
                    "cost_analysis",
                    f"Slot {slot_id}: cost p50 > p85",
                    field="cost",
                )

            # Validate team config
            if slot.team.devs <= 0:
                result.add_error(
                    "cost_analysis",
                    f"Slot {slot_id}: team.devs must be positive",
                    field="team.devs",
                    value=str(slot.team.devs),
                )

            if slot.team.focus_factor <= 0 or slot.team.focus_factor > 1:
                result.add_warning(
                    "cost_analysis",
                    f"Slot {slot_id}: focus_factor should be between 0 and 1",
                    field="team.focus_factor",
                    value=str(slot.team.focus_factor),
                )

    def _validate_dsm_graph(self, data: DACUData, result: ValidationResult) -> None:
        """Validate DSM graph data."""
        if not data.dsm_graph.nodes:
            result.add_warning("dacu", "No DSM graph nodes")
            return

        node_ids = {n.id for n in data.dsm_graph.nodes}

        for node in data.dsm_graph.nodes:
            # Validate PERT estimates
            if node.optimistic > node.most_likely:
                result.add_warning(
                    "dsm_graph",
                    f"Node {node.task_id}: optimistic > most_likely",
                    field="optimistic",
                )

            if node.most_likely > node.pessimistic:
                result.add_warning(
                    "dsm_graph",
                    f"Node {node.task_id}: most_likely > pessimistic",
                    field="most_likely",
                )

            # Validate edge references
            for edge in node.out_edges:
                if edge not in node_ids:
                    result.add_warning(
                        "dsm_graph",
                        f"Node {node.task_id} has dangling out_edge: {edge[:50]}...",
                        field="out_edges",
                    )

    def _validate_discount_viability(self, data: DACUData, result: ValidationResult) -> None:
        """Validate discount viability data."""
        if not data.discount_viability:
            result.add_warning("dacu", "No discount viability data")
            return

        for scenario in data.discount_viability:
            # Validate discount percentage range
            if scenario.discount_pct < 0 or scenario.discount_pct > 100:
                result.add_warning(
                    "discount_viability",
                    f"Invalid discount percentage: {scenario.discount_pct}",
                    field="discount_pct",
                    value=str(scenario.discount_pct),
                )

            # Validate profit probability
            if scenario.profit_probability < 0 or scenario.profit_probability > 1:
                result.add_warning(
                    "discount_viability",
                    f"Invalid profit probability: {scenario.profit_probability}",
                    field="profit_probability",
                    value=str(scenario.profit_probability),
                )

    def _cross_validate(
        self,
        dsm_data: DSMPlanningData,
        dacu_data: DACUData,
        result: ValidationResult,
    ) -> None:
        """Cross-validate DSM Planning and DACU data."""
        # Compare task counts
        dsm_task_count = len(dsm_data.tasks)
        dacu_node_count = len(dacu_data.dsm_graph.nodes)

        if dsm_task_count != dacu_node_count:
            result.add_warning(
                "cross_validation",
                f"Task count mismatch: DSM has {dsm_task_count}, DACU has {dacu_node_count}",
            )

        # Compare PERT estimates
        dsm_total = dsm_data.total_pert_expected
        dacu_total = sum(
            (n.optimistic + 4 * n.most_likely + n.pessimistic) / 6
            for n in dacu_data.dsm_graph.nodes
        )

        if abs(dsm_total - dacu_total) > 0.1:
            result.add_warning(
                "cross_validation",
                f"PERT total mismatch: DSM={dsm_total:.1f}, DACU={dacu_total:.1f}",
            )


def validate_project(project: UnifiedProject) -> ValidationResult:
    """Convenience function to validate a project.

    Args:
        project: Project to validate.

    Returns:
        ValidationResult with all issues found.
    """
    validator = DataValidator()
    return validator.validate_project(project)
