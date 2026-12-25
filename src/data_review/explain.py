from __future__ import annotations

from .models import ReviewResult
from .scoring import level, score


def render(result: ReviewResult) -> str:
    impact_count = sum(len(items) for items in result.impacted_models.values())
    risk = score(result.findings, impact_count)
    models = ", ".join(result.changed_models) or "no models"
    if not result.findings:
        return f"The review found no current findings for {models}; the deterministic risk level is {level(risk)}."
    urgent = max(result.findings, key=lambda item: {"info": 0, "warning": 1, "high": 2, "critical": 3}[item.severity])
    return (f"The deterministic risk level is {level(risk)} for {models}. "
            f"Prioritise {urgent.title.lower()} in {urgent.model}: {urgent.recommendation}")
