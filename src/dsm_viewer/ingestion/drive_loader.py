"""Google Drive loader for DACU Viewer.

Provides project discovery and data loading from Google Drive.
"""

from __future__ import annotations

import csv
import io
import logging
from dataclasses import dataclass, field
from pathlib import Path
from typing import TYPE_CHECKING, Any

from .discovery import DiscoveredProject
from .schema import (
    CostConfig,
    DACUData,
    DiscountScenario,
    DSMGraph,
    DSMNode,
    DSMPlanningData,
    DSMStats,
    Feature,
    Persona,
    PERTDistribution,
    PricingConfig,
    Priority,
    ProjectInfo,
    SlotCostAnalysis,
    Story,
    SubProject,
    Task,
    TaskStatus,
    TeamConfig,
    TestCase,
    UnifiedProject,
)

if TYPE_CHECKING:
    from dsm_viewer.gdrive import DriveFolder, GoogleDriveClient

logger = logging.getLogger(__name__)

# File patterns for DSM Planning methodology
DSM_FILE_PATTERNS = {
    "personas": "E1_Personas.csv",
    "projects": "E2_Projects.csv",
    "features": "E3_Features.csv",
    "stories": "E4_Stories.csv",
    "tasks": "E5_Tasks.csv",
    "tests": "E6_Tests.csv",
    "questions": "E7_Questions.csv",
}

# Key files for DACU methodology
DACU_KEY_FILES = [
    "cost_analysis.json",
    "dsm_relations_clusters.json",
    "discount_viability.csv",
]


@dataclass
class DriveProject:
    """Represents a project in Google Drive."""

    folder_id: str
    name: str
    modified_time: str | None
    has_dsm_planning: bool = False
    has_dacu: bool = False
    dsm_files: dict[str, str] = field(default_factory=dict)
    dacu_files: dict[str, str] = field(default_factory=dict)


class DriveProjectDiscovery:
    """Discovers projects and their methodologies from Google Drive."""

    def __init__(self, client: GoogleDriveClient, root_folder_id: str) -> None:
        """Initialize Drive discovery.

        Args:
            client: Google Drive client instance.
            root_folder_id: ID of the root folder containing projects.
        """
        self.client = client
        self.root_folder_id = root_folder_id
        self._projects_cache: dict[str, DriveProject] | None = None

    def discover_projects(self, force_refresh: bool = False) -> list[DriveProject]:
        """Discover all projects in the root folder.

        Args:
            force_refresh: If True, bypass cache and refresh from Drive.

        Returns:
            List of discovered projects with methodology info.
        """
        if self._projects_cache is not None and not force_refresh:
            return list(self._projects_cache.values())

        logger.info(f"Discovering projects from Drive folder: {self.root_folder_id}")
        projects: list[DriveProject] = []

        try:
            folders = self.client.list_folders(self.root_folder_id)
        except Exception as e:
            logger.error(f"Failed to list Drive folders: {e}")
            return []

        for folder in folders:
            project = self._analyze_folder(folder)
            if project.has_dsm_planning or project.has_dacu:
                projects.append(project)
                logger.info(
                    f"Found project: {project.name} "
                    f"(DSM={project.has_dsm_planning}, DACU={project.has_dacu})"
                )

        self._projects_cache = {p.name: p for p in projects}
        return projects

    def get_project(self, project_name: str) -> DriveProject | None:
        """Get a specific project by name.

        Args:
            project_name: Name of the project folder.

        Returns:
            DriveProject if found, None otherwise.
        """
        if self._projects_cache is None:
            self.discover_projects()
        return self._projects_cache.get(project_name) if self._projects_cache else None

    def _analyze_folder(self, folder: DriveFolder) -> DriveProject:
        """Analyze a folder for methodology data.

        Args:
            folder: Drive folder to analyze.

        Returns:
            DriveProject with methodology availability info.
        """

        project = DriveProject(
            folder_id=folder.id,
            name=folder.name,
            modified_time=folder.modified_time,
        )

        try:
            files = self.client.list_files(folder.id)
            file_map = {f.name: f.id for f in files}

            # Check for DSM Planning files
            for filename in DSM_FILE_PATTERNS.values():
                if filename in file_map:
                    project.dsm_files[filename] = file_map[filename]

            # Has DSM if at least tasks file exists
            project.has_dsm_planning = DSM_FILE_PATTERNS["tasks"] in file_map

            # Check for DACU files
            for filename in DACU_KEY_FILES:
                if filename in file_map:
                    project.dacu_files[filename] = file_map[filename]

            # Has DACU if cost_analysis.json exists
            project.has_dacu = "cost_analysis.json" in file_map

            # Also check subfolders for execution data (e.g., pricing_1)
            subfolders = self.client.list_folders(folder.id)
            for subfolder in subfolders:
                if subfolder.name.startswith("pricing_"):
                    sub_files = self.client.list_files(subfolder.id)
                    for f in sub_files:
                        if f.name == "pricing_analysis.json":
                            key = f"{subfolder.name}/{f.name}"
                            project.dacu_files[key] = f.id

        except Exception as e:
            logger.warning(f"Error analyzing folder {folder.name}: {e}")

        return project


class DriveDataLoader:
    """Loads project data from Google Drive."""

    def __init__(self, client: GoogleDriveClient) -> None:
        """Initialize data loader.

        Args:
            client: Google Drive client instance.
        """
        self.client = client

    def load_project(self, project: DriveProject) -> UnifiedProject:
        """Load complete project data from Drive.

        Args:
            project: Drive project with file IDs.

        Returns:
            UnifiedProject with all available data.
        """
        dsm_data: DSMPlanningData | None = None
        dacu_data: DACUData | None = None

        # Load DSM Planning data
        if project.has_dsm_planning:
            try:
                dsm_data = self._load_dsm_data(project)
                logger.info(f"Loaded DSM Planning data for {project.name}")
            except Exception as e:
                logger.error(f"Error loading DSM data for {project.name}: {e}")

        # Load DACU data
        if project.has_dacu:
            try:
                dacu_data = self._load_dacu_data(project)
                logger.info(f"Loaded DACU data for {project.name}")
            except Exception as e:
                logger.error(f"Error loading DACU data for {project.name}: {e}")

        # Build project info
        info = ProjectInfo(
            id=project.folder_id,
            name=project.name,
            source_type="gdrive",
            source_path=project.folder_id,
            has_dsm_planning=project.has_dsm_planning,
            has_dacu=project.has_dacu,
        )

        return UnifiedProject(
            info=info,
            dsm_data=dsm_data,
            dacu_data=dacu_data,
        )

    def _load_dsm_data(self, project: DriveProject) -> DSMPlanningData:
        """Load DSM Planning data from Drive files.

        Args:
            project: Project with DSM file IDs.

        Returns:
            Loaded DSMPlanningData.
        """
        data = DSMPlanningData()

        # Load personas
        if DSM_FILE_PATTERNS["personas"] in project.dsm_files:
            file_id = project.dsm_files[DSM_FILE_PATTERNS["personas"]]
            data.personas = self._load_personas(file_id)

        # Load projects/sub-projects
        if DSM_FILE_PATTERNS["projects"] in project.dsm_files:
            file_id = project.dsm_files[DSM_FILE_PATTERNS["projects"]]
            data.projects = self._load_projects(file_id)

        # Load features
        if DSM_FILE_PATTERNS["features"] in project.dsm_files:
            file_id = project.dsm_files[DSM_FILE_PATTERNS["features"]]
            data.features = self._load_features(file_id)

        # Load stories
        if DSM_FILE_PATTERNS["stories"] in project.dsm_files:
            file_id = project.dsm_files[DSM_FILE_PATTERNS["stories"]]
            data.stories = self._load_stories(file_id)

        # Load tasks
        if DSM_FILE_PATTERNS["tasks"] in project.dsm_files:
            file_id = project.dsm_files[DSM_FILE_PATTERNS["tasks"]]
            data.tasks = self._load_tasks(file_id)

        # Load tests
        if DSM_FILE_PATTERNS["tests"] in project.dsm_files:
            file_id = project.dsm_files[DSM_FILE_PATTERNS["tests"]]
            data.tests = self._load_tests(file_id)

        return data

    def _load_csv_from_drive(self, file_id: str) -> list[dict[str, str]]:
        """Download and parse CSV from Drive.

        Args:
            file_id: Drive file ID.

        Returns:
            List of row dictionaries.
        """
        content = self.client.download_text(file_id)
        reader = csv.DictReader(io.StringIO(content))
        return list(reader)

    def _load_personas(self, file_id: str) -> list[Persona]:
        """Load personas from Drive CSV."""
        rows = self._load_csv_from_drive(file_id)
        personas = []
        for row in rows:
            try:
                personas.append(
                    Persona(
                        id=row.get("id", ""),
                        name=row.get("name", ""),
                        role=row.get("role", ""),
                        goals=row.get("goals", ""),
                        pains=row.get("pains", ""),
                        behaviors=row.get("behaviors", ""),
                        technical_proficiency=row.get("technical_proficiency", "Medium"),
                        permissions=row.get("permissions", ""),
                        quote=row.get("quote", ""),
                    )
                )
            except Exception as e:
                logger.warning(f"Error parsing persona row: {e}")
        return personas

    def _load_projects(self, file_id: str) -> list[SubProject]:
        """Load sub-projects from Drive CSV."""
        rows = self._load_csv_from_drive(file_id)
        projects = []
        for row in rows:
            try:
                projects.append(
                    SubProject(
                        id=row.get("id", ""),
                        name=row.get("name", ""),
                        description=row.get("description", ""),
                    )
                )
            except Exception as e:
                logger.warning(f"Error parsing project row: {e}")
        return projects

    def _load_features(self, file_id: str) -> list[Feature]:
        """Load features from Drive CSV."""
        rows = self._load_csv_from_drive(file_id)
        features = []
        for row in rows:
            try:
                is_mvp = row.get("is_mvp", "").lower() in ("true", "yes", "1")
                priority_str = row.get("business_priority", "Medium")
                priority = (
                    Priority.HIGH
                    if "high" in priority_str.lower()
                    else (Priority.LOW if "low" in priority_str.lower() else Priority.MEDIUM)
                )

                features.append(
                    Feature(
                        id=row.get("id", ""),
                        project=row.get("project", ""),
                        name=row.get("name", ""),
                        value_description=row.get("value_description", ""),
                        kpis=row.get("kpis", ""),
                        expected_roi=row.get("expected_roi", ""),
                        is_mvp=is_mvp,
                        business_priority=priority,
                    )
                )
            except Exception as e:
                logger.warning(f"Error parsing feature row: {e}")
        return features

    def _load_stories(self, file_id: str) -> list[Story]:
        """Load stories from Drive CSV."""
        rows = self._load_csv_from_drive(file_id)
        stories = []
        for row in rows:
            try:
                stories.append(
                    Story(
                        id=row.get("id", ""),
                        feature_id=row.get("feature_id", ""),
                        persona_id=row.get("persona_id", ""),
                        title=row.get("title", ""),
                        user_story=row.get("user_story", ""),
                        acceptance_criteria=row.get("acceptance_criteria", ""),
                        priority=row.get("priority", "Should"),
                        story_points=float(row.get("story_points", 0) or 0),
                        status=row.get("status", "Ready"),
                    )
                )
            except Exception as e:
                logger.warning(f"Error parsing story row: {e}")
        return stories

    def _load_tasks(self, file_id: str) -> list[Task]:
        """Load tasks from Drive CSV."""
        rows = self._load_csv_from_drive(file_id)
        tasks = []
        for row in rows:
            try:
                # Parse dependencies
                ff_str = row.get("feed_forwards", "")
                feed_forwards = [x.strip() for x in ff_str.split(",") if x.strip()]
                fb_str = row.get("feedbacks", "")
                feedbacks = [x.strip() for x in fb_str.split(",") if x.strip()]

                # Parse priority
                priority_str = row.get("priority", "Medium")
                priority = (
                    Priority.HIGH
                    if "high" in priority_str.lower()
                    else (Priority.LOW if "low" in priority_str.lower() else Priority.MEDIUM)
                )

                # Parse status
                status_str = row.get("status", "PENDING").upper()
                status = TaskStatus.PENDING
                if status_str == "IN_PROGRESS":
                    status = TaskStatus.IN_PROGRESS
                elif status_str == "COMPLETED":
                    status = TaskStatus.COMPLETED
                elif status_str == "BLOCKED":
                    status = TaskStatus.BLOCKED

                tasks.append(
                    Task(
                        id=row.get("id", ""),
                        project=row.get("project", ""),
                        feature_id=row.get("feature_id", ""),
                        story_id=row.get("story_id", ""),
                        persona_id=row.get("persona_id", ""),
                        team=row.get("team", "DEV"),
                        name=row.get("name", ""),
                        optimistic=float(row.get("optimistic", 1) or 1),
                        most_likely=float(row.get("most_likely", 2) or 2),
                        pessimistic=float(row.get("pessimistic", 3) or 3),
                        feed_forwards=feed_forwards,
                        feedbacks=feedbacks,
                        rework_probability=float(row.get("rework_probability", 0) or 0),
                        priority=priority,
                        status=status,
                    )
                )
            except Exception as e:
                logger.warning(f"Error parsing task row: {e}")
        return tasks

    def _load_tests(self, file_id: str) -> list[TestCase]:
        """Load test cases from Drive CSV."""
        rows = self._load_csv_from_drive(file_id)
        tests = []
        for row in rows:
            try:
                tests.append(
                    TestCase(
                        id=row.get("id", ""),
                        story_id=row.get("story_id", ""),
                        title=row.get("title", ""),
                        steps=row.get("steps", ""),
                        expected_result=row.get("expected_result", ""),
                    )
                )
            except Exception as e:
                logger.warning(f"Error parsing test row: {e}")
        return tests

    def _load_dacu_data(self, project: DriveProject) -> DACUData:
        """Load DACU data from Drive files.

        Args:
            project: Project with DACU file IDs.

        Returns:
            Loaded DACUData.
        """
        data = DACUData()

        # Load cost analysis
        if "cost_analysis.json" in project.dacu_files:
            file_id = project.dacu_files["cost_analysis.json"]
            cost_json = self.client.download_json(file_id)
            data.cost_analysis = self._parse_cost_analysis(cost_json)

        # Load DSM relations (graph)
        if "dsm_relations_clusters.json" in project.dacu_files:
            file_id = project.dacu_files["dsm_relations_clusters.json"]
            relations_json = self.client.download_json(file_id)
            data.dsm_graph = self._parse_dsm_graph(relations_json)

        # Load discount viability
        if "discount_viability.csv" in project.dacu_files:
            file_id = project.dacu_files["discount_viability.csv"]
            rows = self._load_csv_from_drive(file_id)
            data.discount_viability = self._parse_discount_viability(rows)

        return data

    def _parse_cost_analysis(self, data: dict[str, Any]) -> dict[str, SlotCostAnalysis]:
        """Parse cost analysis JSON into schema objects."""
        result = {}
        for slot_key, slot_data in data.items():
            if not isinstance(slot_data, dict):
                continue

            try:
                # Parse PERT distributions
                duration = slot_data.get("duration", {})
                cost = slot_data.get("cost", {})
                break_even = slot_data.get("break_even_rate", {})

                result[slot_key] = SlotCostAnalysis(
                    slot_config=slot_key,
                    n_simulations=slot_data.get("n_simulations", 1000),
                    duration=PERTDistribution(
                        p50=duration.get("p50", 0),
                        p85=duration.get("p85", 0),
                        unit=duration.get("unit", "weeks"),
                    ),
                    cost=PERTDistribution(
                        p50=cost.get("p50", 0),
                        p85=cost.get("p85", 0),
                        unit=cost.get("unit", "$"),
                    ),
                    break_even_rate=PERTDistribution(
                        p50=break_even.get("p50", 0),
                        p85=break_even.get("p85", 0),
                        unit=break_even.get("unit", "$/hr"),
                    ),
                    max_safe_discount=slot_data.get("max_safe_discount", 0),
                    team=TeamConfig(
                        devs=slot_data.get("team", {}).get("devs", 3),
                        hours_per_week_per_dev=slot_data.get("team", {}).get(
                            "hours_per_week_per_dev", 20
                        ),
                        focus_factor=slot_data.get("team", {}).get("focus_factor", 0.65),
                    ),
                    costs=CostConfig(
                        labor_rate_per_hour=slot_data.get("costs", {}).get(
                            "labor_rate_per_hour", 10.36
                        ),
                        fixed_monthly=slot_data.get("costs", {}).get("fixed_monthly", 700),
                    ),
                    pricing=PricingConfig(
                        market_rate=slot_data.get("pricing", {}).get("market_rate", 67),
                    ),
                )
            except Exception as e:
                logger.warning(f"Error parsing cost analysis slot {slot_key}: {e}")

        return result

    def _parse_dsm_graph(self, data: dict[str, Any]) -> DSMGraph:
        """Parse DSM relations JSON into graph schema."""
        nodes = []
        stories = data.get("stories", [])

        for story in stories:
            if not isinstance(story, dict):
                continue

            try:
                node_id = story.get("id", "")
                nodes.append(
                    DSMNode(
                        id=node_id,
                        task_id=node_id.split(" - ")[0] if " - " in node_id else node_id,
                        task_name=node_id.split(" - ")[1] if " - " in node_id else "",
                        optimistic=story.get("pert", {}).get("optimistic", 1),
                        most_likely=story.get("pert", {}).get("most_likely", 2),
                        pessimistic=story.get("pert", {}).get("pessimistic", 3),
                        cluster=story.get("cluster"),
                        color=story.get("color"),
                        in_edges=story.get("in", []),
                        out_edges=story.get("out", []),
                    )
                )
            except Exception as e:
                logger.warning(f"Error parsing DSM node: {e}")

        # Build stats
        clusters = data.get("clusters", [])
        total_deps = sum(len(n.out_edges) for n in nodes)
        feedback_loops = sum(1 for n in nodes if n.in_edges)

        stats = DSMStats(
            total_tasks=len(nodes),
            total_dependencies=total_deps,
            feedback_loops=feedback_loops,
            clusters_count=len(clusters),
            coupling_density=data.get("coupling_density", 0.0),
        )

        return DSMGraph(
            nodes=nodes,
            clusters=clusters,
            stats=stats,
        )

    def _parse_discount_viability(self, rows: list[dict[str, str]]) -> list[DiscountScenario]:
        """Parse discount viability CSV rows."""
        scenarios = []
        for row in rows:
            try:
                scenarios.append(
                    DiscountScenario(
                        discount_pct=int(float(row.get("discount_pct", 0))),
                        effective_rate=float(row.get("effective_rate", 0)),
                        revenue_p50=float(row.get("revenue_p50", 0)),
                        revenue_p85=float(row.get("revenue_p85", 0)),
                        cost_p50=float(row.get("cost_p50", 0)),
                        cost_p85=float(row.get("cost_p85", 0)),
                        margin_p50=float(row.get("margin_p50", 0)),
                        margin_p85=float(row.get("margin_p85", 0)),
                        margin_pct_p50=float(row.get("margin_pct_p50", 0)),
                        profit_probability=float(row.get("profit_probability", 0)),
                        is_safe=row.get("is_safe", "").lower() in ("true", "yes", "1"),
                        slot_config=row.get("slot_config", ""),
                    )
                )
            except Exception as e:
                logger.warning(f"Error parsing discount row: {e}")
        return scenarios


class DriveProjectLoader:
    """Unified loader for projects from Google Drive."""

    def __init__(self, root_folder_id: str) -> None:
        """Initialize Drive project loader.

        Args:
            root_folder_id: ID of root folder containing projects.
        """
        from dsm_viewer.gdrive import GoogleDriveClient

        self.root_folder_id = root_folder_id
        self.client = GoogleDriveClient()
        self.discovery = DriveProjectDiscovery(self.client, root_folder_id)
        self.data_loader = DriveDataLoader(self.client)

    def list_projects(self) -> list[DriveProject]:
        """List all available projects from Drive.

        Returns:
            List of discovered Drive projects.
        """
        return self.discovery.discover_projects()

    def load_project(self, project_name: str) -> UnifiedProject | None:
        """Load a project by name.

        Args:
            project_name: Name of the project folder.

        Returns:
            UnifiedProject or None if not found.
        """
        drive_project = self.discovery.get_project(project_name)
        if not drive_project:
            logger.warning(f"Project not found in Drive: {project_name}")
            return None

        return self.data_loader.load_project(drive_project)

    def load_all_projects(self) -> list[UnifiedProject]:
        """Load all discovered projects.

        Returns:
            List of loaded projects.
        """
        projects: list[UnifiedProject] = []
        for drive_project in self.discovery.discover_projects():
            try:
                project = self.data_loader.load_project(drive_project)
                projects.append(project)
            except Exception as e:
                logger.error(f"Error loading project {drive_project.name}: {e}")
        return projects


def to_discovered_project(drive_project: DriveProject) -> DiscoveredProject:
    """Convert DriveProject to DiscoveredProject for compatibility."""
    p = Path(drive_project.folder_id)
    return DiscoveredProject(
        name=drive_project.name,
        path=p,
        dsm_planning_path=p if drive_project.has_dsm_planning else None,
        dacu_path=p if drive_project.has_dacu else None,
    )
