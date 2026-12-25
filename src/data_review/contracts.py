from __future__ import annotations

import json
from pathlib import Path


def required_columns(root: Path, model: str) -> set[str]:
    path = root / "data_contracts" / f"{model}.json"
    if not path.exists():
        return set()
    return set(json.loads(path.read_text(encoding="utf-8")).get("required_columns", []))
