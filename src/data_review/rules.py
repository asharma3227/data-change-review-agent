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
    if model.columns and not model.tests and not any(column.tests for column in model.columns):
        return [Finding("DCR-004", Severity.WARNING, "Changed model has no tests", model.name,
                        "No dbt tests were found on the model or its documented columns.", "Add not_null, unique, or domain-specific tests.")]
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


def deleted_model_referenced(model: str, referencing: list[str], renamed_to: str | None = None) -> list[Finding]:
    if not referencing:
        return []
    change = f"renamed to {renamed_to}" if renamed_to else "deleted"
    return [Finding("DCR-002", Severity.CRITICAL, "Deleted model is still referenced", model,
                    f"The model was {change}, but ref('{model}') remains in: {', '.join(referencing)}.",
                    "Update the downstream ref() calls in the same change, or keep a deprecated model until consumers migrate.")]


def contract_break(model: str, removed: list[str], required: set[str]) -> list[Finding]:
    broken = sorted(set(removed) & required)
    if not broken:
        return []
    return [Finding("DCR-011", Severity.CRITICAL, "Required contract column removed", model,
                    f"Required columns removed: {', '.join(broken)}.", "Version the contract and complete a consumer migration.")]


def missing_migration_note(model: str, removed: list[str], has_note: bool, directory: str = "migrations") -> list[Finding]:
    if not removed or has_note:
        return []
    return [Finding("DCR-013", Severity.HIGH, "Breaking schema change lacks migration note", model,
                    f"Removed columns: {', '.join(removed)}.", f"Add {directory.strip('/') or '.'}/{model}.md with rollout and rollback steps.")]


def dashboard_impact(model: str, dashboards: list[str]) -> list[Finding]:
    if not dashboards:
        return []
    return [Finding("DCR-014", Severity.WARNING, "Dashboard dependencies affected", model,
                    f"Affected dashboards: {', '.join(dashboards)}.", "Validate dashboard queries before release.")]


def unclassified_pii(model: str, columns: list[str]) -> list[Finding]:
    if not columns:
        return []
    return [Finding("DCR-015", Severity.HIGH, "Potential PII columns added", model,
                    f"Potential PII columns: {', '.join(columns)}.", "Classify the fields and document handling requirements.")]
