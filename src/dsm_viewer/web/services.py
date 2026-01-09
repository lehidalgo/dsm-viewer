"""File discovery services for the DSM Viewer web dashboard.

Supports multiple data sources:
- Local file system (default)
- Google Drive (with ADC authentication)

Note: "input" refers to the input data directory for the viewer
(which may be output from upstream DSM/DACU analysis tools).
"""

from __future__ import annotations

import json
import logging
import re
from datetime import datetime
from pathlib import Path
from typing import TYPE_CHECKING, Any, Literal

from pydantic import BaseModel, ConfigDict

if TYPE_CHECKING:
    from dsm_viewer.gdrive import GoogleDriveClient

logger = logging.getLogger(__name__)


class Project(BaseModel):
    """Project containing multiple analysis runs."""

    model_config = ConfigDict(arbitrary_types_allowed=True)

    name: str
    path: Path
    execution_count: int
    latest_execution: datetime | None


class Execution(BaseModel):
    """Single analysis execution run."""

    model_config = ConfigDict(arbitrary_types_allowed=True)

    name: str
    path: Path
    timestamp: datetime | None
    description: str
    file_count: int


class VisualizationFile(BaseModel):
    """Single visualization file."""

    model_config = ConfigDict(arbitrary_types_allowed=True)

    name: str
    path: Path
    category: Literal["dsm", "cost", "pricing", "data", "docs", "reports", "other"]
    display_name: str
    file_type: Literal["html", "csv", "md", "json", "other"] = "html"


def parse_execution_timestamp(dirname: str) -> datetime | None:
    """Parse timestamp from execution directory name.

    Supports formats:
    - YYYY-MM-DD_HHMMSS_description
    - YYYYMMDD_HHMMSS_description
    """
    patterns = [
        r"^(\d{4}-\d{2}-\d{2})_(\d{6})_",  # 2025-12-27_225747_
        r"^(\d{8})_(\d{6})_",  # 20251227_225747_
    ]

    for pattern in patterns:
        match = re.match(pattern, dirname)
        if match:
            date_str, time_str = match.groups()
            try:
                if "-" in date_str:
                    return datetime.strptime(f"{date_str}_{time_str}", "%Y-%m-%d_%H%M%S")
                return datetime.strptime(f"{date_str}_{time_str}", "%Y%m%d_%H%M%S")
            except ValueError:
                continue
    return None


def get_file_type(filename: str) -> Literal["html", "csv", "md", "json", "other"]:
    """Determine file type from extension."""
    ext = filename.lower().split(".")[-1] if "." in filename else ""
    if ext == "html":
        return "html"
    elif ext == "csv":
        return "csv"
    elif ext in ("md", "markdown"):
        return "md"
    elif ext == "json":
        return "json"
    return "other"


def categorize_file(
    filename: str, file_type: str
) -> Literal["dsm", "cost", "pricing", "data", "docs", "reports", "other"]:
    """Categorize file by name pattern and type."""
    name = filename.lower()

    # HTML files - categorize by content type
    if file_type == "html":
        if any(p in name for p in ["dsm_matrix", "dsm_torn", "dsm_sequence"]):
            return "dsm"
        if any(p in name for p in ["cost_distribution", "break_even", "discount", "cost_summary"]):
            return "cost"
        if "pricing" in name:
            return "pricing"
        return "other"

    # CSV files - data category
    if file_type == "csv":
        return "data"

    # Markdown files - docs category
    if file_type == "md":
        return "docs"

    # JSON files - reports category
    if file_type == "json":
        return "reports"

    return "other"


def get_display_name(filename: str) -> str:
    """Generate human-readable display name from filename."""
    name = filename.replace(".html", "").replace("_", " ").title()
    # Clean up common patterns
    name = name.replace("Dsm ", "DSM ")
    name = name.replace("Scc ", "SCC ")
    name = name.replace("Tarjans Dfs", "Tarjan's DFS")
    return name


class InputScanner:
    """Scanner for DSM Viewer input directories."""

    def __init__(self, base_dir: Path) -> None:
        """Initialize scanner with base input directory."""
        self.base_dir = Path(base_dir)

    def list_projects(self) -> list[Project]:
        """List all projects in the input directory."""
        projects: list[Project] = []

        if not self.base_dir.exists():
            return projects

        for item in sorted(self.base_dir.iterdir()):
            if not item.is_dir():
                continue
            # Skip hidden directories
            if item.name.startswith("."):
                continue

            executions = self.list_executions(item.name)
            latest = max((e.timestamp for e in executions if e.timestamp), default=None)

            projects.append(
                Project(
                    name=item.name,
                    path=item,
                    execution_count=len(executions),
                    latest_execution=latest,
                )
            )

        return projects

    def list_executions(self, project: str) -> list[Execution]:
        """List executions for a project.

        In the new structure, a project contains methodology folders (_dsm_ and _dacu_)
        that should be treated as a single unified view, not separate executions.
        Returns a single execution representing the combined project data.
        """
        executions: list[Execution] = []
        project_dir = self.base_dir / project

        if not project_dir.exists():
            return executions

        # Find methodology folders
        dsm_folder = None
        dacu_folder = None
        latest_timestamp = None

        for item in sorted(project_dir.iterdir(), reverse=True):
            if not item.is_dir():
                continue
            if item.name.startswith("."):
                continue

            name_lower = item.name.lower()

            # Identify methodology folders
            if "_dsm_" in name_lower and dsm_folder is None:
                dsm_folder = item
                ts = parse_execution_timestamp(item.name)
                if ts and (latest_timestamp is None or ts > latest_timestamp):
                    latest_timestamp = ts
            elif "_dacu_" in name_lower and dacu_folder is None:
                dacu_folder = item
                ts = parse_execution_timestamp(item.name)
                if ts and (latest_timestamp is None or ts > latest_timestamp):
                    latest_timestamp = ts

        # If we found any methodology folders, create a single unified execution
        if dsm_folder or dacu_folder:
            # Count files across both methodology folders
            total_files = 0
            if dsm_folder:
                total_files += len(list(dsm_folder.rglob("*.html")))
                total_files += len(list(dsm_folder.rglob("*.csv")))
                total_files += len(list(dsm_folder.rglob("*.json")))
            if dacu_folder:
                total_files += len(list(dacu_folder.rglob("*.html")))
                total_files += len(list(dacu_folder.rglob("*.csv")))
                total_files += len(list(dacu_folder.rglob("*.json")))

            # Build description
            parts = []
            if dsm_folder:
                parts.append("DSM")
            if dacu_folder:
                parts.append("DACU")
            description = " + ".join(parts) + " data"

            executions.append(
                Execution(
                    name="",  # Empty for unified methodology (URL suffix)
                    path=project_dir,  # Point to project directory
                    timestamp=latest_timestamp,
                    description=description,
                    file_count=total_files,
                )
            )

        return executions

    def _get_execution_description(self, execution_path: Path) -> str:
        """Extract description from execution directory."""
        # Try metadata.json first
        metadata_path = execution_path / "analysis_metadata.json"
        if metadata_path.exists():
            try:
                with metadata_path.open() as f:
                    metadata = json.load(f)
                    if "input" in metadata and "filename" in metadata["input"]:
                        return metadata["input"]["filename"]
            except (json.JSONDecodeError, KeyError):
                pass

        # Fall back to directory name parsing
        name = execution_path.name
        # Remove timestamp prefix
        parts = name.split("_", 2)
        if len(parts) >= 3:
            return parts[2].replace("_", " ")
        return name

    def list_files(self, execution_path: Path) -> dict[str, list[VisualizationFile]]:
        """List and categorize all viewable files in an execution directory."""
        files_by_category: dict[str, list[VisualizationFile]] = {
            "dsm": [],
            "cost": [],
            "pricing": [],
            "data": [],
            "docs": [],
            "reports": [],
            "other": [],
        }

        full_path = self.base_dir.parent / execution_path
        if not full_path.exists():
            # Try as relative to base_dir
            full_path = self.base_dir / execution_path
        if not full_path.exists():
            return files_by_category

        # File patterns to scan
        patterns = ["*.html", "*.csv", "*.md", "*.json"]

        for pattern in patterns:
            for file_path in sorted(full_path.rglob(pattern)):
                # Skip hidden files and common non-viewable files
                if file_path.name.startswith("."):
                    continue
                if file_path.name in ("package.json", "package-lock.json"):
                    continue

                file_type = get_file_type(file_path.name)
                category = categorize_file(file_path.name, file_type)
                relative_path = file_path.relative_to(self.base_dir.parent)

                # Add subfolder context to display name for nested files
                rel_to_exec = file_path.relative_to(full_path)
                if len(rel_to_exec.parts) > 1:
                    # File is in a subdirectory
                    subfolder = "/".join(rel_to_exec.parts[:-1])
                    display = f"[{subfolder}] {get_display_name(file_path.name)}"
                else:
                    display = get_display_name(file_path.name)

                files_by_category[category].append(
                    VisualizationFile(
                        name=file_path.name,
                        path=relative_path,
                        category=category,
                        display_name=display,
                        file_type=file_type,
                    )
                )

        return files_by_category

    def get_execution_path(self, path: str) -> Path:
        """Resolve execution path relative to base directory."""
        full_path = self.base_dir.parent / path
        if full_path.exists():
            return full_path
        return self.base_dir / path


class GDriveProject(BaseModel):
    """Project from Google Drive."""

    model_config = ConfigDict(arbitrary_types_allowed=True)

    name: str
    folder_id: str
    execution_count: int
    latest_execution: datetime | None


class GDriveExecution(BaseModel):
    """Execution from Google Drive."""

    model_config = ConfigDict(arbitrary_types_allowed=True)

    name: str
    folder_id: str
    timestamp: datetime | None
    description: str
    file_count: int


class GDriveFile(BaseModel):
    """File from Google Drive."""

    model_config = ConfigDict(arbitrary_types_allowed=True)

    name: str
    file_id: str
    category: Literal["dsm", "cost", "pricing", "data", "docs", "reports", "other"]
    display_name: str
    file_type: Literal["html", "csv", "md", "json", "other"] = "html"
    mime_type: str | None = None


class GDriveInputScanner:
    """Scanner for DSM Viewer input data stored in Google Drive.

    Uses ADC (Application Default Credentials) for authentication.
    Run `gcloud auth application-default login` to authenticate.
    """

    def __init__(self, client: GoogleDriveClient, root_folder_id: str) -> None:
        """Initialize scanner with Google Drive client and root folder.

        Args:
            client: GoogleDriveClient instance (uses ADC automatically).
            root_folder_id: ID of the root folder containing projects.
        """
        self.client = client
        self.root_folder_id = root_folder_id

    def list_projects(self) -> list[GDriveProject]:
        """List all projects in the root folder."""
        projects: list[GDriveProject] = []

        folders = self.client.list_folders(self.root_folder_id)
        for folder in folders:
            # Get execution count
            executions = self.client.list_folders(folder.id)

            # Parse latest execution timestamp
            latest = None
            for exec_folder in executions:
                ts = parse_execution_timestamp(exec_folder.name)
                if ts and (latest is None or ts > latest):
                    latest = ts

            projects.append(
                GDriveProject(
                    name=folder.name,
                    folder_id=folder.id,
                    execution_count=len(executions),
                    latest_execution=latest,
                )
            )

        return projects

    def list_executions(self, project_folder_id: str) -> list[GDriveExecution]:
        """List all executions for a project."""
        executions: list[GDriveExecution] = []

        folders = self.client.list_folders(project_folder_id)
        for folder in sorted(folders, key=lambda x: x.name, reverse=True):
            timestamp = parse_execution_timestamp(folder.name)

            # Get description from folder name
            parts = folder.name.split("_", 2)
            description = parts[2].replace("_", " ") if len(parts) >= 3 else folder.name

            # Count files
            files = self.client.list_files(folder.id)

            executions.append(
                GDriveExecution(
                    name=folder.name,
                    folder_id=folder.id,
                    timestamp=timestamp,
                    description=description,
                    file_count=len(files),
                )
            )

        return executions

    def list_files(self, execution_folder_id: str) -> dict[str, list[GDriveFile]]:
        """List and categorize all viewable files in an execution folder."""
        files_by_category: dict[str, list[GDriveFile]] = {
            "dsm": [],
            "cost": [],
            "pricing": [],
            "data": [],
            "docs": [],
            "reports": [],
            "other": [],
        }

        # Get all files in the execution folder
        all_files = self.client.list_files(execution_folder_id)

        for file_info in all_files:
            name = file_info.name
            file_type = get_file_type(name)

            # Skip non-viewable files
            if file_type == "other":
                continue

            category = categorize_file(name, file_type)
            display = get_display_name(name)

            files_by_category[category].append(
                GDriveFile(
                    name=name,
                    file_id=file_info.id,
                    category=category,
                    display_name=display,
                    file_type=file_type,
                    mime_type=file_info.mime_type,
                )
            )

        # Also scan subfolders (like pricing_1, pricing_2)
        subfolders = self.client.list_folders(execution_folder_id)
        for subfolder in subfolders:
            sub_files = self.client.list_files(subfolder.id)
            for file_info in sub_files:
                name = file_info.name
                file_type = get_file_type(name)

                if file_type == "other":
                    continue

                category = categorize_file(name, file_type)
                display = f"[{subfolder.name}] {get_display_name(name)}"

                files_by_category[category].append(
                    GDriveFile(
                        name=name,
                        file_id=file_info.id,
                        category=category,
                        display_name=display,
                        file_type=file_type,
                        mime_type=file_info.mime_type,
                    )
                )

        return files_by_category

    def download_file(self, file_id: str) -> bytes:
        """Download a file from Google Drive."""
        return self.client.download_file(file_id)

    def download_json(self, file_id: str) -> dict[str, Any]:
        """Download and parse a JSON file."""
        return self.client.download_json(file_id)

    def download_text(self, file_id: str) -> str:
        """Download a file as text."""
        return self.client.download_text(file_id)


def create_scanner(
    source_type: str = "local",
    local_path: Path | None = None,
    gdrive_client: GoogleDriveClient | None = None,
    gdrive_folder_id: str | None = None,
) -> InputScanner | GDriveInputScanner:
    """Factory function to create the appropriate scanner.

    Args:
        source_type: "local" or "gdrive"
        local_path: Path for local scanner
        gdrive_client: Authenticated Google Drive client
        gdrive_folder_id: Root folder ID for Google Drive

    Returns:
        InputScanner for local or GDriveInputScanner for Google Drive
    """
    if source_type == "gdrive":
        if gdrive_client is None or gdrive_folder_id is None:
            raise ValueError("gdrive_client and gdrive_folder_id required for Google Drive")
        return GDriveInputScanner(gdrive_client, gdrive_folder_id)
    else:
        if local_path is None:
            local_path = Path("./input")
        return InputScanner(local_path)
