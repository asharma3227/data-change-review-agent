from __future__ import annotations

from collections import defaultdict, deque

from .models import Model


def downstream(models: dict[str, Model], model_name: str) -> list[str]:
    reverse: dict[str, set[str]] = defaultdict(set)
    for model in models.values():
        for dependency in model.dependencies:
            reverse[dependency].add(model.name)
    visited: set[str] = set()
    queue = deque(sorted(reverse[model_name]))
    while queue:
        current = queue.popleft()
        if current not in visited:
            visited.add(current)
            queue.extend(sorted(reverse[current] - visited))
    return sorted(visited)


def mermaid(models: dict[str, Model]) -> str:
    edges = [f"    {dependency} --> {model.name}" for model in models.values() for dependency in model.dependencies]
    return "graph LR\n" + "\n".join(sorted(edges)) + "\n"
