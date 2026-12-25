from __future__ import annotations

from pathlib import Path


def has_note(root: Path, directory: str, model: str) -> bool:
    return (root / directory / f"{model}.md").is_file()
