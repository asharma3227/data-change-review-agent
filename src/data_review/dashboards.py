from __future__ import annotations

import json
from pathlib import Path


def load(path: Path) -> dict[str, list[str]]:
    """Return model -> dashboard names from a small, portable JSON mapping."""
    if not path.exists():
        return {}
    reverse: dict[str, list[str]] = {}
    for dashboard in json.loads(path.read_text(encoding="utf-8")).get("dashboards", []):
        for model in dashboard.get("models", []):
            reverse.setdefault(model, []).append(dashboard["name"])
    return {model: sorted(names) for model, names in reverse.items()}


def merge(*mappings: dict[str, list[str]]) -> dict[str, list[str]]:
    """Combine model -> dashboard mappings from several sources (JSON metadata, dbt exposures)."""
    combined: dict[str, set[str]] = {}
    for mapping in mappings:
        for model, names in mapping.items():
            combined.setdefault(model, set()).update(names)
    return {model: sorted(names) for model, names in combined.items()}
