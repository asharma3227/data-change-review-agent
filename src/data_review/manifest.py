"""Exact model lineage from dbt's compiled ``target/manifest.json``."""
from __future__ import annotations

import json
from pathlib import Path

# ref() can point at models, seeds and snapshots; sources, tests and macros are not refs.
_REFERENCEABLE = ("model.", "seed.", "snapshot.")


def load_dependencies(path: Path) -> dict[str, tuple[str, ...]]:
    """Map each model in the manifest to the models, seeds and snapshots it depends on.

    Names are file stems (``original_file_path``), matching how models are
    discovered from SQL files, so versioned models such as
    ``dim_customer_v2.sql`` and refs into packages resolve exactly.
    """
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as error:
        raise ValueError(f"invalid JSON in manifest {path}: {error}") from error
    nodes = data.get("nodes") if isinstance(data, dict) else None
    if not isinstance(nodes, dict):
        raise ValueError(f"manifest {path} has no 'nodes' mapping; is it a dbt manifest.json?")
    result: dict[str, tuple[str, ...]] = {}
    for unique_id, node in nodes.items():
        if not isinstance(node, dict) or node.get("resource_type") != "model":
            continue
        depends_on = node.get("depends_on") or {}
        upstream = [item for item in depends_on.get("nodes", []) if isinstance(item, str) and item.startswith(_REFERENCEABLE)]
        result[_name(nodes, unique_id)] = tuple(sorted({_name(nodes, item) for item in upstream}))
    return result


def _name(nodes: dict, unique_id: str) -> str:
    node = nodes.get(unique_id)
    if isinstance(node, dict):
        file_path = node.get("original_file_path") or node.get("path")
        if isinstance(file_path, str) and file_path:
            return Path(file_path).stem
        if isinstance(node.get("name"), str):
            return node["name"]
    # "model.<package>.<name>" or "model.<package>.<name>.v<version>"
    parts = unique_id.split(".")
    return parts[2] if len(parts) > 2 else unique_id
