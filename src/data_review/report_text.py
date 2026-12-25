from __future__ import annotations

from .models import ReviewResult
from .scoring import level, score


def render(result: ReviewResult) -> str:
    risk = score(result.findings, sum(map(len, result.impacted_models.values())))
    lines = ["Data Change Review Agent", f"Risk level: {level(risk)} ({risk}/100)", "", "Changed models:"]
    if result.changed_models:
        lines.extend(f"- {name}" for name in result.changed_models)
    else:
        lines.append("- None")
    lines.append("Findings:")
    if result.findings:
        lines.extend(f"- {f.severity.upper()} {f.rule_id}: {f.title} ({f.model})" for f in result.findings)
    else:
        lines.append("- None")
    return "\n".join(lines) + "\n"
