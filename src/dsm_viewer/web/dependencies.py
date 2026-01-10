"""Centralized dependency injection for FastAPI routes.

This module provides a clean alternative to module-level globals.
All dependencies are configured once at startup and injected into routes
via FastAPI's Depends() mechanism.

Benefits:
- Single source of truth for app-wide dependencies
- Cached expensive objects (ProjectLoader created once)
- Testable (can override dependencies in tests)
- Explicit dependencies in route signatures
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from pathlib import Path
from typing import TYPE_CHECKING

from fastapi import HTTPException

if TYPE_CHECKING:
    from fastapi.templating import Jinja2Templates

    from dsm_viewer.ingestion import (
        DACUData,
        DSMPlanningData,
        ProjectLoader,
        UnifiedProject,
    )
    from dsm_viewer.schemas.models import CostingConfig
    from dsm_viewer.web.services import InputScanner

logger = logging.getLogger(__name__)


@dataclass
class AppDependencies:
    """Container for application-wide dependencies.

    Configured once at startup, then accessed by routes via dependency functions.
    """

    input_dir: Path = field(default_factory=lambda: Path("input"))
    templates: Jinja2Templates | None = None
    scanner: InputScanner | None = None
    costing_config: CostingConfig | None = None
    stakeholder_mode: bool = False
    _loader: ProjectLoader | None = field(default=None, repr=False)

    @property
    def loader(self) -> ProjectLoader:
        """Get or create the cached ProjectLoader.

        The loader is created lazily on first access and cached for reuse.
        This avoids creating a new loader on every request.
        """
        if self._loader is None:
            from dsm_viewer.ingestion import ProjectLoader

            self._loader = ProjectLoader(self.input_dir)
            logger.debug("Created ProjectLoader for %s", self.input_dir)
        return self._loader

    def reset_loader(self) -> None:
        """Reset the cached loader (useful for testing or config changes)."""
        self._loader = None


# Singleton instance - configured at startup
_deps = AppDependencies()


def configure(
    input_dir: Path,
    templates: Jinja2Templates,
    scanner: InputScanner,
    costing_config: CostingConfig | None = None,
    *,
    stakeholder_mode: bool = False,
) -> None:
    """Configure all dependencies at application startup.

    Called once from app.py during app initialization.

    Args:
        input_dir: Base directory containing project data.
        templates: Jinja2 templates instance for HTML rendering.
        scanner: InputScanner for discovering projects and files.
        costing_config: App-wide costing configuration.
        stakeholder_mode: If True, hide internal cost/profit data.
    """
    _deps.input_dir = input_dir
    _deps.templates = templates
    _deps.scanner = scanner
    _deps.costing_config = costing_config
    _deps.stakeholder_mode = stakeholder_mode
    _deps.reset_loader()  # Clear any stale loader
    logger.info(
        "Dependencies configured: input_dir=%s, stakeholder_mode=%s", input_dir, stakeholder_mode
    )


# --- Dependency Functions for FastAPI Depends() ---


def get_input_dir() -> Path:
    """Get the configured input directory.

    Raises:
        HTTPException: If dependencies not configured.
    """
    if not _deps.input_dir.exists():
        raise HTTPException(
            status_code=500,
            detail="Input directory not configured or does not exist",
        )
    return _deps.input_dir


def get_templates() -> Jinja2Templates:
    """Get the configured Jinja2 templates.

    Raises:
        HTTPException: If templates not configured.
    """
    if _deps.templates is None:
        raise HTTPException(
            status_code=500,
            detail="Templates not configured",
        )
    return _deps.templates


def get_scanner() -> InputScanner:
    """Get the configured InputScanner.

    Raises:
        HTTPException: If scanner not configured.
    """
    if _deps.scanner is None:
        raise HTTPException(
            status_code=500,
            detail="Scanner not configured",
        )
    return _deps.scanner


def get_costing_config() -> CostingConfig:
    """Get the app-wide costing configuration.

    Returns default CostingConfig if not explicitly configured.
    """
    if _deps.costing_config is None:
        from dsm_viewer.schemas.models import CostingConfig

        return CostingConfig()
    return _deps.costing_config


def get_stakeholder_mode() -> bool:
    """Get the stakeholder mode flag.

    Returns True if the app is running in stakeholder mode,
    which hides internal cost/profit data from the UI.
    """
    return _deps.stakeholder_mode


def get_loader() -> ProjectLoader:
    """Get the cached ProjectLoader.

    The loader is created once and reused for all requests.
    This is more efficient than creating a new loader per request.

    Raises:
        HTTPException: If dependencies not configured.
    """
    try:
        return _deps.loader
    except Exception as e:
        logger.error("Failed to get ProjectLoader: %s", e)
        raise HTTPException(
            status_code=500,
            detail="ProjectLoader not available",
        ) from e


def get_project(project_name: str) -> UnifiedProject:
    """Load and return a project by name.

    This is a convenience function that combines loader access and project loading.

    Args:
        project_name: Name of the project to load.

    Returns:
        The loaded UnifiedProject.

    Raises:
        HTTPException: If project not found or loading fails.
    """
    loader = get_loader()
    project = loader.load_project(project_name)

    if project is None:
        raise HTTPException(
            status_code=404,
            detail=f"Project not found: {project_name}",
        )

    return project


def require_dsm_data(project: UnifiedProject) -> DSMPlanningData:
    """Validate that project has DSM Planning data and return it.

    Args:
        project: The project to validate.

    Returns:
        The DSM Planning data (guaranteed non-None).

    Raises:
        HTTPException: If no DSM data available.
    """

    if project.dsm_data is None:
        raise HTTPException(
            status_code=404,
            detail=f"No DSM Planning data for project: {project.info.name}",
        )
    return project.dsm_data


def require_dacu_data(project: UnifiedProject) -> DACUData:
    """Validate that project has DACU data and return it.

    Args:
        project: The project to validate.

    Returns:
        The DACU data (guaranteed non-None).

    Raises:
        HTTPException: If no DACU data available.
    """

    if project.dacu_data is None:
        raise HTTPException(
            status_code=404,
            detail=f"No DACU data for project: {project.info.name}",
        )
    return project.dacu_data
