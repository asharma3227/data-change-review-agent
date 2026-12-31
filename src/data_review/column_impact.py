from __future__ import annotations

import re
from collections import defaultdict

from .models import Model


def downstream_consumers(models: dict[str, Model], model_name: str, columns: list[str]) -> dict[str, list[str]]:
    """Map each column of ``model_name`` to the downstream models that consume it.

    A model consumes a column when it mentions it (in its SELECT list, a join,
    a filter, ...) or passes it through with ``*``. The trace follows the
    column through renames (``email as contact``) and pass-throughs, so
    indirect consumers further downstream are included.
    """
    children: dict[str, set[str]] = defaultdict(set)
    for model in models.values():
        for dependency in model.dependencies:
            children[dependency].add(model.name)
    return {column: _trace(models, children, model_name, column) for column in columns}


def _trace(models: dict[str, Model], children: dict[str, set[str]], origin: str, column: str) -> list[str]:
    consumers: set[str] = set()
    seen: set[tuple[str, str]] = set()
    frontier = [(origin, column.lower())]
    while frontier:
        upstream, name = frontier.pop()
        for child in sorted(children[upstream]):
            if (child, name) in seen or child == origin:
                continue
            seen.add((child, name))
            model = models[child]
            passes_through = any(item.star for item in model.select_items)
            if name not in model.identifiers and not passes_through:
                continue
            consumers.add(child)
            outputs = {item.name.lower() for item in model.select_items if item.name and name in _words(item.expression)}
            if passes_through:
                outputs.add(name)
            frontier.extend((child, output) for output in sorted(outputs))
    return sorted(consumers)


def _words(expression: str) -> set[str]:
    return {word.lower() for word in re.findall(r"[A-Za-z_]\w*", expression)}
