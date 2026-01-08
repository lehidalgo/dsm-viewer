"""Utility functions for dashboard routes.

File loading and data extraction helpers.
"""

from __future__ import annotations

import contextlib
import csv
import json
from pathlib import Path
from typing import Any


def load_json_file(
    execution_path: Path, filename: str, output_dir: Path | None
) -> dict[str, Any] | None:
    """Load a JSON file from the execution directory."""
    if output_dir is None:
        return None

    # Try different path resolutions
    paths_to_try = [
        execution_path / filename,
        output_dir / execution_path / filename,
        output_dir.parent / execution_path / filename,
    ]

    for path in paths_to_try:
        if path.exists():
            try:
                return json.loads(path.read_text(encoding="utf-8"))
            except (json.JSONDecodeError, OSError):
                continue
    return None


def find_tasks_csv(execution_path: Path, output_dir: Path | None) -> Path | None:
    """Find the tasks CSV file in the execution directory."""
    if output_dir is None:
        return None

    base_path = output_dir.parent / execution_path
    if not base_path.exists():
        base_path = output_dir / execution_path

    if not base_path.exists():
        return None

    # Look for tasks CSV files
    patterns = ["*_tasks*.csv", "03_tasks*.csv", "*tasks_input*.csv"]
    for pattern in patterns:
        matches = list(base_path.glob(pattern))
        if matches:
            return matches[0]

    return None


def load_task_sequence(execution_path: Path, output_dir: Path | None) -> list[str]:
    """Load task execution sequence from torn matrix CSV."""
    if output_dir is None:
        return []

    base_path = output_dir.parent / execution_path
    if not base_path.exists():
        base_path = output_dir / execution_path

    if not base_path.exists():
        return []

    # Try SCC tearing first, then Tarjan's DFS
    csv_files = [
        "dsm_torn_matrix_clusters_scc_tearing.csv",
        "dsm_torn_matrix_clusters_tarjans_dfs.csv",
    ]

    for csv_file in csv_files:
        csv_path = base_path / csv_file
        if csv_path.exists():
            try:
                with csv_path.open(encoding="utf-8") as f:
                    reader = csv.DictReader(f)
                    return [row.get("name", "") for row in reader if row.get("name")]
            except (OSError, csv.Error):
                continue

    return []


def find_simulation_files(
    execution_path: Path, output_dir: Path | None, slot: str | None = None
) -> dict[str, Any]:
    """Find simulation result files and plots, optionally filtered by slot."""
    if output_dir is None:
        return {}

    base_path = output_dir.parent / execution_path
    if not base_path.exists():
        base_path = output_dir / execution_path

    if not base_path.exists():
        return {}

    result: dict[str, Any] = {
        "plots": [],
        "result_files": [],
    }

    # Find simulation plot PNGs (filter by slot if specified)
    for match in sorted(base_path.glob("simulation_plot_*.png")):
        plot_num = match.stem.replace("simulation_plot_", "")
        # If slot is specified, only include matching plots
        if slot and plot_num != slot and plot_num != "0":
            continue
        result["plots"].append(
            {
                "key": match.stem,
                "label": f"Simulation Plot {plot_num}",
                "url": f"/view/{execution_path}/{match.name}",
            }
        )

    # Find simulation result CSVs (filter by slot if specified)
    for match in sorted(base_path.glob("simulation_results_*.csv")):
        slot_num = match.stem.replace("simulation_results_", "")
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
    execution_path: Path, output_dir: Path | None, slot: str | None = None
) -> dict[str, list[dict[str, str]]]:
    """Find pre-generated HTML visualization files, optionally filtered by slot."""
    if output_dir is None:
        return {}

    base_path = output_dir.parent / execution_path
    if not base_path.exists():
        base_path = output_dir / execution_path

    if not base_path.exists():
        return {}

    visualizations: dict[str, list[dict[str, str]]] = {
        "cost_distribution": [],
        "break_even": [],
        "other": [],
    }

    # Find cost distribution files (filter by slot if specified)
    for match in sorted(base_path.glob("cost_distribution_*.html")):
        slot_num = match.stem.replace("cost_distribution_", "")
        # If slot is specified, only include matching files
        if slot and slot_num != slot:
            continue
        visualizations["cost_distribution"].append(
            {
                "key": match.stem,
                "label": f"Slot {slot_num}",
                "url": f"/view/{execution_path}/{match.name}",
            }
        )

    # Find break-even files (filter by slot if specified)
    for match in sorted(base_path.glob("break_even_*.html")):
        slot_num = match.stem.replace("break_even_", "")
        # If slot is specified, only include matching files
        if slot and slot_num != slot:
            continue
        visualizations["break_even"].append(
            {
                "key": match.stem,
                "label": f"Slot {slot_num}",
                "url": f"/view/{execution_path}/{match.name}",
            }
        )

    # Find other HTML visualizations (always show these)
    other_files = [
        ("cost_summary.html", "Cost Summary"),
        ("discount_heatmap.html", "Discount Heatmap"),
    ]
    for filename, label in other_files:
        if (base_path / filename).exists():
            visualizations["other"].append(
                {
                    "key": filename.replace(".html", ""),
                    "label": label,
                    "url": f"/view/{execution_path}/{filename}",
                }
            )

    return visualizations


def load_execution_report(execution_path: Path, output_dir: Path | None) -> dict[str, Any] | None:
    """Load DACU execution report if available."""
    return load_json_file(execution_path, "E8_1_execution_report.json", output_dir)


def load_csv_counts(execution_path: Path, output_dir: Path | None) -> dict[str, int]:
    """Load counts from DACU CSV files."""
    if output_dir is None:
        return {}

    base_path = output_dir.parent / execution_path
    if not base_path.exists():
        base_path = output_dir / execution_path

    if not base_path.exists():
        return {}

    counts: dict[str, int] = {}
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

    for key, filename in csv_mappings.items():
        csv_path = base_path / filename
        if csv_path.exists():
            try:
                with csv_path.open(encoding="utf-8") as f:
                    reader = csv.reader(f)
                    counts[key] = sum(1 for _ in reader) - 1  # Subtract header
            except (OSError, csv.Error):
                continue

    return counts


def load_projects_summary(execution_path: Path, output_dir: Path | None) -> list[dict[str, Any]]:
    """Load project summary from E2_2_projects.csv."""
    if output_dir is None:
        return []

    base_path = output_dir.parent / execution_path
    if not base_path.exists():
        base_path = output_dir / execution_path

    csv_path = base_path / "E2_2_projects.csv"
    if not csv_path.exists():
        return []

    try:
        with csv_path.open(encoding="utf-8") as f:
            reader = csv.DictReader(f)
            return list(reader)
    except (OSError, csv.Error):
        return []


def load_features_by_project(
    execution_path: Path, output_dir: Path | None
) -> dict[str, list[dict[str, Any]]]:
    """Load features grouped by project from E2_3_features.csv."""
    if output_dir is None:
        return {}

    base_path = output_dir.parent / execution_path
    if not base_path.exists():
        base_path = output_dir / execution_path

    csv_path = base_path / "E2_3_features.csv"
    if not csv_path.exists():
        return {}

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
        return {}


def calculate_pert_totals(execution_path: Path, output_dir: Path | None) -> dict[str, float]:
    """Calculate PERT totals from tasks CSV."""
    if output_dir is None:
        return {}

    base_path = output_dir.parent / execution_path
    if not base_path.exists():
        base_path = output_dir / execution_path

    csv_path = base_path / "E3_4_tasks.csv"
    if not csv_path.exists():
        return {}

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
            return {}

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
        return {}


def load_discount_viability(
    execution_path: Path, output_dir: Path | None, slot: str | None = None
) -> list[dict]:
    """Load discount viability data from CSV."""
    if output_dir is None:
        return []

    base_path = output_dir.parent / execution_path
    if not base_path.exists():
        base_path = output_dir / execution_path

    csv_path = base_path / "discount_viability.csv"
    if not csv_path.exists():
        return []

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
        return []
