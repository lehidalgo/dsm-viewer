"""DSM Planning data loader.

Parses all E*_*.csv files and JSON exports from DSM Planning methodology.
"""

from __future__ import annotations

import csv
import json
import logging
from datetime import datetime
from pathlib import Path

from .schema import (
    DSMPlanningData,
    EpicStatus,
    ExecutionState,
    Feature,
    Metric,
    Persona,
    Priority,
    Question,
    Story,
    SubProject,
    Task,
    TaskStatus,
    TestCase,
)

logger = logging.getLogger(__name__)


def _parse_bool(value: str) -> bool:
    """Parse boolean from string."""
    return value.lower() in ("true", "yes", "1", "y")


def _parse_priority(value: str) -> Priority:
    """Parse priority from string."""
    value = value.strip().title()
    if value in ("High", "Critical"):
        return Priority.HIGH
    if value in ("Low", "Nice"):
        return Priority.LOW
    return Priority.MEDIUM


def _parse_task_status(value: str) -> TaskStatus:
    """Parse task status from string."""
    value = value.strip().upper()
    if value in ("PENDING", "TODO", "NOT_STARTED"):
        return TaskStatus.PENDING
    if value in ("IN_PROGRESS", "WIP", "DOING"):
        return TaskStatus.IN_PROGRESS
    if value in ("COMPLETED", "DONE", "FINISHED"):
        return TaskStatus.COMPLETED
    if value in ("BLOCKED", "WAITING"):
        return TaskStatus.BLOCKED
    return TaskStatus.PENDING


def _parse_list(value: str) -> list[str]:
    """Parse comma-separated list from string."""
    if not value or value.strip() == "":
        return []
    return [item.strip() for item in value.split(",") if item.strip()]


def _parse_float(value: str, default: float = 0.0) -> float:
    """Parse float from string with default."""
    try:
        return float(value) if value and value.strip() else default
    except (ValueError, TypeError):
        return default


def _read_csv(path: Path) -> list[dict[str, str]]:
    """Read CSV file and return list of row dictionaries."""
    if not path.exists():
        logger.debug(f"CSV file not found: {path}")
        return []

    try:
        with path.open(encoding="utf-8") as f:
            reader = csv.DictReader(f)
            return list(reader)
    except (csv.Error, UnicodeDecodeError) as e:
        logger.warning(f"Error reading CSV {path}: {e}")
        return []


def _read_json(path: Path) -> dict | list | None:
    """Read JSON file and return parsed data."""
    if not path.exists():
        logger.debug(f"JSON file not found: {path}")
        return None

    try:
        with path.open(encoding="utf-8") as f:
            return json.load(f)
    except (json.JSONDecodeError, UnicodeDecodeError) as e:
        logger.warning(f"Error reading JSON {path}: {e}")
        return None


class DSMPlanningLoader:
    """Loads and parses DSM Planning methodology data."""

    def __init__(self, base_path: Path) -> None:
        """Initialize loader with base path.

        Args:
            base_path: Path to DSM Planning data directory.
        """
        self.base_path = Path(base_path)

    def load(self) -> DSMPlanningData:
        """Load all DSM Planning data.

        Returns:
            Complete DSMPlanningData object.
        """
        return DSMPlanningData(
            personas=self._load_personas(),
            projects=self._load_projects(),
            features=self._load_features(),
            stories=self._load_stories(),
            tasks=self._load_tasks(),
            tests=self._load_tests(),
            questions=self._load_questions(),
            metrics=self._load_metrics(),
            execution_state=self._load_execution_state(),
        )

    def _load_personas(self) -> list[Persona]:
        """Load personas from E2_1_personas.csv."""
        rows = _read_csv(self.base_path / "E2_1_personas.csv")
        personas = []

        for row in rows:
            try:
                personas.append(
                    Persona(
                        id=row.get("Persona_ID", row.get("ID", "")),
                        name=row.get("Name", ""),
                        role=row.get("Role", ""),
                        goals=row.get("Goals", ""),
                        pains=row.get("Pains", ""),
                        behaviors=row.get("Behaviors", ""),
                        technical_proficiency=row.get("Technical_Proficiency", "Medium"),
                        permissions=row.get("Permissions", ""),
                        quote=row.get("Quote", ""),
                    )
                )
            except Exception as e:
                logger.warning(f"Error parsing persona row: {e}")

        logger.info(f"Loaded {len(personas)} personas")
        return personas

    def _load_projects(self) -> list[SubProject]:
        """Load sub-projects from E2_2_projects.csv."""
        rows = _read_csv(self.base_path / "E2_2_projects.csv")
        projects = []

        for row in rows:
            try:
                projects.append(
                    SubProject(
                        id=row.get("ID", row.get("Project_ID", "")),
                        name=row.get("Name", row.get("Project", "")),
                        description=row.get("Description", ""),
                    )
                )
            except Exception as e:
                logger.warning(f"Error parsing project row: {e}")

        logger.info(f"Loaded {len(projects)} sub-projects")
        return projects

    def _load_features(self) -> list[Feature]:
        """Load features from E2_3_features.csv."""
        rows = _read_csv(self.base_path / "E2_3_features.csv")
        features = []

        for row in rows:
            try:
                # Parse MVP field
                mvp_value = row.get("MVP", "No")
                is_mvp = _parse_bool(mvp_value) if mvp_value else False

                # Parse target personas
                personas_str = row.get("Target_Personas", "")
                target_personas = _parse_list(personas_str)

                features.append(
                    Feature(
                        id=row.get("ID", row.get("Feature_ID", "")),
                        project=row.get("Project", ""),
                        name=row.get("Name", ""),
                        value_description=row.get("Value_Description", ""),
                        kpis=row.get("KPIs", ""),
                        expected_roi=row.get("Expected_ROI", ""),
                        is_mvp=is_mvp,
                        business_priority=_parse_priority(row.get("Business_Priority", "Medium")),
                        target_personas=target_personas,
                    )
                )
            except Exception as e:
                logger.warning(f"Error parsing feature row: {e}")

        logger.info(f"Loaded {len(features)} features")
        return features

    def _load_stories(self) -> list[Story]:
        """Load user stories from E3_1_stories.csv."""
        rows = _read_csv(self.base_path / "E3_1_stories.csv")
        stories = []

        for row in rows:
            try:
                stories.append(
                    Story(
                        id=row.get("Story_ID", row.get("ID", "")),
                        feature_id=row.get("Feature_ID", ""),
                        persona_id=row.get("Persona_ID", ""),
                        title=row.get("Title", ""),
                        user_story=row.get("User_Story", ""),
                        acceptance_criteria=row.get("Acceptance_Criteria", ""),
                        priority=row.get("Priority", "Should"),
                        story_points=_parse_float(row.get("Story_Points", "0")),
                        status=row.get("Status", "Ready"),
                        invest_score=int(_parse_float(row.get("INVEST_Score", "0"))),
                        dependencies=_parse_list(row.get("Dependencies", "")),
                    )
                )
            except Exception as e:
                logger.warning(f"Error parsing story row: {e}")

        logger.info(f"Loaded {len(stories)} stories")
        return stories

    def _load_tasks(self) -> list[Task]:
        """Load tasks from E*_*_tasks*.csv (pattern match for flexibility)."""
        # Find tasks CSV using pattern matching (supports E3_3, E3_4, _input suffix, etc.)
        task_files = sorted(self.base_path.glob("E*_*_tasks*.csv"))
        if not task_files:
            logger.warning(f"No tasks CSV found in {self.base_path}")
            return []

        rows = _read_csv(task_files[0])
        tasks = []

        for row in rows:
            try:
                # Parse rework probability
                rework_str = row.get("Rework_Probs", "0")
                rework_prob = _parse_float(rework_str)

                tasks.append(
                    Task(
                        id=row.get("ID", row.get("Task_ID", "")),
                        project=row.get("Project", ""),
                        feature_id=row.get("Feature_ID", ""),
                        story_id=row.get("Story_ID", ""),
                        persona_id=row.get("Actor_Persona_ID", row.get("Persona_ID", "")),
                        team=row.get("Team", "DEV"),
                        name=row.get("Name", ""),
                        optimistic=_parse_float(row.get("Optimistic", "1"), 1.0),
                        most_likely=_parse_float(row.get("Most_Likely", "2"), 2.0),
                        pessimistic=_parse_float(row.get("Pessimistic", "3"), 3.0),
                        feed_forwards=_parse_list(row.get("FeedForwards", "")),
                        feedbacks=_parse_list(row.get("Feedbacks", "")),
                        rework_probability=rework_prob,
                        priority=_parse_priority(row.get("Priority", "Medium")),
                        status=_parse_task_status(row.get("Status", "PENDING")),
                        research_reference=row.get("Research_Reference", ""),
                    )
                )
            except Exception as e:
                logger.warning(f"Error parsing task row: {e}")

        logger.info(f"Loaded {len(tasks)} tasks")
        return tasks

    def _load_tests(self) -> list[TestCase]:
        """Load test cases from E3_5_tests.csv."""
        rows = _read_csv(self.base_path / "E3_5_tests.csv")
        tests = []

        for row in rows:
            try:
                tests.append(
                    TestCase(
                        id=row.get("Test_ID", row.get("ID", "")),
                        story_id=row.get("Story_ID", ""),
                        title=row.get("Title", ""),
                        steps=row.get("Steps", row.get("Test_Steps", "")),
                        expected_result=row.get("Expected_Result", ""),
                    )
                )
            except Exception as e:
                logger.warning(f"Error parsing test row: {e}")

        logger.info(f"Loaded {len(tests)} test cases")
        return tests

    def _load_questions(self) -> list[Question]:
        """Load open questions from E2_4_questions.csv."""
        rows = _read_csv(self.base_path / "E2_4_questions.csv")
        questions = []

        for row in rows:
            try:
                questions.append(
                    Question(
                        id=row.get("Question_ID", row.get("ID", "")),
                        question=row.get("Question", ""),
                        status=row.get("Status", "Open"),
                        owner=row.get("Owner", ""),
                        answer=row.get("Answer", ""),
                    )
                )
            except Exception as e:
                logger.warning(f"Error parsing question row: {e}")

        logger.info(f"Loaded {len(questions)} questions")
        return questions

    def _load_metrics(self) -> list[Metric]:
        """Load project metrics from E4_3_metrics.csv."""
        rows = _read_csv(self.base_path / "E4_3_metrics.csv")
        metrics = []

        for row in rows:
            try:
                # Parse threshold values
                warn = row.get("Threshold_Warning", "")
                crit = row.get("Threshold_Critical", "")

                metrics.append(
                    Metric(
                        id=row.get("Metric_ID", row.get("ID", "")),
                        name=row.get("Metric_Name", row.get("Name", "")),
                        category=row.get("Category", ""),
                        target_element=row.get("Target_Element", "Project"),
                        target_value=_parse_float(row.get("Target_Value", "0")),
                        unit=row.get("Unit", "count"),
                        threshold_warning=_parse_float(warn) if warn else None,
                        threshold_critical=_parse_float(crit) if crit else None,
                        measurement_frequency=row.get("Measurement_Frequency", "Sprint"),
                        owner=row.get("Owner", ""),
                        notes=row.get("Notes", ""),
                    )
                )
            except Exception as e:
                logger.warning(f"Error parsing metric row: {e}")

        logger.info(f"Loaded {len(metrics)} metrics")
        return metrics

    def _load_execution_state(self) -> ExecutionState | None:
        """Load execution state from execution_state.json."""
        data = _read_json(self.base_path / "execution_state.json")
        if not data or not isinstance(data, dict):
            return None

        try:
            # Parse epic statuses
            epics = {}
            for epic_id, epic_data in data.get("epics", {}).items():
                epics[epic_id] = EpicStatus(
                    status=epic_data.get("status", "pending"),
                    started_at=(
                        datetime.fromisoformat(epic_data["started_at"])
                        if epic_data.get("started_at")
                        else None
                    ),
                    completed_at=(
                        datetime.fromisoformat(epic_data["completed_at"])
                        if epic_data.get("completed_at")
                        else None
                    ),
                )

            return ExecutionState(
                version=data.get("version", "1.0"),
                project_code=data.get("project_code", ""),
                run_id=data.get("run_id", ""),
                config_path=data.get("config_path", ""),
                created_at=(
                    datetime.fromisoformat(data["created_at"]) if data.get("created_at") else None
                ),
                updated_at=(
                    datetime.fromisoformat(data["updated_at"]) if data.get("updated_at") else None
                ),
                epics=epics,
                current_epic=data.get("current_epic", 0),
                last_command=data.get("last_command", ""),
            )
        except Exception as e:
            logger.warning(f"Error parsing execution state: {e}")
            return None


def load_dsm_planning(base_path: str | Path) -> DSMPlanningData:
    """Convenience function to load DSM Planning data.

    Args:
        base_path: Path to DSM Planning data directory.

    Returns:
        Complete DSMPlanningData object.
    """
    loader = DSMPlanningLoader(Path(base_path))
    return loader.load()
