"""Project discovery for DACU Viewer.

Detects valid projects based on marker files and directory structure conventions.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from pathlib import Path

logger = logging.getLogger(__name__)


@dataclass
class MethodologyMarkers:
    """Marker files that identify a methodology directory."""

    # DSM Planning markers - any of these indicates DSM Planning data
    DSM_PLANNING: tuple[str, ...] = (
        "E3_4_tasks.csv",
        "exports/tasks.json",
        "E2_3_features.csv",
        "E3_1_stories.csv",
        "execution_state.json",
    )

    # DACU markers - any of these indicates DACU data
    DACU: tuple[str, ...] = (
        "cost_analysis.json",
        "dsm_relations_clusters.json",
        "discount_viability.csv",
        "analysis_metadata.json",
    )


@dataclass
class DiscoveredProject:
    """A discovered project with methodology locations."""

    name: str
    path: Path
    dsm_planning_path: Path | None = None
    dacu_path: Path | None = None

    @property
    def has_dsm_planning(self) -> bool:
        """Check if project has DSM Planning data."""
        return self.dsm_planning_path is not None

    @property
    def has_dacu(self) -> bool:
        """Check if project has DACU data."""
        return self.dacu_path is not None

    @property
    def has_both(self) -> bool:
        """Check if project has both methodologies."""
        return self.has_dsm_planning and self.has_dacu


class ProjectDiscovery:
    """Discovers and validates projects in a data directory.

    Supports two directory structures:
    1. Explicit methodology folders:
        project/
        ├── DSM_Planning/
        └── DACU/

    2. Timestamped execution folders:
        project/
        ├── 20260106_181207_dsm_xxx/
        └── 20260106_190353_dacu_xxx/
    """

    def __init__(self, base_path: Path) -> None:
        """Initialize discovery with base data path.

        Args:
            base_path: Root directory containing projects.
        """
        self.base_path = Path(base_path)
        self.markers = MethodologyMarkers()

    def discover_projects(self) -> list[DiscoveredProject]:
        """Discover all valid projects in the base path.

        Returns:
            List of discovered projects with their methodology paths.
        """
        projects: list[DiscoveredProject] = []

        if not self.base_path.exists():
            logger.warning(f"Base path does not exist: {self.base_path}")
            return projects

        # Scan top-level directories as potential projects
        for item in sorted(self.base_path.iterdir()):
            if not item.is_dir():
                continue
            if item.name.startswith("."):
                continue

            project = self._analyze_project(item)
            if project.has_dsm_planning or project.has_dacu:
                projects.append(project)
                logger.info(
                    f"Discovered project: {project.name} "
                    f"(DSM: {project.has_dsm_planning}, DACU: {project.has_dacu})"
                )

        return projects

    def _analyze_project(self, project_path: Path) -> DiscoveredProject:
        """Analyze a directory to find methodology data.

        Args:
            project_path: Path to potential project directory.

        Returns:
            DiscoveredProject with methodology paths.
        """
        project = DiscoveredProject(name=project_path.name, path=project_path)

        # Strategy 1: Check for explicit methodology folders
        dsm_folder = project_path / "DSM_Planning"
        dacu_folder = project_path / "DACU"

        if dsm_folder.exists() and self._has_dsm_markers(dsm_folder):
            project.dsm_planning_path = dsm_folder

        if dacu_folder.exists() and self._has_dacu_markers(dacu_folder):
            project.dacu_path = dacu_folder

        # Strategy 2: Check for timestamped execution folders
        if project.dsm_planning_path is None or project.dacu_path is None:
            for subdir in sorted(project_path.iterdir(), reverse=True):
                if not subdir.is_dir():
                    continue
                if subdir.name.startswith("."):
                    continue

                # Check if this folder has DSM Planning data
                if project.dsm_planning_path is None:
                    if self._has_dsm_markers(subdir):
                        project.dsm_planning_path = subdir
                        logger.debug(f"Found DSM Planning in: {subdir.name}")

                # Check if this folder has DACU data
                if project.dacu_path is None:
                    if self._has_dacu_markers(subdir):
                        project.dacu_path = subdir
                        logger.debug(f"Found DACU in: {subdir.name}")

                # Stop if we found both
                if project.has_both:
                    break

        return project

    def _has_dsm_markers(self, path: Path) -> bool:
        """Check if directory contains DSM Planning markers.

        Args:
            path: Directory to check.

        Returns:
            True if any DSM Planning marker files exist.
        """
        for marker in self.markers.DSM_PLANNING:
            if (path / marker).exists():
                return True
        return False

    def _has_dacu_markers(self, path: Path) -> bool:
        """Check if directory contains DACU markers.

        Args:
            path: Directory to check.

        Returns:
            True if any DACU marker files exist.
        """
        for marker in self.markers.DACU:
            if (path / marker).exists():
                return True
        return False

    def get_project(self, project_name: str) -> DiscoveredProject | None:
        """Get a specific project by name.

        Args:
            project_name: Name of the project to find.

        Returns:
            DiscoveredProject if found, None otherwise.
        """
        project_path = self.base_path / project_name
        if not project_path.exists():
            return None

        project = self._analyze_project(project_path)
        if project.has_dsm_planning or project.has_dacu:
            return project
        return None

    def validate_project(self, project: DiscoveredProject) -> list[str]:
        """Validate a discovered project for data completeness.

        Args:
            project: Project to validate.

        Returns:
            List of validation warnings (empty if valid).
        """
        warnings: list[str] = []

        if not project.has_dsm_planning:
            warnings.append("Missing DSM Planning data")

        if not project.has_dacu:
            warnings.append("Missing DACU data")

        # Check for key files if paths exist
        if project.dsm_planning_path:
            key_files = ["E3_4_tasks.csv", "E2_3_features.csv"]
            for file in key_files:
                if not (project.dsm_planning_path / file).exists():
                    warnings.append(f"Missing key DSM file: {file}")

        if project.dacu_path:
            key_files = ["cost_analysis.json", "dsm_relations_clusters.json"]
            for file in key_files:
                if not (project.dacu_path / file).exists():
                    warnings.append(f"Missing key DACU file: {file}")

        return warnings


def discover_projects(base_path: str | Path) -> list[DiscoveredProject]:
    """Convenience function to discover projects.

    Args:
        base_path: Root directory containing projects.

    Returns:
        List of discovered projects.
    """
    discovery = ProjectDiscovery(Path(base_path))
    return discovery.discover_projects()
