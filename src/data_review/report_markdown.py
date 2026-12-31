from __future__ import annotations

from .lineage import impact_mermaid
from .models import ReviewResult
from .scoring import level, score


def render(result: ReviewResult) -> str:
    impact_count = sum(len(items) for items in result.impacted_models.values())
    risk = score(result.findings, impact_count)
    lines = ["# Data Change Review", "", f"**Risk:** {level(risk)} ({risk}/100)", "", "## Changed models"]
    if result.changed_models:
        lines.extend(f"- `{name}`" for name in result.changed_models)
    else:
        lines.append("- None detected")
    lines.extend(["", "## Findings"])
    if result.findings:
        lines.extend(f"- **{f.severity.upper()} {f.rule_id}: {f.title}** — `{f.model}`. {f.evidence} Recommendation: {f.recommendation}" for f in result.findings)
    else:
        lines.append("- No findings.")
    lines.extend(["", "## Downstream impact"])
    for name, impacted in result.impacted_models.items():
        lines.append(f"- `{name}` → {', '.join(f'`{item}`' for item in impacted) if impacted else 'no local downstream models'}")
    if result.lineage_edges:
        # GitHub and GitLab render this block as a graph in pull request comments.
        lines.extend(["", "```mermaid", impact_mermaid(result.lineage_edges, result.changed_models).rstrip(), "```"])
    if result.impacted_dashboards:
        lines.extend(["", "## Dashboard impact"])
        for name, dashboards in result.impacted_dashboards.items():
            lines.append(f"- `{name}` → {', '.join(f'`{item}`' for item in dashboards) if dashboards else 'no declared dashboards'}")
    impacted_columns = {model: columns for model, columns in result.impacted_columns.items() if any(columns.values())}
    if impacted_columns:
        lines.extend(["", "## Column impact"])
        for model, columns in impacted_columns.items():
            for column, consumers in columns.items():
                if consumers:
                    lines.append(f"- `{model}.{column}` → {', '.join(f'`{consumer}`' for consumer in consumers)}")
    return "\n".join(lines) + "\n"
