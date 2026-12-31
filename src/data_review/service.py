from __future__ import annotations

from dataclasses import replace
from pathlib import Path

from .baseline import filter_accepted
from .column_impact import downstream_consumers
from .config import ReviewConfig
from .contracts import required_columns
from .dashboards import load as load_dashboards
from .dashboards import merge as merge_dashboards
from .discovery import SCHEMA_SUFFIXES, model_files, project_files
from .git_diff import file_at, schema_files_at
from .lineage import downstream, impact_edges
from .manifest import load_dependencies
from .migrations import has_note
from .models import Finding, Model, ModelProperties, ReviewResult
from .pii import detect
from .rules import contract_break, contract_type_changes, dashboard_impact, deleted_model_referenced, missing_documentation, missing_migration_note, missing_tests, removed_columns, select_star, unclassified_pii
from .schema_diff import added, removed
from .schema_parser import parse_exposures, parse_properties, parse_properties_text
from .sql_parser import parse_sql_model


def inspect_project(root: Path, changed_models: list[str] | None = None, *, base: str | None = None,
                    config: ReviewConfig | None = None, accepted: set[tuple[str, str]] | None = None,
                    renamed: dict[str, str] | None = None, manifest: Path | None = None) -> ReviewResult:
    """Review ``changed_models`` (all models when None).

    A selected name that no longer exists in the project is treated as a
    deleted model; ``renamed`` maps old names to new ones for its evidence.
    With ``manifest`` (dbt's manifest.json), model dependencies come from
    the manifest; models it does not know keep the ``ref()`` parsed from SQL.
    """
    manifest_dependencies = load_dependencies(manifest) if manifest else {}
    config = config or ReviewConfig()
    accepted = accepted or set()
    schemas: dict[str, ModelProperties] = {}
    base_schemas: dict[str, ModelProperties] = {}
    exposures: dict[str, list[str]] = {}
    for path in project_files(root):
        if path.suffix in SCHEMA_SUFFIXES:
            schemas.update(parse_properties(path))
            exposures = merge_dashboards(exposures, parse_exposures(path))
    if base:
        # Read every property file that existed at the base, including ones
        # since deleted or renamed, so their documented columns are compared.
        for relative in schema_files_at(root, base):
            historical = file_at(root, base, relative)
            if historical:
                base_schemas.update(parse_properties_text(historical))
    models: dict[str, Model] = {}
    paths: dict[str, Path] = {}
    for path in model_files(root):
        model = parse_sql_model(path, root)
        properties = schemas.get(model.name, ModelProperties(model.name))
        dependencies = manifest_dependencies.get(model.name, model.dependencies)
        model = Model(**{**model.__dict__, "columns": properties.columns, "tests": properties.tests, "dependencies": dependencies,
                         "contract_enforced": properties.contract_enforced})
        models[model.name], paths[model.name] = model, path
    selected = changed_models if changed_models is not None else sorted(models)
    result = ReviewResult(changed_models=selected)
    dashboard_map = merge_dashboards(load_dashboards(root / config.dashboard_metadata), exposures)
    for name in selected:
        model = models.get(name)
        start = len(result.findings)
        result.impacted_models[name] = downstream(models, name)
        dashboards = sorted({dashboard for impacted in [name, *result.impacted_models[name]] for dashboard in dashboard_map.get(impacted, [])})
        result.impacted_dashboards[name] = dashboards
        if not model:
            referencing = sorted(other.name for other in models.values() if name in other.dependencies)
            result.findings.extend(deleted_model_referenced(name, referencing, (renamed or {}).get(name)))
            result.findings.extend(dashboard_impact(name, dashboards))
            # The fix belongs in the models that still ref() the deleted one.
            _anchor(result.findings, start, models[referencing[0]].path if referencing else None)
            continue
        result.findings.extend(missing_documentation(model))
        result.findings.extend(missing_tests(model))
        result.findings.extend(select_star(model, paths[name]))
        base_columns = base_schemas[name].columns if name in base_schemas else ()
        removed_names = removed(base_columns, model.columns)
        added_names = added(base_columns, model.columns)
        result.impacted_columns[name] = downstream_consumers(models, name, removed_names)
        if name in base_schemas:
            base_model = Model(name=name, path=model.path, columns=base_columns)
            result.findings.extend(removed_columns(base_model, model))
            result.findings.extend(contract_type_changes(
                name, base_columns, model.columns, base_schemas[name].contract_enforced or model.contract_enforced))
        contracted = required_columns(root, name) | {column.name for column in base_columns if column.required}
        result.findings.extend(contract_break(name, removed_names, contracted))
        result.findings.extend(missing_migration_note(name, removed_names, has_note(root, config.migration_notes_dir, name),
                                                      config.migration_notes_dir))
        result.findings.extend(unclassified_pii(name, detect(added_names)))
        result.findings.extend(dashboard_impact(name, dashboards))
        _anchor(result.findings, start, model.path)
    result.lineage_edges = impact_edges(models, selected)
    result.findings = filter_accepted(result.findings, accepted)
    result.findings = [finding for finding in result.findings if finding.rule_id not in config.disabled_rules]
    return result


def _anchor(findings: list[Finding], start: int, path: str | None) -> None:
    """Attach the file a model's new findings should point at (used by SARIF and JSON)."""
    findings[start:] = [replace(finding, path=finding.path or path) for finding in findings[start:]]
