from __future__ import annotations

import re
from pathlib import Path

from .columns import selected_columns
from .models import Model
from .sources import extract

REF = re.compile(r"\bref\s*\(\s*['\"]([^'\"]+)['\"]\s*\)")
MATERIALIZED = re.compile(r"materialized\s*=\s*['\"]([^'\"]+)['\"]")
SELECT_STAR = re.compile(r"\bselect\s+\*", re.IGNORECASE)


def parse_sql_model(path: Path, root: Path) -> Model:
    sql = path.read_text(encoding="utf-8")
    return Model(
        name=path.stem,
        path=str(path.relative_to(root)),
        dependencies=tuple(sorted(set(REF.findall(sql)))),
        sources=extract(sql),
        selected_columns=selected_columns(sql),
        materialized=_first(MATERIALIZED, sql),
    )


def has_select_star(path: Path) -> bool:
    return bool(SELECT_STAR.search(path.read_text(encoding="utf-8")))


def _first(pattern: re.Pattern[str], text: str) -> str | None:
    match = pattern.search(text)
    return match.group(1) if match else None
