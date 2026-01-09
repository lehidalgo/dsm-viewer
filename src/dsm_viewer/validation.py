"""Data validation module for DSM Viewer.

Provides schema validation, data quality checks, and warning generation
for CSV and other data files loaded by the viewer.
"""

from __future__ import annotations

import csv
import logging
from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
from typing import Any

from dsm_viewer.schema.columns import (
    DACU_TASKS_OPTIONAL_COLUMNS,
    DACU_TASKS_REQUIRED_COLUMNS,
    DACU_TASKS_SCHEMA,
)

logger = logging.getLogger(__name__)

# Validation scoring configuration
SCORE_PENALTY_PER_ERROR = 5  # Points deducted per error
SCORE_PENALTY_MAX_ERROR = 30  # Maximum error penalty
SCORE_PENALTY_PER_WARNING = 1  # Points deducted per warning
SCORE_PENALTY_MAX_WARNING = 20  # Maximum warning penalty


class ValidationSeverity(str, Enum):
    """Severity level for validation issues."""

    ERROR = "error"
    WARNING = "warning"
    INFO = "info"


@dataclass
class ValidationIssue:
    """A single validation issue found during data validation."""

    severity: ValidationSeverity
    code: str
    message: str
    location: str | None = None
    details: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        """Convert to dictionary for JSON serialization."""
        return {
            "severity": self.severity.value,
            "code": self.code,
            "message": self.message,
            "location": self.location,
            "details": self.details,
        }


@dataclass
class ValidationResult:
    """Result of validating a data file or dataset."""

    is_valid: bool
    issues: list[ValidationIssue] = field(default_factory=list)
    schema_version: str = "1.0"
    file_path: str | None = None
    row_count: int = 0
    column_count: int = 0

    @property
    def error_count(self) -> int:
        """Count of error-level issues."""
        return sum(1 for i in self.issues if i.severity == ValidationSeverity.ERROR)

    @property
    def warning_count(self) -> int:
        """Count of warning-level issues."""
        return sum(1 for i in self.issues if i.severity == ValidationSeverity.WARNING)

    @property
    def info_count(self) -> int:
        """Count of info-level issues."""
        return sum(1 for i in self.issues if i.severity == ValidationSeverity.INFO)

    def add_issue(
        self,
        severity: ValidationSeverity,
        code: str,
        message: str,
        location: str | None = None,
        **details: Any,
    ) -> None:
        """Add a validation issue."""
        self.issues.append(
            ValidationIssue(
                severity=severity,
                code=code,
                message=message,
                location=location,
                details=details,
            )
        )
        if severity == ValidationSeverity.ERROR:
            self.is_valid = False

    def to_dict(self) -> dict[str, Any]:
        """Convert to dictionary for JSON serialization."""
        return {
            "is_valid": self.is_valid,
            "error_count": self.error_count,
            "warning_count": self.warning_count,
            "info_count": self.info_count,
            "issues": [i.to_dict() for i in self.issues],
            "schema_version": self.schema_version,
            "file_path": self.file_path,
            "row_count": self.row_count,
            "column_count": self.column_count,
        }


def validate_tasks_csv(
    csv_path: Path,
    column_mapping: dict[str, str] | None = None,
) -> ValidationResult:
    """Validate a DACU tasks CSV file.

    Args:
        csv_path: Path to the CSV file.
        column_mapping: Optional mapping from user columns to schema columns.

    Returns:
        ValidationResult with all issues found.
    """
    result = ValidationResult(
        is_valid=True,
        file_path=str(csv_path),
    )

    # Check file exists
    if not csv_path.exists():
        result.add_issue(
            ValidationSeverity.ERROR,
            "FILE_NOT_FOUND",
            f"File not found: {csv_path}",
        )
        return result

    # Try to read the file
    try:
        with csv_path.open(encoding="utf-8") as f:
            reader = csv.DictReader(f)
            headers = reader.fieldnames or []
            rows = list(reader)
    except csv.Error as e:
        result.add_issue(
            ValidationSeverity.ERROR,
            "CSV_PARSE_ERROR",
            f"Failed to parse CSV: {e}",
        )
        return result
    except OSError as e:
        result.add_issue(
            ValidationSeverity.ERROR,
            "FILE_READ_ERROR",
            f"Failed to read file: {e}",
        )
        return result

    result.row_count = len(rows)
    result.column_count = len(headers)

    # Build reverse mapping for validation
    # user_column -> schema_column
    reverse_mapping = column_mapping or {}
    # schema_column -> user_column
    schema_to_user = {v: k for k, v in reverse_mapping.items()}

    # Check for required columns
    normalized_headers = set()
    for header in headers:
        schema_col = reverse_mapping.get(header, header)
        normalized_headers.add(schema_col)

    # Find missing required columns
    required_set = set(DACU_TASKS_REQUIRED_COLUMNS)
    missing_columns = required_set - normalized_headers

    for col in missing_columns:
        # Try to find user-friendly column name
        user_col = schema_to_user.get(col, col)
        result.add_issue(
            ValidationSeverity.ERROR,
            "MISSING_REQUIRED_COLUMN",
            f"Missing required column: {col}",
            details={"column": col, "user_column": user_col},
        )

    # Check for optional columns that are missing (info level)
    optional_set = set(DACU_TASKS_OPTIONAL_COLUMNS)
    missing_optional = optional_set - normalized_headers
    for col in missing_optional:
        result.add_issue(
            ValidationSeverity.INFO,
            "MISSING_OPTIONAL_COLUMN",
            f"Optional column not present: {col}",
            details={"column": col},
        )

    # Validate row data
    schema = DACU_TASKS_SCHEMA
    for row_idx, row in enumerate(rows, start=2):  # Start at 2 (header is row 1)
        # Normalize row using mapping
        normalized_row = {}
        for key, value in row.items():
            schema_col = reverse_mapping.get(key, key)
            normalized_row[schema_col] = value

        # Check ID is present and non-empty
        task_id = normalized_row.get(schema.id, "").strip()
        if not task_id:
            result.add_issue(
                ValidationSeverity.ERROR,
                "EMPTY_TASK_ID",
                f"Row {row_idx}: Task ID is empty",
                location=f"row:{row_idx}",
            )

        # Check PERT values are valid numbers
        for pert_col, pert_name in [
            (schema.optimistic, "Optimistic"),
            (schema.most_likely, "Most Likely"),
            (schema.pessimistic, "Pessimistic"),
        ]:
            value = normalized_row.get(pert_col, "")
            if value:
                try:
                    num = float(value)
                    if num < 0:
                        result.add_issue(
                            ValidationSeverity.WARNING,
                            "NEGATIVE_PERT_VALUE",
                            f"Row {row_idx}: {pert_name} estimate is negative ({num})",
                            location=f"row:{row_idx}",
                            details={"column": pert_col, "value": num, "task_id": task_id},
                        )
                    if num == 0:
                        result.add_issue(
                            ValidationSeverity.WARNING,
                            "ZERO_PERT_VALUE",
                            f"Row {row_idx}: {pert_name} estimate is zero",
                            location=f"row:{row_idx}",
                            details={"column": pert_col, "task_id": task_id},
                        )
                except ValueError:
                    result.add_issue(
                        ValidationSeverity.ERROR,
                        "INVALID_PERT_VALUE",
                        f"Row {row_idx}: {pert_name} estimate is not a valid number: {value}",
                        location=f"row:{row_idx}",
                        details={"column": pert_col, "value": value, "task_id": task_id},
                    )
            else:
                result.add_issue(
                    ValidationSeverity.ERROR,
                    "MISSING_PERT_VALUE",
                    f"Row {row_idx}: {pert_name} estimate is missing",
                    location=f"row:{row_idx}",
                    details={"column": pert_col, "task_id": task_id},
                )

        # Check PERT constraint: O <= P <= Pe
        try:
            o_val = float(normalized_row.get(schema.optimistic, 0) or 0)
            p_val = float(normalized_row.get(schema.most_likely, 0) or 0)
            pe_val = float(normalized_row.get(schema.pessimistic, 0) or 0)

            if o_val > p_val:
                result.add_issue(
                    ValidationSeverity.WARNING,
                    "PERT_ORDER_VIOLATION",
                    f"Row {row_idx}: Optimistic ({o_val}) > Most Likely ({p_val})",
                    location=f"row:{row_idx}",
                    details={"task_id": task_id, "O": o_val, "P": p_val, "Pe": pe_val},
                )
            if p_val > pe_val:
                result.add_issue(
                    ValidationSeverity.WARNING,
                    "PERT_ORDER_VIOLATION",
                    f"Row {row_idx}: Most Likely ({p_val}) > Pessimistic ({pe_val})",
                    location=f"row:{row_idx}",
                    details={"task_id": task_id, "O": o_val, "P": p_val, "Pe": pe_val},
                )
        except (ValueError, TypeError):
            pass  # Already caught above

        # Validate dependencies format
        deps_value = normalized_row.get(schema.feedforwards, "")
        if deps_value:
            # Check for common format issues
            if ";" in deps_value and "," in deps_value:
                result.add_issue(
                    ValidationSeverity.WARNING,
                    "MIXED_DELIMITERS",
                    f"Row {row_idx}: Dependencies use mixed delimiters (; and ,)",
                    location=f"row:{row_idx}",
                    details={"task_id": task_id, "value": deps_value},
                )

    # Check for duplicate IDs
    seen_ids: dict[str, int] = {}
    for row_idx, row in enumerate(rows, start=2):
        normalized_row = {}
        for key, value in row.items():
            schema_col = reverse_mapping.get(key, key)
            normalized_row[schema_col] = value

        task_id = normalized_row.get(schema.id, "").strip()
        if task_id:
            if task_id in seen_ids:
                result.add_issue(
                    ValidationSeverity.ERROR,
                    "DUPLICATE_TASK_ID",
                    f"Row {row_idx}: Duplicate task ID '{task_id}' (first seen in row {seen_ids[task_id]})",
                    location=f"row:{row_idx}",
                    details={"task_id": task_id, "first_row": seen_ids[task_id]},
                )
            else:
                seen_ids[task_id] = row_idx

    # Check for orphan dependencies (deps that don't exist as task IDs)
    all_task_ids = set(seen_ids.keys())
    for row_idx, row in enumerate(rows, start=2):
        normalized_row = {}
        for key, value in row.items():
            schema_col = reverse_mapping.get(key, key)
            normalized_row[schema_col] = value

        task_id = normalized_row.get(schema.id, "").strip()
        deps_value = normalized_row.get(schema.feedforwards, "")

        if deps_value:
            delimiter = ";" if ";" in deps_value else ","
            deps = [d.strip() for d in deps_value.split(delimiter) if d.strip()]
            for dep in deps:
                if dep not in all_task_ids:
                    result.add_issue(
                        ValidationSeverity.WARNING,
                        "ORPHAN_DEPENDENCY",
                        f"Row {row_idx}: Dependency '{dep}' not found in task list",
                        location=f"row:{row_idx}",
                        details={"task_id": task_id, "dependency": dep},
                    )

    # Log summary
    if result.is_valid:
        logger.info(
            "Validation passed for %s: %d rows, %d warnings",
            csv_path.name,
            result.row_count,
            result.warning_count,
        )
    else:
        logger.warning(
            "Validation failed for %s: %d errors, %d warnings",
            csv_path.name,
            result.error_count,
            result.warning_count,
        )

    return result


def validate_simulation_results_csv(csv_path: Path) -> ValidationResult:
    """Validate a simulation results CSV file.

    Args:
        csv_path: Path to the simulation results CSV.

    Returns:
        ValidationResult with all issues found.
    """
    result = ValidationResult(
        is_valid=True,
        file_path=str(csv_path),
    )

    if not csv_path.exists():
        result.add_issue(
            ValidationSeverity.ERROR,
            "FILE_NOT_FOUND",
            f"File not found: {csv_path}",
        )
        return result

    try:
        with csv_path.open(encoding="utf-8") as f:
            reader = csv.DictReader(f)
            headers = reader.fieldnames or []
            rows = list(reader)
    except (csv.Error, OSError) as e:
        result.add_issue(
            ValidationSeverity.ERROR,
            "CSV_PARSE_ERROR",
            f"Failed to parse CSV: {e}",
        )
        return result

    result.row_count = len(rows)
    result.column_count = len(headers)

    # Check for required columns
    required_cols = {"duration"}
    missing = required_cols - set(headers)
    for col in missing:
        result.add_issue(
            ValidationSeverity.ERROR,
            "MISSING_REQUIRED_COLUMN",
            f"Missing required column: {col}",
            details={"column": col},
        )

    # Validate duration values
    if "duration" in headers:
        for row_idx, row in enumerate(rows, start=2):
            duration = row.get("duration", "")
            if duration:
                try:
                    val = float(duration)
                    if val < 0:
                        result.add_issue(
                            ValidationSeverity.WARNING,
                            "NEGATIVE_DURATION",
                            f"Row {row_idx}: Duration is negative ({val})",
                            location=f"row:{row_idx}",
                        )
                except ValueError:
                    result.add_issue(
                        ValidationSeverity.ERROR,
                        "INVALID_DURATION",
                        f"Row {row_idx}: Duration is not a valid number: {duration}",
                        location=f"row:{row_idx}",
                    )

    # Check for minimum number of simulations
    if result.row_count < 100:
        result.add_issue(
            ValidationSeverity.WARNING,
            "LOW_SIMULATION_COUNT",
            f"Only {result.row_count} simulations found (recommended: 1000+)",
            details={"count": result.row_count},
        )

    return result


@dataclass
class DataQualitySummary:
    """Summary of data quality across all files in an execution."""

    execution_path: str
    files_checked: int = 0
    files_valid: int = 0
    total_errors: int = 0
    total_warnings: int = 0
    file_results: list[ValidationResult] = field(default_factory=list)
    completeness_score: float = 100.0

    def add_result(self, result: ValidationResult) -> None:
        """Add a validation result to the summary."""
        self.file_results.append(result)
        self.files_checked += 1
        if result.is_valid:
            self.files_valid += 1
        self.total_errors += result.error_count
        self.total_warnings += result.warning_count
        self._recalculate_score()

    def _recalculate_score(self) -> None:
        """Recalculate the completeness score."""
        if self.files_checked == 0:
            self.completeness_score = 100.0
        else:
            # Base score on files valid
            valid_ratio = self.files_valid / self.files_checked
            # Penalize for errors and warnings
            error_penalty = min(
                self.total_errors * SCORE_PENALTY_PER_ERROR, SCORE_PENALTY_MAX_ERROR
            )
            warning_penalty = min(
                self.total_warnings * SCORE_PENALTY_PER_WARNING, SCORE_PENALTY_MAX_WARNING
            )
            self.completeness_score = max(0, valid_ratio * 100 - error_penalty - warning_penalty)

    def to_dict(self) -> dict[str, Any]:
        """Convert to dictionary for JSON serialization."""
        return {
            "execution_path": self.execution_path,
            "files_checked": self.files_checked,
            "files_valid": self.files_valid,
            "total_errors": self.total_errors,
            "total_warnings": self.total_warnings,
            "completeness_score": round(self.completeness_score, 1),
            "file_results": [r.to_dict() for r in self.file_results],
        }


def validate_execution_data(
    execution_path: Path,
    column_mapping: dict[str, str] | None = None,
) -> DataQualitySummary:
    """Validate all data files in an execution directory.

    Args:
        execution_path: Path to the execution directory.
        column_mapping: Optional column mapping for CSV files.

    Returns:
        DataQualitySummary with results for all files.
    """
    summary = DataQualitySummary(execution_path=str(execution_path))

    if not execution_path.exists():
        return summary

    # Validate tasks CSV
    tasks_patterns = ["*tasks*.csv", "03_tasks*.csv"]
    for pattern in tasks_patterns:
        for tasks_file in execution_path.glob(pattern):
            result = validate_tasks_csv(tasks_file, column_mapping)
            summary.add_result(result)
            break  # Only validate the first match

    # Validate simulation results
    for sim_file in execution_path.glob("simulation_results_*.csv"):
        result = validate_simulation_results_csv(sim_file)
        summary.add_result(result)

    return summary
