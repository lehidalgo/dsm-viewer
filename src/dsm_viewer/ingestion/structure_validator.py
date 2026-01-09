"""Strict input data structure validation.

Validates that input data follows the expected directory structure:
  input/
  └── project-name/
      ├── YYYYMMDD_HHMMSS_dsm_xxx/   # DSM Planning methodology folder
      └── YYYYMMDD_HHMMSS_dacu_xxx/  # DACU Cost Analysis methodology folder

This module provides fail-fast validation at startup to prevent
confusion between projects and executions.
"""

from __future__ import annotations

import logging
import re
from dataclasses import dataclass, field
from pathlib import Path

logger = logging.getLogger(__name__)

# Pattern for timestamped methodology folders
# Format: YYYYMMDD_HHMMSS_dsm_xxx or YYYYMMDD_HHMMSS_dacu_xxx
TIMESTAMP_PATTERN = re.compile(r"^(\d{8})_(\d{6})_(.+)$")
DSM_IDENTIFIER = "_dsm_"
DACU_IDENTIFIER = "_dacu_"


@dataclass
class MethodologyFolder:
    """A validated methodology folder within a project."""

    path: Path
    methodology: str  # "dsm" or "dacu"
    timestamp: str  # YYYYMMDD_HHMMSS
    description: str


@dataclass
class ValidatedProject:
    """A validated project with its methodology folders."""

    name: str
    path: Path
    dsm_folder: MethodologyFolder | None = None
    dacu_folder: MethodologyFolder | None = None

    @property
    def has_dsm(self) -> bool:
        """Check if project has DSM Planning data."""
        return self.dsm_folder is not None

    @property
    def has_dacu(self) -> bool:
        """Check if project has DACU data."""
        return self.dacu_folder is not None

    @property
    def is_complete(self) -> bool:
        """Check if project has both methodologies."""
        return self.has_dsm and self.has_dacu


@dataclass
class ValidationError:
    """A validation error with context."""

    path: Path
    message: str
    severity: str = "error"  # "error" or "warning"


@dataclass
class StructureValidationResult:
    """Result of structure validation."""

    valid: bool
    projects: list[ValidatedProject] = field(default_factory=list)
    errors: list[ValidationError] = field(default_factory=list)
    warnings: list[ValidationError] = field(default_factory=list)

    def format_report(self) -> str:
        """Format validation result as human-readable report."""
        lines = []
        lines.append("=" * 60)
        lines.append("DSM Viewer - Input Structure Validation")
        lines.append("=" * 60)

        if self.valid:
            lines.append(f"Status: VALID ({len(self.projects)} project(s) found)")
        else:
            lines.append("Status: INVALID")

        lines.append("")

        if self.projects:
            lines.append("Projects:")
            for project in self.projects:
                dsm_status = "YES" if project.has_dsm else "NO"
                dacu_status = "YES" if project.has_dacu else "NO"
                lines.append(f"  - {project.name}")
                lines.append(f"      DSM: {dsm_status}")
                lines.append(f"      DACU: {dacu_status}")
                if project.dsm_folder:
                    lines.append(f"        -> {project.dsm_folder.path.name}")
                if project.dacu_folder:
                    lines.append(f"        -> {project.dacu_folder.path.name}")

        if self.errors:
            lines.append("")
            lines.append("ERRORS:")
            for error in self.errors:
                lines.append(f"  - {error.path}: {error.message}")

        if self.warnings:
            lines.append("")
            lines.append("WARNINGS:")
            for warning in self.warnings:
                lines.append(f"  - {warning.path}: {warning.message}")

        lines.append("=" * 60)
        return "\n".join(lines)


class StructureValidator:
    """Validates input data directory structure.

    Expected structure (Structure B - Timestamped):
        input/
        └── project-name/
            ├── YYYYMMDD_HHMMSS_dsm_description/
            │   ├── E3_4_tasks.csv
            │   ├── E2_3_features.csv
            │   └── ...
            └── YYYYMMDD_HHMMSS_dacu_description/
                ├── cost_analysis.json
                ├── dsm_relations_clusters.json
                └── ...
    """

    # Required files for each methodology
    DSM_REQUIRED_FILES = [
        "E3_4_tasks.csv",
    ]
    DSM_OPTIONAL_FILES = [
        "E2_3_features.csv",
        "E3_1_stories.csv",
        "exports/tasks.json",
    ]

    DACU_REQUIRED_FILES = [
        "cost_analysis.json",
    ]
    DACU_OPTIONAL_FILES = [
        "dsm_relations_clusters.json",
        "discount_viability.csv",
        "analysis_metadata.json",
    ]

    def __init__(self, base_path: Path) -> None:
        """Initialize validator with base data path.

        Args:
            base_path: Root directory containing projects (e.g., ./input).
        """
        self.base_path = Path(base_path).resolve()

    def validate(self) -> StructureValidationResult:
        """Validate the entire directory structure.

        Returns:
            StructureValidationResult with validation status and details.
        """
        result = StructureValidationResult(valid=True)

        # Check base path exists
        if not self.base_path.exists():
            result.valid = False
            result.errors.append(
                ValidationError(
                    path=self.base_path,
                    message=f"Base directory does not exist: {self.base_path}",
                )
            )
            return result

        if not self.base_path.is_dir():
            result.valid = False
            result.errors.append(
                ValidationError(
                    path=self.base_path,
                    message="Base path is not a directory",
                )
            )
            return result

        # Scan for projects
        project_dirs = [
            d for d in sorted(self.base_path.iterdir()) if d.is_dir() and not d.name.startswith(".")
        ]

        if not project_dirs:
            result.warnings.append(
                ValidationError(
                    path=self.base_path,
                    message="No project directories found",
                    severity="warning",
                )
            )
            return result

        # Validate each project
        for project_dir in project_dirs:
            project_result = self._validate_project(project_dir)

            if project_result:
                result.projects.append(project_result)

                # Add warnings for incomplete projects
                if not project_result.has_dsm:
                    result.warnings.append(
                        ValidationError(
                            path=project_dir,
                            message="Project missing DSM Planning folder",
                            severity="warning",
                        )
                    )
                if not project_result.has_dacu:
                    result.warnings.append(
                        ValidationError(
                            path=project_dir,
                            message="Project missing DACU folder",
                            severity="warning",
                        )
                    )
            else:
                result.warnings.append(
                    ValidationError(
                        path=project_dir,
                        message="Directory has no valid methodology folders",
                        severity="warning",
                    )
                )

        # Check for errors in individual projects
        for project in result.projects:
            project_errors = self._validate_project_files(project)
            result.errors.extend(project_errors)

        # Set overall validity
        if result.errors:
            result.valid = False

        return result

    def _validate_project(self, project_dir: Path) -> ValidatedProject | None:
        """Validate a single project directory.

        Args:
            project_dir: Path to project directory.

        Returns:
            ValidatedProject if valid, None if no methodology folders found.
        """
        project = ValidatedProject(name=project_dir.name, path=project_dir)

        # Scan subdirectories for methodology folders
        subdirs = [
            d
            for d in sorted(project_dir.iterdir(), reverse=True)
            if d.is_dir() and not d.name.startswith(".")
        ]

        for subdir in subdirs:
            methodology = self._identify_methodology_folder(subdir)
            if methodology:
                if methodology.methodology == "dsm" and project.dsm_folder is None:
                    project.dsm_folder = methodology
                    logger.debug(f"Found DSM folder: {subdir.name}")
                elif methodology.methodology == "dacu" and project.dacu_folder is None:
                    project.dacu_folder = methodology
                    logger.debug(f"Found DACU folder: {subdir.name}")

        # Return project only if at least one methodology was found
        if project.has_dsm or project.has_dacu:
            return project

        return None

    def _identify_methodology_folder(self, folder: Path) -> MethodologyFolder | None:
        """Identify if a folder is a methodology folder.

        Checks for both:
        1. Naming convention (contains _dsm_ or _dacu_)
        2. Marker files (to handle legacy/non-standard naming)

        Args:
            folder: Path to check.

        Returns:
            MethodologyFolder if identified, None otherwise.
        """
        name = folder.name.lower()

        # Check by naming convention (preferred)
        match = TIMESTAMP_PATTERN.match(folder.name)
        if match:
            date_str, time_str, description = match.groups()
            timestamp = f"{date_str}_{time_str}"

            if DSM_IDENTIFIER in name:
                return MethodologyFolder(
                    path=folder,
                    methodology="dsm",
                    timestamp=timestamp,
                    description=description,
                )
            elif DACU_IDENTIFIER in name:
                return MethodologyFolder(
                    path=folder,
                    methodology="dacu",
                    timestamp=timestamp,
                    description=description,
                )

        # Fallback: Check by marker files (for legacy compatibility)
        if self._has_dsm_markers(folder):
            timestamp = self._extract_timestamp(folder.name) or "unknown"
            return MethodologyFolder(
                path=folder,
                methodology="dsm",
                timestamp=timestamp,
                description=folder.name,
            )
        elif self._has_dacu_markers(folder):
            timestamp = self._extract_timestamp(folder.name) or "unknown"
            return MethodologyFolder(
                path=folder,
                methodology="dacu",
                timestamp=timestamp,
                description=folder.name,
            )

        return None

    def _has_dsm_markers(self, path: Path) -> bool:
        """Check if directory contains DSM Planning markers."""
        markers = ["E3_4_tasks.csv", "exports/tasks.json", "E2_3_features.csv"]
        return any((path / m).exists() for m in markers)

    def _has_dacu_markers(self, path: Path) -> bool:
        """Check if directory contains DACU markers."""
        markers = ["cost_analysis.json", "dsm_relations_clusters.json"]
        return any((path / m).exists() for m in markers)

    def _extract_timestamp(self, dirname: str) -> str | None:
        """Extract timestamp from directory name."""
        match = TIMESTAMP_PATTERN.match(dirname)
        if match:
            date_str, time_str, _ = match.groups()
            return f"{date_str}_{time_str}"
        return None

    def _validate_project_files(self, project: ValidatedProject) -> list[ValidationError]:
        """Validate required files within a project's methodology folders.

        Args:
            project: Validated project to check.

        Returns:
            List of validation errors for missing required files.
        """
        errors = []

        # Validate DSM folder files
        if project.dsm_folder:
            for required_file in self.DSM_REQUIRED_FILES:
                file_path = project.dsm_folder.path / required_file
                if not file_path.exists():
                    errors.append(
                        ValidationError(
                            path=project.dsm_folder.path,
                            message=f"Missing required DSM file: {required_file}",
                        )
                    )

        # Validate DACU folder files
        if project.dacu_folder:
            for required_file in self.DACU_REQUIRED_FILES:
                file_path = project.dacu_folder.path / required_file
                if not file_path.exists():
                    errors.append(
                        ValidationError(
                            path=project.dacu_folder.path,
                            message=f"Missing required DACU file: {required_file}",
                        )
                    )

        return errors


def validate_structure(base_path: Path | str) -> StructureValidationResult:
    """Convenience function to validate directory structure.

    Args:
        base_path: Root directory containing projects.

    Returns:
        StructureValidationResult with validation status.
    """
    validator = StructureValidator(Path(base_path))
    return validator.validate()


def validate_and_fail_fast(base_path: Path | str) -> list[ValidatedProject]:
    """Validate structure and raise exception if invalid.

    Use this at application startup to ensure data is valid.

    Args:
        base_path: Root directory containing projects.

    Returns:
        List of validated projects.

    Raises:
        ValueError: If structure validation fails with errors.
    """
    result = validate_structure(base_path)

    # Log the report
    logger.info("\n" + result.format_report())

    if not result.valid:
        error_messages = [f"{e.path.name}: {e.message}" for e in result.errors]
        raise ValueError(
            "Input data structure validation failed:\n"
            + "\n".join(f"  - {msg}" for msg in error_messages)
        )

    return result.projects
