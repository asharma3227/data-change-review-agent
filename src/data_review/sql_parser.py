from __future__ import annotations

import re
from pathlib import Path

from .columns import has_star, identifiers, select_items, selected_columns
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
    return model_from_sql(path.stem, path.relative_to(root).as_posix(), path.read_text(encoding="utf-8"))


def model_from_sql(name: str, path: str, sql: str) -> Model:
    sql = strip_comments(sql)
    return Model(
        name=name,
        path=path,
        dependencies=dependencies(sql),
        sources=extract(sql),
        selected_columns=selected_columns(sql),
        materialized=_first(MATERIALIZED, sql),
        select_items=select_items(sql),
        identifiers=identifiers(sql),
    )


def has_select_star(path: Path) -> bool:
    return has_star(strip_comments(path.read_text(encoding="utf-8")))


def _first(pattern: re.Pattern[str], text: str) -> str | None:
    match = pattern.search(text)
    return match.group(1) if match else None
