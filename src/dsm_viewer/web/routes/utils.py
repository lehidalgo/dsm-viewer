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
