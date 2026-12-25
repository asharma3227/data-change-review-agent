from __future__ import annotations

from pathlib import Path

from .discovery import model_files, project_files
from .lineage import downstream
from .models import Model, ReviewResult
from .rules import missing_documentation, missing_tests, select_star
from .schema_parser import parse_schema
from .sql_parser import parse_sql_model


def inspect_project(root: Path, changed_models: list[str] | None = None) -> ReviewResult:
    schemas: dict[str, tuple] = {}
    for path in project_files(root):
        if path.suffix in {".yml", ".yaml"}:
            schemas.update(parse_schema(path))
    models: dict[str, Model] = {}
    paths: dict[str, Path] = {}
    for path in model_files(root):
        model = parse_sql_model(path, root)
        model = Model(**{**model.__dict__, "columns": schemas.get(model.name, ())})
        models[model.name], paths[model.name] = model, path
    selected = changed_models if changed_models is not None else sorted(models)
    result = ReviewResult(changed_models=selected)
    for name in selected:
        model = models.get(name)
        if not model:
            continue
        result.findings.extend(missing_documentation(model))
        result.findings.extend(missing_tests(model))
        result.findings.extend(select_star(model, paths[name]))
        result.impacted_models[name] = downstream(models, name)
    return result
