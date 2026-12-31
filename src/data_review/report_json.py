from __future__ import annotations

import json

from .models import ReviewResult
from .scoring import level, score


def render(result: ReviewResult) -> str:
    impact_count = sum(len(items) for items in result.impacted_models.values())
    risk = score(result.findings, impact_count)
    return json.dumps({
        "risk_score": risk, "risk_level": level(risk), "changed_models": result.changed_models,
        "impacted_models": result.impacted_models,
        "impacted_dashboards": result.impacted_dashboards,
        "impacted_columns": result.impacted_columns,
        "findings": [{"id": finding.rule_id, "severity": finding.severity, "title": finding.title,
                      "model": finding.model, "path": finding.path, "evidence": finding.evidence,
                      "recommendation": finding.recommendation}
                     for finding in result.findings],
    }, indent=2) + "\n"
