"""Utility functions for dashboard routes.

File loading and data extraction helpers.
"""

from __future__ import annotations

import contextlib
import csv
import json
from pathlib import Path
from typing import Any

from dsm_viewer.schemas.models import DataSourceConfig


def _get_search_paths(base_path: Path) -> list[tuple[Path, str]]:
    """Get list of paths to search including methodology subfolders.

    Returns list of (path, relative_prefix) tuples for URL construction.
    """
    paths = [(base_path, "")]

    # Add methodology subfolders (DSM and DACU folders)
    if base_path.exists():
        for subdir in sorted(base_path.iterdir()):
            if subdir.is_dir() and not subdir.name.startswith("."):
                paths.append((subdir, subdir.name))

    return paths


def load_json_file(
    execution_path: Path, filename: str, input_dir: Path | None
) -> dict[str, Any] | None:
    """Load a JSON file from the execution directory or methodology subfolders."""
    if input_dir is None:
        return None

    # Resolve base path
    base_path = input_dir.parent / execution_path
    if not base_path.exists():
        base_path = input_dir / execution_path

    if not base_path.exists():
        return None

    # Try direct path first
    direct_path = base_path / filename
    if direct_path.exists():
        try:
            return json.loads(direct_path.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            pass

    # Search in methodology subfolders (DSM and DACU folders)
    for subdir in base_path.iterdir():
        if subdir.is_dir():
            subpath = subdir / filename
            if subpath.exists():
                try:
                    return json.loads(subpath.read_text(encoding="utf-8"))
                except (json.JSONDecodeError, OSError):
                    continue

    return None


def find_tasks_csv(
    execution_path: Path, input_dir: Path | None, config: DataSourceConfig | None = None
) -> Path | None:
    """Find the tasks CSV file in the execution directory.

    Uses config.dsm_files.tasks if config provided, otherwise searches for *_tasks.csv pattern.
    """
    if input_dir is None:
        return None

    base_path = input_dir.parent / execution_path
    if not base_path.exists():
        base_path = input_dir / execution_path

    if not base_path.exists():
        return None

    # Use configured filename if provided
    if config and config.dsm_files.tasks:
        tasks_filename = config.dsm_files.tasks
        # Search exact filename in base_path and methodology subfolders
        if (base_path / tasks_filename).exists():
            return base_path / tasks_filename
        for subdir in base_path.iterdir():
            if subdir.is_dir() and (subdir / tasks_filename).exists():
                return subdir / tasks_filename
        return None

    # No config - use pattern matching for E*_*_tasks.csv (e.g., E3_3_tasks.csv, E3_4_tasks.csv)
    # Search in base_path first
    matches = sorted(base_path.glob("E*_*_tasks.csv"))
    if matches:
        return matches[0]

    # Search in methodology subfolders (DACU folder typically has tasks)
    for subdir in sorted(base_path.iterdir()):
        if subdir.is_dir() and not subdir.name.startswith("."):
            matches = sorted(subdir.glob("E*_*_tasks.csv"))
            if matches:
                return matches[0]

    return None


def load_task_sequence(
    execution_path: Path, input_dir: Path | None, config: DataSourceConfig | None = None
) -> list[str]:
    """Load task execution sequence from torn matrix CSV.

    Uses config.dacu_files.torn_matrix_scc and torn_matrix_tarjan if provided.
    Searches in base path and methodology subfolders.
    """
    if input_dir is None:
        return []

    base_path = input_dir.parent / execution_path
    if not base_path.exists():
        base_path = input_dir / execution_path

    if not base_path.exists():
        return []

    # Use configured filenames or defaults
    if config:
        csv_files = [
            config.dacu_files.torn_matrix_scc,
            config.dacu_files.torn_matrix_tarjan,
        ]
    else:
        csv_files = [
            "dsm_torn_matrix_clusters_scc_tearing.csv",
            "dsm_torn_matrix_clusters_tarjans_dfs.csv",
        ]

    # Search in base path and methodology subfolders
    for search_path, _ in _get_search_paths(base_path):
        for csv_file in csv_files:
            csv_path = search_path / csv_file
            if csv_path.exists():
                try:
                    with csv_path.open(encoding="utf-8") as f:
                        reader = csv.DictReader(f)
                        return [row.get("name", "") for row in reader if row.get("name")]
                except (OSError, csv.Error):
                    continue

    return []


def find_simulation_files(
    execution_path: Path,
    input_dir: Path | None,
    slot: str | None = None,
    config: DataSourceConfig | None = None,
) -> dict[str, Any]:
    """Find simulation result files and plots, optionally filtered by slot.

    Uses config.slot_patterns.simulation_plot and simulation_results if provided.
    Searches in base path and methodology subfolders.
    """
    if input_dir is None:
        return {}

    base_path = input_dir.parent / execution_path
    if not base_path.exists():
        base_path = input_dir / execution_path

    if not base_path.exists():
        return {}

    result: dict[str, Any] = {
        "plots": [],
        "result_files": [],
    }

    # Get patterns from config or use defaults
    plot_pattern = config.slot_patterns.simulation_plot if config else "simulation_plot_{slot}.png"
    results_pattern = (
        config.slot_patterns.simulation_results if config else "simulation_results_{slot}.csv"
    )

    # Convert pattern to glob pattern (replace {slot} with *)
    plot_glob = plot_pattern.replace("{slot}", "*")
    results_glob = results_pattern.replace("{slot}", "*")

    # Extract prefix for slot number extraction
    plot_prefix = plot_pattern.split("{slot}")[0]
    plot_suffix = plot_pattern.split("{slot}")[1] if "{slot}" in plot_pattern else ""
    results_prefix = results_pattern.split("{slot}")[0]

    # Search in base path and methodology subfolders
    for search_path, subdir_name in _get_search_paths(base_path):
        # Build URL prefix for this search path
        url_prefix = f"{execution_path}/{subdir_name}" if subdir_name else str(execution_path)

        # Find simulation plot PNGs (filter by slot if specified)
        for match in sorted(search_path.glob(plot_glob)):
            # Extract slot number from filename
            plot_num = match.stem.replace(plot_prefix.rstrip("."), "")
            if plot_suffix:
                plot_num = plot_num.replace(plot_suffix.lstrip(".").replace(".png", ""), "")
            # If slot is specified, only include matching plots
            if slot and plot_num != slot and plot_num != "0":
                continue
            result["plots"].append(
                {
                    "key": match.stem,
                    "label": f"Simulation Plot {plot_num}",
                    "url": f"/view/{url_prefix}/{match.name}",
                }
            )

        # Find simulation result CSVs (filter by slot if specified)
        for match in sorted(search_path.glob(results_glob)):
            slot_num = match.stem.replace(results_prefix.rstrip("."), "")
            # If slot is specified, only include matching results
            if slot and slot_num != slot:
                continue
            result["result_files"].append(
                {
                    "key": match.stem,
                    "label": f"Slot {slot_num}",
                    "path": str(match),
                }
            )

    return result


def find_html_visualizations(
    execution_path: Path,
    input_dir: Path | None,
    slot: str | None = None,
    config: DataSourceConfig | None = None,
) -> dict[str, list[dict[str, str]]]:
    """Find pre-generated HTML visualization files, optionally filtered by slot.

    Uses config.slot_patterns and config.dacu_files if provided.
    Searches in base path and methodology subfolders.
    """
    if input_dir is None:
        return {}

    base_path = input_dir.parent / execution_path
    if not base_path.exists():
        base_path = input_dir / execution_path

    if not base_path.exists():
        return {}

    visualizations: dict[str, list[dict[str, str]]] = {
        "cost_distribution": [],
        "break_even": [],
        "other": [],
    }

    # Get patterns from config or use defaults
    cost_dist_pattern = (
        config.slot_patterns.cost_distribution if config else "cost_distribution_{slot}.html"
    )
    break_even_pattern = config.slot_patterns.break_even if config else "break_even_{slot}.html"

    # Convert patterns to glob
    cost_dist_glob = cost_dist_pattern.replace("{slot}", "*")
    break_even_glob = break_even_pattern.replace("{slot}", "*")

    # Extract prefixes for slot extraction
    cost_dist_prefix = cost_dist_pattern.split("{slot}")[0]
    break_even_prefix = break_even_pattern.split("{slot}")[0]

    # Get other filenames from config or use defaults
    cost_summary = config.dacu_files.cost_summary if config else "cost_summary.html"
    discount_heatmap = config.dacu_files.discount_heatmap if config else "discount_heatmap.html"

    # Search in base path and methodology subfolders
    for search_path, subdir_name in _get_search_paths(base_path):
        url_prefix = f"{execution_path}/{subdir_name}" if subdir_name else str(execution_path)

        # Find cost distribution files (filter by slot if specified)
        for match in sorted(search_path.glob(cost_dist_glob)):
            slot_num = match.stem.replace(cost_dist_prefix.rstrip("."), "")
            if slot and slot_num != slot:
                continue
            visualizations["cost_distribution"].append(
                {
                    "key": match.stem,
                    "label": f"Slot {slot_num}",
                    "url": f"/view/{url_prefix}/{match.name}",
                }
            )

        # Find break-even files (filter by slot if specified)
        for match in sorted(search_path.glob(break_even_glob)):
            slot_num = match.stem.replace(break_even_prefix.rstrip("."), "")
            if slot and slot_num != slot:
                continue
            visualizations["break_even"].append(
                {
                    "key": match.stem,
                    "label": f"Slot {slot_num}",
                    "url": f"/view/{url_prefix}/{match.name}",
                }
            )

        # Find other HTML visualizations
        other_files = [
            (cost_summary, "Cost Summary"),
            (discount_heatmap, "Discount Heatmap"),
        ]
        for filename, label in other_files:
            if (search_path / filename).exists():
                visualizations["other"].append(
                    {
                        "key": filename.replace(".html", ""),
                        "label": label,
                        "url": f"/view/{url_prefix}/{filename}",
                    }
                )

    return visualizations


def load_execution_report(
    execution_path: Path, input_dir: Path | None, config: DataSourceConfig | None = None
) -> dict[str, Any] | None:
    """Load DACU execution report if available.

    Uses config.dsm_files.execution_report if provided.
    """
    filename = config.dsm_files.execution_report if config else "E8_1_execution_report.json"
    return load_json_file(execution_path, filename, input_dir)


def load_csv_counts(
    execution_path: Path, input_dir: Path | None, config: DataSourceConfig | None = None
) -> dict[str, int]:
    """Load counts from DSM Planning CSV files.

    Uses config.dsm_files for filenames if provided.
    Searches in base path and methodology subfolders.
    """
    if input_dir is None:
        return {}

    base_path = input_dir.parent / execution_path
    if not base_path.exists():
        base_path = input_dir / execution_path

    if not base_path.exists():
        return {}

    counts: dict[str, int] = {}

    # Build mappings from config or use defaults
    if config:
        csv_mappings = {
            "personas": config.dsm_files.personas,
            "projects": config.dsm_files.projects,
            "features": config.dsm_files.features,
            "questions": config.dsm_files.questions,
            "stories": config.dsm_files.stories,
            "tasks": config.dsm_files.tasks,
            "tests": config.dsm_files.tests,
            "metrics": config.dsm_files.metrics,
        }
    else:
        csv_mappings = {
            "personas": "E2_1_personas.csv",
            "projects": "E2_2_projects.csv",
            "features": "E2_3_features.csv",
            "questions": "E2_4_questions.csv",
            "stories": "E3_1_stories.csv",
            "tasks": "E3_4_tasks.csv",
            "tests": "E3_5_tests.csv",
            "metrics": "E4_3_metrics.csv",
        }

    # Search in base path and methodology subfolders
    for search_path, _ in _get_search_paths(base_path):
        for key, filename in csv_mappings.items():
            if key in counts:
                continue  # Already found
            csv_path = search_path / filename
            if csv_path.exists():
                try:
                    with csv_path.open(encoding="utf-8") as f:
                        reader = csv.reader(f)
                        counts[key] = sum(1 for _ in reader) - 1  # Subtract header
                except (OSError, csv.Error):
                    continue

    return counts


def load_projects_summary(
    execution_path: Path, input_dir: Path | None, config: DataSourceConfig | None = None
) -> list[dict[str, Any]]:
    """Load project summary from projects CSV.

    Uses config.dsm_files.projects if provided.
    Searches in base path and methodology subfolders.
    """
    if input_dir is None:
        return []

    base_path = input_dir.parent / execution_path
    if not base_path.exists():
        base_path = input_dir / execution_path

    if not base_path.exists():
        return []

    filename = config.dsm_files.projects if config else "E2_2_projects.csv"

    # Search in base path and methodology subfolders
    for search_path, _ in _get_search_paths(base_path):
        csv_path = search_path / filename
        if csv_path.exists():
            try:
                with csv_path.open(encoding="utf-8") as f:
                    reader = csv.DictReader(f)
                    return list(reader)
            except (OSError, csv.Error):
                continue

    return []


def load_features_by_project(
    execution_path: Path, input_dir: Path | None, config: DataSourceConfig | None = None
) -> dict[str, list[dict[str, Any]]]:
    """Load features grouped by project from features CSV.

    Uses config.dsm_files.features if provided.
    Searches in base path and methodology subfolders.
    """
    if input_dir is None:
        return {}

    base_path = input_dir.parent / execution_path
    if not base_path.exists():
        base_path = input_dir / execution_path

    if not base_path.exists():
        return {}

    filename = config.dsm_files.features if config else "E2_3_features.csv"

    # Search in base path and methodology subfolders
    for search_path, _ in _get_search_paths(base_path):
        csv_path = search_path / filename
        if csv_path.exists():
            try:
                features_by_project: dict[str, list[dict[str, Any]]] = {}
                with csv_path.open(encoding="utf-8") as f:
                    reader = csv.DictReader(f)
                    for row in reader:
                        project = row.get("Project", "Unknown")
                        if project not in features_by_project:
                            features_by_project[project] = []
                        features_by_project[project].append(row)
                return features_by_project
            except (OSError, csv.Error):
                continue

    return {}


def calculate_pert_totals(
    execution_path: Path, input_dir: Path | None, config: DataSourceConfig | None = None
) -> dict[str, float]:
    """Calculate PERT totals from tasks CSV.

    Uses config.dsm_files.tasks if provided.
    Searches in base path and methodology subfolders.
    """
    if input_dir is None:
        return {}

    base_path = input_dir.parent / execution_path
    if not base_path.exists():
        base_path = input_dir / execution_path

    if not base_path.exists():
        return {}

    filename = config.dsm_files.tasks if config else "E3_4_tasks.csv"

    # Search in base path and methodology subfolders
    for search_path, _ in _get_search_paths(base_path):
        csv_path = search_path / filename
        if csv_path.exists():
            try:
                optimistic = 0.0
                most_likely = 0.0
                pessimistic = 0.0
                task_count = 0

                with csv_path.open(encoding="utf-8") as f:
                    reader = csv.DictReader(f)
                    for row in reader:
                        try:
                            o = float(row.get("Optimistic", 0) or 0)
                            m = float(row.get("Most_Likely", 0) or 0)
                            p = float(row.get("Pessimistic", 0) or 0)
                            optimistic += o
                            most_likely += m
                            pessimistic += p
                            task_count += 1
                        except (ValueError, TypeError):
                            continue

                if task_count == 0:
                    continue

                # PERT calculation: (O + 4M + P) / 6
                pert_total = (optimistic + 4 * most_likely + pessimistic) / 6
                pert_std = (pessimistic - optimistic) / 6

                return {
                    "optimistic": optimistic,
                    "most_likely": most_likely,
                    "pessimistic": pessimistic,
                    "pert_expected": pert_total,
                    "pert_std": pert_std,
                    "task_count": task_count,
                }
            except (OSError, csv.Error):
                continue

    return {}


def load_discount_viability(
    execution_path: Path,
    input_dir: Path | None,
    slot: str | None = None,
    config: DataSourceConfig | None = None,
) -> list[dict]:
    """Load discount viability data from CSV.

    Uses config.dacu_files.discount_viability if provided.
    Searches in base path and methodology subfolders.
    """
    if input_dir is None:
        return []

    base_path = input_dir.parent / execution_path
    if not base_path.exists():
        base_path = input_dir / execution_path

    if not base_path.exists():
        return []

    filename = config.dacu_files.discount_viability if config else "discount_viability.csv"

    # Search in base path and methodology subfolders
    for search_path, _ in _get_search_paths(base_path):
        csv_path = search_path / filename
        if csv_path.exists():
            try:
                with csv_path.open(encoding="utf-8") as f:
                    reader = csv.DictReader(f)
                    rows = list(reader)

                # Filter by slot if specified
                if slot:
                    rows = [r for r in rows if r.get("slot_config") == slot]

                # Convert numeric fields
                for row in rows:
                    for key in [
                        "discount_pct",
                        "effective_rate",
                        "revenue_p50",
                        "revenue_p85",
                        "cost_p50",
                        "cost_p85",
                        "margin_p50",
                        "margin_p85",
                        "margin_pct_p50",
                        "profit_probability",
                    ]:
                        if key in row:
                            with contextlib.suppress(ValueError, TypeError):
                                row[key] = float(row[key])
                    if "is_safe" in row:
                        row["is_safe"] = row["is_safe"].lower() == "true"

                return rows
            except (OSError, csv.Error):
                continue

    return []


def load_questions(
    execution_path: Path,
    input_dir: Path | None,
    config: DataSourceConfig | None = None,
) -> list[dict[str, Any]]:
    """Load questions from questions CSV.

    Uses config.dsm_files.questions if provided.
    Searches in base path and methodology subfolders.
    """
    if input_dir is None:
        return []

    base_path = input_dir.parent / execution_path
    if not base_path.exists():
        base_path = input_dir / execution_path

    if not base_path.exists():
        return []

    filename = config.dsm_files.questions if config else "E2_4_questions.csv"

    # Search in base path and methodology subfolders
    for search_path, _ in _get_search_paths(base_path):
        csv_path = search_path / filename
        if csv_path.exists():
            try:
                with csv_path.open(encoding="utf-8") as f:
                    reader = csv.DictReader(f)
                    return list(reader)
            except (OSError, csv.Error):
                continue

    return []


def load_features_list(
    execution_path: Path,
    input_dir: Path | None,
    config: DataSourceConfig | None = None,
) -> list[dict[str, Any]]:
    """Load features as flat list from features CSV.

    Uses config.dsm_files.features if provided.
    Searches in base path and methodology subfolders.
    """
    if input_dir is None:
        return []

    base_path = input_dir.parent / execution_path
    if not base_path.exists():
        base_path = input_dir / execution_path

    if not base_path.exists():
        return []

    filename = config.dsm_files.features if config else "E2_3_features.csv"

    # Search in base path and methodology subfolders
    for search_path, _ in _get_search_paths(base_path):
        csv_path = search_path / filename
        if csv_path.exists():
            try:
                with csv_path.open(encoding="utf-8") as f:
                    reader = csv.DictReader(f)
                    return list(reader)
            except (OSError, csv.Error):
                continue

    return []


def load_tasks_list(
    execution_path: Path,
    input_dir: Path | None,
    config: DataSourceConfig | None = None,
) -> list[dict[str, Any]]:
    """Load tasks as flat list from tasks CSV."""
    csv_path = find_tasks_csv(execution_path, input_dir, config)
    if csv_path and csv_path.exists():
        with contextlib.suppress(OSError, csv.Error):
            with csv_path.open(encoding="utf-8") as f:
                return list(csv.DictReader(f))
    return []
