from __future__ import annotations

from pathlib import Path

IGNORED = {"target", "dbt_packages", ".git", "artifacts", ".venv"}


def project_files(root: Path) -> list[Path]:
    return sorted(
        path for path in root.rglob("*")
        if path.is_file() and not any(part in IGNORED for part in path.parts)
        and path.suffix in {".sql", ".yml", ".yaml"}
    )


def model_files(root: Path) -> list[Path]:
    return [path for path in project_files(root) if path.suffix == ".sql"]
