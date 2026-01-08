"""
Column Schema Definitions - Single Source of Truth.

This module defines all column names used by DACU output and DSM Planning.
Both systems MUST use these constants to ensure compatibility.

Architecture:
    1. User's CSV has arbitrary column names
    2. Config YAML defines mapping: user_column → schema_column
    3. normalize_dataframe() renames columns to canonical names
    4. All downstream code uses DACU_TASKS_SCHEMA constants
"""

from __future__ import annotations

from dataclasses import dataclass, fields
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    import pandas as pd


@dataclass(frozen=True)
class TasksColumnSchema:
    """
    Canonical column names for the 03_tasks.csv file.

    This is the internal schema that all pipeline code uses.
    User CSV columns are mapped to these names via config.
    """

    # === IDENTIFICATION ===
    id: str = "ID"
    project: str = "Proyecto"
    feature_id: str = "Feature_ID"
    story_id: str = "Story_ID"
    team: str = "Team"
    name: str = "Nombre"

    # === PHASE/GROUPING ===
    phase: str = "Phase"

    # === DEPENDENCIES (DSM Structure) ===
    feedforwards: str = "FeedForwards"
    feedbacks: str = "Feedbacks"
    rework_probs: str = "Rework_Probs"

    # === PERT ESTIMATION ===
    optimistic: str = "O"
    most_likely: str = "P"
    pessimistic: str = "Pe"

    # === METADATA ===
    priority: str = "Prioridad"
    status: str = "Estado"

    def get_canonical_names(self) -> dict[str, str]:
        """Get mapping of field names to canonical column names."""
        return {f.name: getattr(self, f.name) for f in fields(self)}


# Global schema instance - the single source of truth
DACU_TASKS_SCHEMA = TasksColumnSchema()

# Required columns that MUST be present in 03_tasks.csv
DACU_TASKS_REQUIRED_COLUMNS = [
    DACU_TASKS_SCHEMA.id,
    DACU_TASKS_SCHEMA.project,
    DACU_TASKS_SCHEMA.feature_id,
    DACU_TASKS_SCHEMA.team,
    DACU_TASKS_SCHEMA.name,
    DACU_TASKS_SCHEMA.feedforwards,
    DACU_TASKS_SCHEMA.optimistic,
    DACU_TASKS_SCHEMA.most_likely,
    DACU_TASKS_SCHEMA.pessimistic,
]

# Optional columns
DACU_TASKS_OPTIONAL_COLUMNS = [
    DACU_TASKS_SCHEMA.feedbacks,
    DACU_TASKS_SCHEMA.rework_probs,
    DACU_TASKS_SCHEMA.priority,
    DACU_TASKS_SCHEMA.status,
    DACU_TASKS_SCHEMA.phase,
    DACU_TASKS_SCHEMA.story_id,
]


def validate_tasks_columns(df_columns: list[str]) -> dict[str, list[str]]:
    """
    Validate that a DataFrame has the required DACU tasks columns.

    Args:
        df_columns: List of column names from a DataFrame

    Returns:
        Dict with 'missing' and 'extra' column lists

    Raises:
        ValueError: If required columns are missing
    """
    columns_set = set(df_columns)
    required_set = set(DACU_TASKS_REQUIRED_COLUMNS)

    missing = required_set - columns_set
    extra = columns_set - required_set - set(DACU_TASKS_OPTIONAL_COLUMNS)

    if missing:
        raise ValueError(
            f"Missing required columns in 03_tasks.csv: {sorted(missing)}. "
            f"Expected columns: {DACU_TASKS_REQUIRED_COLUMNS}"
        )

    return {
        "missing": sorted(missing),
        "extra": sorted(extra),
    }


def build_column_mapping(config: dict[str, Any]) -> dict[str, str]:
    """
    Build column mapping from config YAML.

    The config should have a 'column_mapping' section like:
        column_mapping:
          Task_ID: ID
          Nombre_Tarea: Nombre
          PERT_O: O
          ...

    Args:
        config: Configuration dictionary from YAML

    Returns:
        Dict mapping user column names → canonical schema names
    """
    # Check for explicit column_mapping section first
    if "column_mapping" in config:
        return dict(config["column_mapping"])

    # Fallback: build mapping from legacy config structure
    mapping: dict[str, str] = {}
    schema = DACU_TASKS_SCHEMA

    # From 'columns' section (DSM analysis)
    columns_cfg = config.get("columns", {})
    if columns_cfg.get("story_id"):
        mapping[columns_cfg["story_id"]] = schema.id
    if columns_cfg.get("story_name"):
        mapping[columns_cfg["story_name"]] = schema.name
    if columns_cfg.get("dependencies"):
        mapping[columns_cfg["dependencies"]] = schema.feedforwards

    # From 'simulation.columns' section
    sim_cols = config.get("simulation", {}).get("columns", {})
    if sim_cols.get("task_id"):
        mapping[sim_cols["task_id"]] = schema.id
    if sim_cols.get("dependencies"):
        mapping[sim_cols["dependencies"]] = schema.feedforwards
    if sim_cols.get("feedbacks"):
        mapping[sim_cols["feedbacks"]] = schema.feedbacks
    if sim_cols.get("rework_probs"):
        mapping[sim_cols["rework_probs"]] = schema.rework_probs
    if sim_cols.get("optimistic"):
        mapping[sim_cols["optimistic"]] = schema.optimistic
    if sim_cols.get("most_likely"):
        mapping[sim_cols["most_likely"]] = schema.most_likely
    if sim_cols.get("pessimistic"):
        mapping[sim_cols["pessimistic"]] = schema.pessimistic
    if sim_cols.get("team"):
        mapping[sim_cols["team"]] = schema.team
    if sim_cols.get("phase"):
        mapping[sim_cols["phase"]] = schema.phase
    if sim_cols.get("story_id"):
        mapping[sim_cols["story_id"]] = schema.story_id

    return mapping


def normalize_dataframe(
    df: pd.DataFrame,
    column_mapping: dict[str, str],
    inplace: bool = False,
) -> pd.DataFrame:
    """
    Normalize DataFrame columns to canonical schema names.

    Args:
        df: DataFrame with user column names
        column_mapping: Dict mapping user columns → schema columns
        inplace: If True, modify df in place

    Returns:
        DataFrame with canonical column names
    """
    if not inplace:
        df = df.copy()

    # Build rename dict for columns that exist in df
    rename_dict = {
        user_col: schema_col
        for user_col, schema_col in column_mapping.items()
        if user_col in df.columns and user_col != schema_col
    }

    if rename_dict:
        df.rename(columns=rename_dict, inplace=True)

    return df


def get_column_name(
    config: dict[str, Any],
    schema_field: str,
    default: str | None = None,
) -> str:
    """
    Get the user's column name for a schema field.

    Useful when you need to read user's original CSV without normalization.

    Args:
        config: Configuration dictionary
        schema_field: Schema field name (e.g., 'id', 'name', 'feedforwards')
        default: Default value if not found

    Returns:
        User's column name from config
    """
    schema = DACU_TASKS_SCHEMA
    canonical = getattr(schema, schema_field, None)

    if canonical is None:
        return default or schema_field

    # Check column_mapping (reverse lookup)
    col_mapping = config.get("column_mapping", {})
    for user_col, schema_col in col_mapping.items():
        if schema_col == canonical:
            return user_col

    # Fallback to legacy config
    mapping = build_column_mapping(config)
    for user_col, schema_col in mapping.items():
        if schema_col == canonical:
            return user_col

    return default or canonical
