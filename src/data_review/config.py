from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class ReviewConfig:
    disabled_rules: frozenset[str] = frozenset()
    migration_notes_dir: str = "migrations"
    dashboard_metadata: str = "metadata/dashboards.json"


def load(path: Path | None) -> ReviewConfig:
    if path is None or not path.exists():
        return ReviewConfig()
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as error:
        raise ValueError(f"invalid JSON in configuration {path}: {error}") from error
    return ReviewConfig(
        disabled_rules=frozenset(data.get("disabled_rules", [])),
        migration_notes_dir=data.get("migration_notes_dir", "migrations"),
        dashboard_metadata=data.get("dashboard_metadata", "metadata/dashboards.json"),
    )
