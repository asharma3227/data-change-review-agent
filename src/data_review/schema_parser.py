from __future__ import annotations

import re
from pathlib import Path

from .models import Column

MODEL = re.compile(r"^ {2}-\s+name:\s*([^#\s]+)", re.MULTILINE)
COLUMN = re.compile(r"^ {6}-\s+name:\s*([^#\s]+)(.*?)(?=^ {6}-\s+name:|\Z)", re.MULTILINE | re.DOTALL)
DESCRIPTION = re.compile(r"^\s+description:\s*[\"']?([^\n\"']+)", re.MULTILINE)
TEST = re.compile(r"\b(unique|not_null|accepted_values|relationships)\b")


def parse_schema(path: Path) -> dict[str, tuple[Column, ...]]:
    """Parse the small portable YAML subset needed by the MVP without a runtime dependency."""
    return parse_schema_text(path.read_text(encoding="utf-8"))


def parse_schema_text(text: str) -> dict[str, tuple[Column, ...]]:
    result: dict[str, tuple[Column, ...]] = {}
    starts = list(MODEL.finditer(text))
    for index, match in enumerate(starts):
        section = text[match.end(): starts[index + 1].start() if index + 1 < len(starts) else len(text)]
        columns = tuple(
            Column(name=item.group(1), description=_description(item.group(2)), tests=tuple(TEST.findall(item.group(2))))
            for item in COLUMN.finditer(section)
        )
        result[match.group(1)] = columns
    return result


def _description(text: str) -> str | None:
    match = DESCRIPTION.search(text)
    return match.group(1).strip() if match else None
