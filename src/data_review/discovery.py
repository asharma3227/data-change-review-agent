from __future__ import annotations

from pathlib import Path

from .yaml_subset import load

IGNORED = {"target", "dbt_packages", ".git", "artifacts", ".venv"}
SCHEMA_SUFFIXES = {".yml", ".yaml"}
DEFAULT_MODEL_PATHS = ("models",)


def is_ignored(relative: Path) -> bool:
    """Whether a project-relative path lies in a build, package or tooling folder."""
    return any(part in IGNORED for part in relative.parts)


def model_paths(root: Path) -> tuple[str, ...]:
    """Model directories declared by ``model-paths`` in dbt_project.yml (dbt's default: ``models``)."""
    project = root / "dbt_project.yml"
    if not project.is_file():
        return DEFAULT_MODEL_PATHS
    document = load(project.read_text(encoding="utf-8"))
    declared = document.get("model-paths", document.get("source-paths")) if isinstance(document, dict) else None
    if isinstance(declared, str):
        declared = [declared]
    if not isinstance(declared, list):
        return DEFAULT_MODEL_PATHS
    paths = tuple(item.strip().strip("/") for item in declared if isinstance(item, str) and item.strip().strip("/"))
    return paths or DEFAULT_MODEL_PATHS


def project_files(root: Path) -> list[Path]:
    # Only directories inside the project are ignored; a project that itself
    # lives under e.g. ``target/`` or ``artifacts/`` must still be scanned.
    return sorted(
        path for path in root.rglob("*")
        if path.is_file() and not is_ignored(path.relative_to(root))
        and path.suffix in {".sql", *SCHEMA_SUFFIXES}
    )


def model_files(root: Path) -> list[Path]:
    """SQL models under the project's model paths; macros, tests, analyses and snapshots are not models."""
    directories = [Path(path).parts for path in model_paths(root)]
    return [
        path for path in project_files(root)
        if path.suffix == ".sql" and any(path.relative_to(root).parts[:len(parts)] == parts for parts in directories)
    ]
