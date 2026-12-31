from __future__ import annotations

import re
from pathlib import Path

from .columns import selected_columns
from .models import Model
from .sources import extract

# ref('model'), ref('package', 'model'), and either form with a v=/version= argument.
REF = re.compile(
    r"\bref\s*\(\s*(['\"])([^'\"]+)\1"
    r"(?:\s*,\s*(['\"])([^'\"]+)\3)?"
    r"(?:\s*,\s*(?:v|version)\s*=\s*(['\"]?)[\w.]+\5)?"
    r"\s*\)"
)
MATERIALIZED = re.compile(r"materialized\s*=\s*['\"]([^'\"]+)['\"]")
SELECT_STAR = re.compile(r"\bselect\s+\*", re.IGNORECASE)
_COMMENT_OR_STRING = re.compile(r"\{#.*?#\}|/\*.*?\*/|--[^\n]*|'(?:[^']|'')*'|\"[^\"]*\"", re.DOTALL)


def strip_comments(sql: str) -> str:
    """Remove ``--``, ``/* */`` and Jinja ``{# #}`` comments, leaving string literals intact."""
    def replace(match: re.Match[str]) -> str:
        text = match.group(0)
        if text[0] in "'\"":
            return text
        # Keep line breaks so line-oriented parsing is unaffected.
        return "\n" * text.count("\n") or " "
    return _COMMENT_OR_STRING.sub(replace, sql)


def dependencies(sql: str) -> tuple[str, ...]:
    """Model names referenced with ``ref()``; for ``ref('package', 'model')`` the model name."""
    return tuple(sorted({match.group(4) or match.group(2) for match in REF.finditer(strip_comments(sql))}))


def parse_sql_model(path: Path, root: Path) -> Model:
    sql = strip_comments(path.read_text(encoding="utf-8"))
    return Model(
        name=path.stem,
        path=str(path.relative_to(root)),
        dependencies=dependencies(sql),
        sources=extract(sql),
        selected_columns=selected_columns(sql),
        materialized=_first(MATERIALIZED, sql),
    )


def has_select_star(path: Path) -> bool:
    return bool(SELECT_STAR.search(strip_comments(path.read_text(encoding="utf-8"))))


def _first(pattern: re.Pattern[str], text: str) -> str | None:
    match = pattern.search(text)
    return match.group(1) if match else None
