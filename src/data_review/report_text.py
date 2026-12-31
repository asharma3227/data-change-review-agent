from __future__ import annotations

from .models import ReviewResult
from .scoring import level, score


def render(result: ReviewResult) -> str:
    """A compact plain-text summary for terminals and CI logs."""
    risk = score(result.findings, sum(map(len, result.impacted_models.values())))
    lines = ["Data Change Review Agent", f"Risk level: {level(risk)} ({risk}/100)", "", "Changed models:"]
    if result.changed_models:
        lines.extend(f"- {name}" for name in result.changed_models)
    else:
        lines.append("- None")
    lines.extend(["", "Findings:"])
    if result.findings:
        for f in result.findings:
            lines.append(f"- {f.severity.upper()} {f.rule_id}: {f.title} ({f.model})")
            lines.append(f"  {f.evidence}")
    else:
        lines.append("- None")
    impacted = {name: models for name, models in result.impacted_models.items() if models}
    if impacted:
        lines.extend(["", "Downstream impact:"])
        lines.extend(f"- {name} -> {', '.join(models)}" for name, models in impacted.items())
    return "\n".join(lines) + "\n"
