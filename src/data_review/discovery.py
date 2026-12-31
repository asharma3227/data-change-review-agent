from __future__ import annotations

from pathlib import Path

IGNORED = {"target", "dbt_packages", ".git", "artifacts", ".venv"}


SCHEMA_SUFFIXES = {".yml", ".yaml"}


def is_ignored(relative: Path) -> bool:
    """Whether a project-relative path lies in a build, package or tooling folder."""
    return any(part in IGNORED for part in relative.parts)


def project_files(root: Path) -> list[Path]:
    # Only directories inside the project are ignored; a project that itself
    # lives under e.g. ``target/`` or ``artifacts/`` must still be scanned.
    return sorted(
        path for path in root.rglob("*")
        if path.is_file() and not is_ignored(path.relative_to(root))
        and path.suffix in {".sql", *SCHEMA_SUFFIXES}
    )


def model_files(root: Path) -> list[Path]:
    return [path for path in project_files(root) if path.suffix == ".sql"]
