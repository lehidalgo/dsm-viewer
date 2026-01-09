"""Unified project loader for DACU Viewer.

Combines project discovery with DSM Planning and DACU data loading.
"""

from __future__ import annotations

import logging
from datetime import datetime
from pathlib import Path

from .dacu_loader import DACULoader
from .discovery import DiscoveredProject, ProjectDiscovery
from .dsm_loader import DSMPlanningLoader
from .schema import DACUData, DSMPlanningData, ProjectInfo, UnifiedProject

logger = logging.getLogger(__name__)


class ProjectLoader:
    """Loads complete project data from both methodologies."""

    def __init__(self, base_path: Path) -> None:
        """Initialize loader with base data path.

        Args:
            base_path: Root directory containing projects.
        """
        self.base_path = Path(base_path)
        self.discovery = ProjectDiscovery(self.base_path)

    def list_projects(self) -> list[DiscoveredProject]:
        """List all available projects.

        Returns:
            List of discovered projects with methodology availability.
        """
        return self.discovery.discover_projects()

    def load_project(self, project_name: str) -> UnifiedProject | None:
        """Load a complete project by name.

        Args:
            project_name: Name of the project directory.

        Returns:
            UnifiedProject with all available data, or None if not found.
        """
        discovered = self.discovery.get_project(project_name)
        if not discovered:
            logger.warning(f"Project not found: {project_name}")
            return None

        return self._load_from_discovered(discovered)

    def load_all_projects(self) -> list[UnifiedProject]:
        """Load all discovered projects.

        Returns:
            List of all loaded projects.
        """
        projects: list[UnifiedProject] = []
        for discovered in self.discovery.discover_projects():
            project = self._load_from_discovered(discovered)
            if project:
                projects.append(project)
        return projects

    def _load_from_discovered(self, discovered: DiscoveredProject) -> UnifiedProject:
        """Load project data from a discovered project.

        Args:
            discovered: Discovered project with methodology paths.

        Returns:
            UnifiedProject with loaded data.
        """
        dsm_data: DSMPlanningData | None = None
        dacu_data: DACUData | None = None

        # Load DSM Planning data if available
        if discovered.dsm_planning_path:
            try:
                dsm_loader = DSMPlanningLoader(discovered.dsm_planning_path)
                dsm_data = dsm_loader.load()
                logger.info(f"Loaded DSM Planning data for {discovered.name}")
            except Exception as e:
                logger.error(f"Error loading DSM Planning for {discovered.name}: {e}")

        # Load DACU data if available
        if discovered.dacu_path:
            try:
                dacu_loader = DACULoader(discovered.dacu_path)
                dacu_data = dacu_loader.load()
                logger.info(f"Loaded DACU data for {discovered.name}")
            except Exception as e:
                logger.error(f"Error loading DACU for {discovered.name}: {e}")

        # Build project info
        info = self._build_project_info(discovered, dsm_data, dacu_data)

        return UnifiedProject(
            info=info,
            dsm_data=dsm_data,
            dacu_data=dacu_data,
        )

    def _build_project_info(
        self,
        discovered: DiscoveredProject,
        dsm_data: DSMPlanningData | None,
        dacu_data: DACUData | None,
    ) -> ProjectInfo:
        """Build project info from available data.

        Args:
            discovered: Discovered project.
            dsm_data: Loaded DSM Planning data.
            dacu_data: Loaded DACU data.

        Returns:
            ProjectInfo with metadata.
        """
        # Extract project code and run_id from execution state if available
        project_code = ""
        run_id = ""
        created_at = None
        updated_at = None

        if dsm_data and dsm_data.execution_state:
            exec_state = dsm_data.execution_state
            project_code = exec_state.project_code
            run_id = exec_state.run_id
            created_at = exec_state.created_at
            updated_at = exec_state.updated_at

        # Fall back to DACU metadata timestamp
        if dacu_data and dacu_data.metadata.timestamp:
            if not created_at:
                created_at = dacu_data.metadata.timestamp
            if not updated_at:
                updated_at = dacu_data.metadata.timestamp

        return ProjectInfo(
            id=discovered.name,
            name=discovered.name,
            code=project_code,
            run_id=run_id,
            source_type="local",
            source_path=str(discovered.path),
            created_at=created_at,
            updated_at=updated_at or datetime.now(),
            has_dsm_planning=discovered.has_dsm_planning,
            has_dacu=discovered.has_dacu,
        )

    def validate_project(self, project: UnifiedProject) -> list[str]:
        """Validate a loaded project for data completeness.

        Args:
            project: Project to validate.

        Returns:
            List of validation warnings.
        """
        warnings: list[str] = []

        if not project.dsm_data:
            warnings.append("Missing DSM Planning data")
        else:
            if not project.dsm_data.features:
                warnings.append("No features defined")
            if not project.dsm_data.tasks:
                warnings.append("No tasks defined")
            if not project.dsm_data.personas:
                warnings.append("No personas defined")

        if not project.dacu_data:
            warnings.append("Missing DACU data")
        else:
            if not project.dacu_data.cost_analysis:
                warnings.append("No cost analysis available")
            if not project.dacu_data.dsm_graph.nodes:
                warnings.append("No DSM graph nodes")

        return warnings


def load_project(base_path: str | Path, project_name: str) -> UnifiedProject | None:
    """Convenience function to load a single project.

    Args:
        base_path: Root directory containing projects.
        project_name: Name of the project to load.

    Returns:
        Loaded project or None if not found.
    """
    loader = ProjectLoader(Path(base_path))
    return loader.load_project(project_name)
