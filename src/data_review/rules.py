from __future__ import annotations

from pathlib import Path

from .models import Column, Finding, Model
from .registry import rule
from .sql_parser import has_select_star


def _finding(rule_id: str, model: str, evidence: str, recommendation: str) -> Finding:
    definition = rule(rule_id)
    return Finding(rule_id, definition.severity, definition.title, model, evidence, recommendation)


def missing_documentation(model: Model) -> list[Finding]:
    if model.columns:
        undocumented = [column.name for column in model.columns if not column.description]
        if undocumented:
            return [_finding("DCR-005", model.name, f"Undocumented columns: {', '.join(undocumented)}.",
                             "Add schema.yml descriptions.")]
    return []


def missing_tests(model: Model) -> list[Finding]:
    if model.columns and not model.tests and not any(column.tests for column in model.columns):
        return [_finding("DCR-004", model.name, "No dbt tests were found on the model or its documented columns.",
                         "Add not_null, unique, or domain-specific tests.")]
    return []


def select_star(model: Model, path: Path) -> list[Finding]:
    if has_select_star(path):
        return [_finding("DCR-006", model.name, "The model selects every upstream column.",
                         "Select explicit columns to make schema changes safer.")]
    return []


def removed_columns(base: Model, target: Model) -> list[Finding]:
    before = {column.name for column in base.columns}
    after = {column.name for column in target.columns}
    removed = sorted(before - after)
    if not removed:
        return []
    return [_finding("DCR-001", target.name, f"Removed columns: {', '.join(removed)}.",
                     "Deprecate columns first or update downstream consumers.")]


def deleted_model_referenced(model: str, referencing: list[str], renamed_to: str | None = None) -> list[Finding]:
    if not referencing:
        return []
    change = f"renamed to {renamed_to}" if renamed_to else "deleted"
    return [_finding("DCR-002", model, f"The model was {change}, but ref('{model}') remains in: {', '.join(referencing)}.",
                     "Update the downstream ref() calls in the same change, or keep a deprecated model until consumers migrate.")]


def contract_break(model: str, removed: list[str], required: set[str]) -> list[Finding]:
    broken = sorted(set(removed) & required)
    if not broken:
        return []
    return [_finding("DCR-011", model, f"Required columns removed: {', '.join(broken)}.",
                     "Version the contract and complete a consumer migration.")]


def contract_type_changes(model: str, before: tuple[Column, ...], after: tuple[Column, ...], enforced: bool) -> list[Finding]:
    """Columns of an enforced dbt contract whose declared ``data_type`` changed."""
    if not enforced:
        return []
    previous = {column.name: column.data_type for column in before}
    changes = [
        f"{column.name} {previous[column.name] or '(none)'} -> {column.data_type or '(none)'}"
        for column in after
        if column.name in previous and _normalise_type(previous[column.name]) != _normalise_type(column.data_type)
    ]
    if not changes:
        return []
    return [_finding("DCR-012", model, f"Contracted column types changed: {', '.join(changes)}.",
                     "Keep the old type, or publish a new model version and migrate consumers before removing the old one.")]


def _normalise_type(data_type: str | None) -> str | None:
    return "".join(data_type.lower().split()) if data_type else None


def missing_migration_note(model: str, removed: list[str], has_note: bool, directory: str = "migrations") -> list[Finding]:
    if not removed or has_note:
        return []
    return [_finding("DCR-013", model, f"Removed columns: {', '.join(removed)}.",
                     f"Add {directory.strip('/') or '.'}/{model}.md with rollout and rollback steps.")]


def dashboard_impact(model: str, dashboards: list[str]) -> list[Finding]:
    if not dashboards:
        return []
    return [_finding("DCR-014", model, f"Affected dashboards: {', '.join(dashboards)}.",
                     "Validate dashboard queries before release.")]


def unclassified_pii(model: str, columns: list[str]) -> list[Finding]:
    if not columns:
        return []
    return [_finding("DCR-015", model, f"Potential PII columns: {', '.join(columns)}.",
                     "Classify the fields and document handling requirements.")]
