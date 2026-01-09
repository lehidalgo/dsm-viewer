"""Unified project loader for DACU Viewer.

Provides a single interface for loading projects from both local and Google Drive sources.
"""

from __future__ import annotations

import logging
from pathlib import Path
from typing import TYPE_CHECKING, Any, Protocol

from .schema import UnifiedProject

if TYPE_CHECKING:
    pass

logger = logging.getLogger(__name__)


class ProjectLoaderProtocol(Protocol):
    """Protocol defining the project loader interface."""

    def list_projects(self) -> list[Any]:
        """List all available projects."""
        ...

    def load_project(self, project_name: str) -> UnifiedProject | None:
        """Load a project by name."""
        ...

    def load_all_projects(self) -> list[UnifiedProject]:
        """Load all projects."""
        ...


class UnifiedProjectLoader:
    """Unified loader that supports both local and Google Drive sources.

    Usage:
        # For local files
        loader = UnifiedProjectLoader(local_path=Path("/path/to/output"))

        # For Google Drive
        loader = UnifiedProjectLoader(drive_folder_id="folder_id_here")

        # For both (local takes precedence for same-named projects)
        loader = UnifiedProjectLoader(
            local_path=Path("/path/to/output"),
            drive_folder_id="folder_id_here",
        )

        # List and load projects
        projects = loader.list_projects()
        project = loader.load_project("project_name")
    """

    def __init__(
        self,
        local_path: Path | None = None,
        drive_folder_id: str | None = None,
    ) -> None:
        """Initialize unified loader.

        Args:
            local_path: Path to local output directory.
            drive_folder_id: Google Drive folder ID containing projects.
        """
        self.local_path = local_path
        self.drive_folder_id = drive_folder_id
        self._local_loader: ProjectLoaderProtocol | None = None
        self._drive_loader: ProjectLoaderProtocol | None = None

        if local_path:
            from .project_loader import ProjectLoader

            self._local_loader = ProjectLoader(local_path)

        if drive_folder_id:
            try:
                from dsm_viewer.gdrive import check_adc_configured

                if check_adc_configured():
                    from .drive_loader import DriveProjectLoader

                    self._drive_loader = DriveProjectLoader(drive_folder_id)
                else:
                    logger.warning(
                        "Google Drive not configured. Run 'dsm-viewer auth login' to authenticate."
                    )
            except ImportError as e:
                logger.warning(f"Google Drive dependencies not available: {e}")

    @property
    def has_local(self) -> bool:
        """Whether local loader is available."""
        return self._local_loader is not None

    @property
    def has_drive(self) -> bool:
        """Whether Drive loader is available."""
        return self._drive_loader is not None

    def list_projects(self) -> list[dict[str, Any]]:
        """List all available projects from all sources.

        Returns:
            List of project info dictionaries with source information.
        """
        projects: dict[str, dict[str, Any]] = {}

        # Load from local first (higher precedence)
        if self._local_loader:
            for project in self._local_loader.list_projects():
                name = project.name if hasattr(project, "name") else str(project)
                projects[name] = {
                    "name": name,
                    "source": "local",
                    "has_dsm_planning": getattr(project, "has_dsm_planning", False),
                    "has_dacu": getattr(project, "has_dacu", False),
                    "path": str(getattr(project, "path", "")),
                }

        # Load from Drive (won't overwrite local)
        if self._drive_loader:
            for project in self._drive_loader.list_projects():
                name = project.name if hasattr(project, "name") else str(project)
                if name not in projects:
                    projects[name] = {
                        "name": name,
                        "source": "gdrive",
                        "has_dsm_planning": getattr(project, "has_dsm_planning", False),
                        "has_dacu": getattr(project, "has_dacu", False),
                        "folder_id": getattr(project, "folder_id", ""),
                    }

        return list(projects.values())

    def load_project(self, project_name: str) -> UnifiedProject | None:
        """Load a project by name.

        First attempts local, then falls back to Drive.

        Args:
            project_name: Name of the project.

        Returns:
            UnifiedProject or None if not found.
        """
        # Try local first
        if self._local_loader:
            project = self._local_loader.load_project(project_name)
            if project:
                return project

        # Fall back to Drive
        if self._drive_loader:
            project = self._drive_loader.load_project(project_name)
            if project:
                return project

        logger.warning(f"Project not found in any source: {project_name}")
        return None

    def load_project_from_source(self, project_name: str, source: str) -> UnifiedProject | None:
        """Load a project from a specific source.

        Args:
            project_name: Name of the project.
            source: Source type ("local" or "gdrive").

        Returns:
            UnifiedProject or None if not found.
        """
        if source == "local" and self._local_loader:
            return self._local_loader.load_project(project_name)
        elif source == "gdrive" and self._drive_loader:
            return self._drive_loader.load_project(project_name)
        else:
            logger.warning(f"Source not available: {source}")
            return None

    def load_all_projects(self) -> list[UnifiedProject]:
        """Load all projects from all sources.

        Returns:
            List of all loaded projects.
        """
        projects: list[UnifiedProject] = []
        seen_names: set[str] = set()

        # Load from local first
        if self._local_loader:
            for project in self._local_loader.load_all_projects():
                projects.append(project)
                seen_names.add(project.info.name)

        # Load from Drive (skip duplicates)
        if self._drive_loader:
            for project in self._drive_loader.load_all_projects():
                if project.info.name not in seen_names:
                    projects.append(project)
                    seen_names.add(project.info.name)

        return projects


def create_loader(
    local_path: str | Path | None = None,
    drive_folder_id: str | None = None,
) -> UnifiedProjectLoader:
    """Factory function to create a unified project loader.

    Args:
        local_path: Path to local output directory.
        drive_folder_id: Google Drive folder ID.

    Returns:
        Configured UnifiedProjectLoader.
    """
    path = Path(local_path) if local_path else None
    return UnifiedProjectLoader(local_path=path, drive_folder_id=drive_folder_id)
