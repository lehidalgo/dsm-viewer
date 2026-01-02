"""Gantt chart generation for DSM Planning dashboard.

Generates Plotly.js-compatible JSON for DACU tasks visualization.
"""

from __future__ import annotations

import csv
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from dsm_viewer.schema.columns import DACU_TASKS_SCHEMA


@dataclass
class Task:
    """Represents a DACU task for Gantt visualization."""

    id: str
    name: str
    cluster: str
    priority: str
    team: str
    optimistic: float
    most_likely: float
    pessimistic: float
    feedforwards: list[str]
    feedbacks: list[str]

    @property
    def pert_expected(self) -> float:
        """Calculate PERT expected duration."""
        return (self.optimistic + 4 * self.most_likely + self.pessimistic) / 6


def _apply_column_mapping(row: dict[str, str], mapping: dict[str, str]) -> dict[str, str]:
    """Apply column mapping to normalize a CSV row to schema names."""
    normalized = {}
    for user_col, value in row.items():
        schema_col = mapping.get(user_col, user_col)
        normalized[schema_col] = value
    return normalized


def load_tasks_from_csv(
    csv_path: Path,
    column_mapping: dict[str, str] | None = None,
) -> list[Task]:
    """Load tasks from a DACU tasks CSV file.

    Uses DACU_TASKS_SCHEMA for column names (single source of truth).
    If column_mapping is provided, normalizes user columns to schema names.

    Args:
        csv_path: Path to the tasks CSV file.
        column_mapping: Optional dict mapping user columns → schema columns.

    Returns:
        List of Task objects.
    """
    schema = DACU_TASKS_SCHEMA
    tasks = []

    with csv_path.open(encoding="utf-8") as f:
        reader = csv.DictReader(f)

        for raw_row in reader:
            # Normalize columns if mapping provided
            row = _apply_column_mapping(raw_row, column_mapping) if column_mapping else raw_row

            # Parse feedforwards and feedbacks using schema column names
            feedforward_val = row.get(schema.feedforwards, "")
            feedback_val = row.get(schema.feedbacks, "")

            # Handle both comma and semicolon delimiters
            delimiter = ";" if ";" in feedforward_val else ","
            feedforwards = (
                [ff.strip() for ff in feedforward_val.split(delimiter) if ff.strip()]
                if feedforward_val
                else []
            )
            feedbacks = (
                [fb.strip() for fb in feedback_val.split(delimiter) if fb.strip()]
                if feedback_val
                else []
            )

            # Use project as cluster if no explicit cluster column
            cluster = row.get(schema.project, "Default")

            task = Task(
                id=row.get(schema.id, ""),
                name=row.get(schema.name, ""),
                cluster=cluster,
                priority=row.get(schema.priority, "MEDIA"),
                team=row.get(schema.team, "Default"),
                optimistic=float(row.get(schema.optimistic, 1) or 1),
                most_likely=float(row.get(schema.most_likely, 2) or 2),
                pessimistic=float(row.get(schema.pessimistic, 4) or 4),
                feedforwards=feedforwards,
                feedbacks=feedbacks,
            )
            tasks.append(task)

    return tasks


def _topological_sort(tasks: list[Task]) -> list[Task]:
    """Sort tasks by dependency order (topological sort)."""
    task_map = {t.id: t for t in tasks}
    visited = set()
    result = []

    def visit(task_id: str) -> None:
        if task_id in visited:
            return
        visited.add(task_id)

        task = task_map.get(task_id)
        if not task:
            return

        # Visit dependencies first
        for dep_id in task.feedforwards:
            visit(dep_id)

        result.append(task)

    for task in tasks:
        visit(task.id)

    return result


def _compute_schedule(tasks: list[Task], view: str = "dependency") -> list[dict[str, Any]]:
    """Compute task positions for the Gantt chart.

    Args:
        tasks: List of Task objects.
        view: View mode - "dependency" or "cluster".

    Returns:
        List of task data with start/end positions.
    """
    if view == "dependency":
        sorted_tasks = _topological_sort(tasks)
    else:
        # Cluster grouping - sort by cluster, then by dependency within cluster
        cluster_groups: dict[str, list[Task]] = {}
        for task in tasks:
            cluster_groups.setdefault(task.cluster, []).append(task)

        sorted_tasks = []
        for cluster in sorted(cluster_groups.keys()):
            cluster_tasks = _topological_sort(cluster_groups[cluster])
            sorted_tasks.extend(cluster_tasks)

    # Compute start times based on dependencies
    task_end_times: dict[str, float] = {}
    schedule = []

    for task in sorted_tasks:
        # Start time is max of all dependency end times
        start = 0.0
        for dep_id in task.feedforwards:
            if dep_id in task_end_times:
                start = max(start, task_end_times[dep_id])

        end = start + task.pert_expected
        task_end_times[task.id] = end

        schedule.append(
            {
                "id": task.id,
                "name": task.name,
                "cluster": task.cluster,
                "priority": task.priority,
                "team": task.team,
                "start": start,
                "end": end,
                "duration": task.pert_expected,
                "feedforwards": task.feedforwards,
                "feedbacks": task.feedbacks,
            }
        )

    return schedule


def _get_color(item: dict[str, Any], color_by: str, color_map: dict[str, str]) -> str:
    """Get color for a task based on coloring scheme."""
    if color_by == "priority":
        priority_colors = {
            "ALTA": "#EF4444",  # Red
            "MEDIA": "#F59E0B",  # Yellow
            "BAJA": "#10B981",  # Green
        }
        return priority_colors.get(item["priority"], "#6B7280")

    # Color by cluster or team
    key = item[color_by] if color_by in item else item["cluster"]
    if key not in color_map:
        # Assign a new color from palette
        palette = [
            "#3B82F6",  # Blue
            "#10B981",  # Green
            "#F59E0B",  # Yellow
            "#EF4444",  # Red
            "#8B5CF6",  # Purple
            "#EC4899",  # Pink
            "#14B8A6",  # Teal
            "#F97316",  # Orange
        ]
        color_map[key] = palette[len(color_map) % len(palette)]
    return color_map[key]


def generate_gantt_json(
    csv_path: Path,
    view: str = "dependency",
    color_by: str = "cluster",
    column_mapping: dict[str, str] | None = None,
) -> dict[str, Any]:
    """Generate Plotly.js-compatible JSON for Gantt chart.

    Args:
        csv_path: Path to the tasks CSV file.
        view: View mode - "dependency" or "cluster".
        color_by: Coloring scheme - "cluster", "priority", or "team".
        column_mapping: Optional dict mapping user columns → schema columns.

    Returns:
        Plotly chart data and layout as dict.
    """
    try:
        tasks = load_tasks_from_csv(csv_path, column_mapping)
    except Exception as e:
        return {"error": f"Failed to load tasks: {e!s}"}

    if not tasks:
        return {"error": "No tasks found in CSV file"}

    schedule = _compute_schedule(tasks, view)
    color_map: dict[str, str] = {}

    # Create horizontal bar chart data
    y_labels = []
    x_starts = []
    x_durations = []
    colors = []
    hover_texts = []

    for item in reversed(schedule):  # Reverse for top-to-bottom display
        y_labels.append(f"{item['id']}: {item['name'][:30]}")
        x_starts.append(item["start"])
        x_durations.append(item["duration"])
        colors.append(_get_color(item, color_by, color_map))

        hover_text = (
            f"<b>{item['name']}</b><br>"
            f"Cluster: {item['cluster']}<br>"
            f"Duration: {item['duration']:.1f} days<br>"
            f"Start: Day {item['start']:.0f}<br>"
            f"End: Day {item['end']:.0f}"
        )
        if item["feedforwards"]:
            hover_text += f"<br>Depends on: {', '.join(item['feedforwards'])}"
        if item["feedbacks"]:
            hover_text += f"<br>Feedbacks: {', '.join(item['feedbacks'])}"
        hover_texts.append(hover_text)

    data = [
        {
            "type": "bar",
            "orientation": "h",
            "y": y_labels,
            "x": x_durations,
            "base": x_starts,
            "marker": {"color": colors},
            "hovertemplate": hover_texts,
            "name": "",
        }
    ]

    layout = {
        "title": {"text": "Project Gantt Chart", "x": 0.5},
        "xaxis": {"title": "Days", "showgrid": True, "gridcolor": "#E5E7EB"},
        "yaxis": {"automargin": True, "tickfont": {"size": 10}},
        "bargap": 0.3,
        "height": max(400, len(schedule) * 30),
        "margin": {"l": 200, "r": 50, "t": 50, "b": 50},
        "showlegend": False,
        "hovermode": "closest",
    }

    # Add dependency arrows as shapes if in dependency view
    shapes = []
    if view == "dependency":
        y_index = {item["id"]: i for i, item in enumerate(reversed(schedule))}

        for item in schedule:
            for dep_id in item["feedforwards"]:
                if dep_id in y_index:
                    from_idx = y_index[dep_id]
                    to_idx = y_index[item["id"]]

                    # Find the dependency task's end time
                    dep_task = next((s for s in schedule if s["id"] == dep_id), None)
                    if dep_task:
                        shapes.append(
                            {
                                "type": "line",
                                "x0": dep_task["end"],
                                "y0": from_idx,
                                "x1": item["start"],
                                "y1": to_idx,
                                "line": {"color": "#9CA3AF", "width": 1, "dash": "dot"},
                            }
                        )

    if shapes:
        layout["shapes"] = shapes

    return {"data": data, "layout": layout}
