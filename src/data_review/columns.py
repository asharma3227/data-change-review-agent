"""Best-effort reading of SELECT lists from dbt model SQL (no SQL dialect parser)."""
from __future__ import annotations

import re

from .models import SelectItem

_TOKEN = re.compile(r"'(?:[^']|'')*'|\"[^\"]*\"|`[^`]*`|\{\{.*?\}\}|\{%.*?%\}|\w+|\s+|.", re.DOTALL)
_SELECT_END = {"from", "union", "intersect", "where", "group", "order", "limit", "having", "qualify", "window"}
_FROM_END = _SELECT_END - {"from"} | {"join", "inner", "left", "right", "full", "cross", "natural", "on", "using", "lateral"}
_STAR = re.compile(r"(?:(?:\w+|\"[^\"]+\"|`[^`]+`)\.)*\*(?:\s.*)?", re.DOTALL)
_EXPLICIT_ALIAS = re.compile(r"(.*\S)\s+as\s+(\w+|\"[^\"]+\"|`[^`]+`)", re.IGNORECASE | re.DOTALL)
_IMPLICIT_ALIAS = re.compile(r"(.*[\w)\"`\]'])\s+([A-Za-z_]\w*)", re.DOTALL)
_IDENTIFIER = re.compile(r"(?:(?:\w+|\"[^\"]+\"|`[^`]+`)\.)*(\w+|\"[^\"]+\"|`[^`]+`)")
_NOT_ALIASES = {
    "end", "null", "true", "false", "asc", "desc", "and", "or", "not", "is", "in", "like", "then", "else",
    "day", "days", "hour", "hours", "minute", "minutes", "second", "seconds", "week", "weeks", "month", "months",
    "year", "years", "quarter",
}
_MAX_CTE_DEPTH = 10


def select_items(sql: str) -> tuple[SelectItem, ...]:
    """Items of the model's final SELECT.

    The final SELECT is the first one outside parentheses, so CTE bodies are
    skipped; ``select * from <cte>`` is resolved to that CTE's SELECT list.
    """
    tokens = _tokens(sql)
    ctes = _ctes(tokens)
    statement = _first_top_level_select(tokens)
    if statement is None:
        return ()
    return _resolve(tokens, statement, ctes, 0)


def selected_columns(sql: str) -> tuple[str, ...]:
    """Explicit output column names of the final SELECT; empty when it uses ``*``."""
    items = select_items(sql)
    if any(item.star for item in items):
        return ()
    return tuple(item.name for item in items if item.name)


def identifiers(sql: str) -> frozenset[str]:
    """Lower-cased identifiers used anywhere in ``sql``, ignoring string literals and Jinja blocks."""
    words = set()
    for text, _ in _tokens(sql):
        if text[:1] in {'"', "`"}:
            words.add(text[1:-1].lower())
        elif re.fullmatch(r"[A-Za-z_]\w*", text):
            words.add(text.lower())
    return frozenset(words)


def has_star(sql: str) -> bool:
    """Whether any SELECT in ``sql`` (including CTEs and subqueries) selects ``*`` or ``alias.*``."""
    tokens = _tokens(sql)
    return any(item.star for start in _selects(tokens) if not _in_exists(tokens, start) for item in _items(tokens, start))


def _in_exists(tokens: list[tuple[str, int]], select: int) -> bool:
    """``exists (select * ...)`` only tests for rows, so its ``*`` is harmless."""
    previous = [text.lower() for text, _ in tokens[max(0, select - 4):select] if not text.isspace()]
    return previous[-2:] == ["exists", "("]


# -- tokenising ---------------------------------------------------------
def _tokens(sql: str) -> list[tuple[str, int]]:
    """Tokens paired with their parenthesis depth."""
    result: list[tuple[str, int]] = []
    depth = 0
    for match in _TOKEN.finditer(sql):
        text = match.group(0)
        if text == ")":
            depth = max(0, depth - 1)
        result.append((text, depth))
        if text == "(":
            depth += 1
    return result


def _word(tokens: list[tuple[str, int]], index: int) -> str:
    return tokens[index][0].lower()


def _selects(tokens: list[tuple[str, int]]) -> list[int]:
    return [index for index, (text, _) in enumerate(tokens) if text.lower() == "select"]


def _first_top_level_select(tokens: list[tuple[str, int]]) -> int | None:
    selects = _selects(tokens)
    top_level = [index for index in selects if tokens[index][1] == 0]
    return (top_level or selects or [None])[0]


def _clause_end(tokens: list[tuple[str, int]], start: int, stop_words: set[str]) -> int:
    depth = tokens[start][1]
    for index in range(start + 1, len(tokens)):
        text, current = tokens[index]
        if current < depth or text == ";" or (current == depth and text.lower() in stop_words):
            return index
    return len(tokens)


# -- select lists -------------------------------------------------------
def _items(tokens: list[tuple[str, int]], select: int) -> list[SelectItem]:
    depth = tokens[select][1]
    end = _clause_end(tokens, select, _SELECT_END)
    index = select + 1
    index = _skip_space(tokens, index, end)
    if index < end and _word(tokens, index) in {"distinct", "all"}:
        index = _skip_space(tokens, index + 1, end)
        if index < end and _word(tokens, index) == "on":
            index = _skip_group(tokens, _skip_space(tokens, index + 1, end), end)
    elif index < end and _word(tokens, index) == "top":
        index = _skip_space(tokens, _skip_space(tokens, index + 1, end) + 1, end)
    parts: list[str] = []
    current: list[str] = []
    for text, current_depth in tokens[index:end]:
        if text == "," and current_depth == depth:
            parts.append("".join(current))
            current = []
        else:
            current.append(text)
    parts.append("".join(current))
    return [_item(part.strip()) for part in parts if part.strip()]


def _skip_space(tokens: list[tuple[str, int]], index: int, end: int) -> int:
    while index < end and tokens[index][0].isspace():
        index += 1
    return index


def _skip_group(tokens: list[tuple[str, int]], index: int, end: int) -> int:
    if index >= end or tokens[index][0] != "(":
        return index
    depth = tokens[index][1]
    index += 1
    while index < end and not (tokens[index][0] == ")" and tokens[index][1] == depth):
        index += 1
    return _skip_space(tokens, index + 1, end)


def _item(text: str) -> SelectItem:
    if _STAR.fullmatch(text):
        return SelectItem(None, text, star=True)
    alias = _EXPLICIT_ALIAS.fullmatch(text)
    if alias:
        return SelectItem(_unquote(alias.group(2)), alias.group(1).strip())
    implicit = _IMPLICIT_ALIAS.fullmatch(text)
    if implicit and implicit.group(2).lower() not in _NOT_ALIASES and not _IDENTIFIER.fullmatch(text):
        return SelectItem(implicit.group(2), implicit.group(1).strip())
    identifier = _IDENTIFIER.fullmatch(text)
    return SelectItem(_unquote(identifier.group(1)) if identifier else None, text)


def _unquote(name: str) -> str:
    return name[1:-1] if name[:1] in {'"', "`"} else name


# -- common table expressions --------------------------------------------
def _ctes(tokens: list[tuple[str, int]]) -> dict[str, int]:
    """Map each top-level CTE name to the index of its body's SELECT."""
    ctes: dict[str, int] = {}
    for index, (text, depth) in enumerate(tokens):
        if depth or text != "(":
            continue
        previous = [token for token, _ in tokens[max(0, index - 4):index] if not token.isspace()]
        if len(previous) >= 2 and previous[-1].lower() == "as" and re.fullmatch(r"\w+", previous[-2]):
            for position in range(index + 1, len(tokens)):
                text, current = tokens[position]
                if current == 0:
                    break
                if current == 1 and text.lower() == "select":
                    ctes[previous[-2].lower()] = position
                    break
    return ctes


def _resolve(tokens: list[tuple[str, int]], select: int, ctes: dict[str, int], depth: int) -> tuple[SelectItem, ...]:
    items = _items(tokens, select)
    if depth < _MAX_CTE_DEPTH and len(items) == 1 and re.fullmatch(r"(?:\w+\.)?\*", items[0].expression):
        source = _single_from(tokens, select)
        if source in ctes and ctes[source] != select:
            return _resolve(tokens, ctes[source], ctes, depth + 1)
    return tuple(items)


def _single_from(tokens: list[tuple[str, int]], select: int) -> str | None:
    """The relation name when a SELECT reads from exactly one plain identifier."""
    start = _clause_end(tokens, select, {"from"})
    if start >= len(tokens) or _word(tokens, start) != "from":
        return None
    end = _clause_end(tokens, start, _FROM_END | {","})
    words = [text for text, _ in tokens[start + 1:end] if not text.isspace()]
    if len(words) == 1 and re.fullmatch(r"\w+", words[0]):
        return words[0].lower()
    if len(words) == 2 and all(re.fullmatch(r"\w+", word) for word in words):
        return words[0].lower()
    if len(words) == 3 and words[1].lower() == "as":
        return words[0].lower()
    return None
