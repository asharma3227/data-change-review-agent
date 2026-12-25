from __future__ import annotations

from pathlib import Path

from .models import Finding, Model, Severity
from .sql_parser import has_select_star


def missing_documentation(model: Model) -> list[Finding]:
    if model.columns:
        undocumented = [column.name for column in model.columns if not column.description]
        if undocumented:
            return [Finding("DCR-005", Severity.WARNING, "Columns lack documentation", model.name,
                            f"Undocumented columns: {', '.join(undocumented)}.", "Add schema.yml descriptions.")]
    return []


def missing_tests(model: Model) -> list[Finding]:
    if model.columns and not any(column.tests for column in model.columns):
        return [Finding("DCR-004", Severity.WARNING, "Changed model has no tests", model.name,
                        "No dbt tests were found in its documented columns.", "Add not_null, unique, or domain-specific tests.")]
    return []


def select_star(model: Model, path: Path) -> list[Finding]:
    if has_select_star(path):
        return [Finding("DCR-006", Severity.WARNING, "SELECT * detected", model.name,
                        "The model selects every upstream column.", "Select explicit columns to make schema changes safer.")]
    return []


def removed_columns(base: Model, target: Model) -> list[Finding]:
    before = {column.name for column in base.columns}
    after = {column.name for column in target.columns}
    removed = sorted(before - after)
    if not removed:
        return []
    return [Finding("DCR-001", Severity.HIGH, "Documented columns removed", target.name,
                    f"Removed columns: {', '.join(removed)}.", "Deprecate columns first or update downstream consumers.")]
