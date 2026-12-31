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


def impact_edges(models: dict[str, Model], changed: list[str]) -> list[tuple[str, str]]:
    """Dependency edges among the changed models and everything downstream of them."""
    nodes = set(changed)
    for name in changed:
        nodes.update(downstream(models, name))
    return sorted({(dependency, model.name) for model in models.values() if model.name in nodes
                   for dependency in model.dependencies if dependency in nodes})


def impact_mermaid(edges: list[tuple[str, str]], changed: list[str]) -> str:
    """A Mermaid flowchart of ``edges`` with the changed models highlighted."""
    names = sorted({name for edge in edges for name in edge} | set(changed))
    ids = {name: f"n{index}" for index, name in enumerate(names, start=1)}
    lines = ["graph LR"]
    lines.extend(f'    {ids[name]}["{name.replace(chr(34), "#quot;")}"]' for name in names)
    lines.extend(f"    {ids[upstream]} --> {ids[downstream_name]}" for upstream, downstream_name in edges)
    highlighted = [ids[name] for name in names if name in set(changed)]
    if highlighted:
        lines.append("    classDef changed fill:#fff3bf,stroke:#e8590c,stroke-width:2px")
        lines.append(f"    class {','.join(highlighted)} changed")
    return "\n".join(lines) + "\n"
