from __future__ import annotations

import json

from .models import ReviewResult


def render(result: ReviewResult) -> str:
    rules = {finding.rule_id: {"id": finding.rule_id, "name": finding.title} for finding in result.findings}
    results = [{
        "ruleId": finding.rule_id,
        "level": "error" if finding.severity in {"high", "critical"} else "warning",
        "message": {"text": f"{finding.title}: {finding.evidence}"},
        "locations": [{"physicalLocation": {"artifactLocation": {"uri": finding.model}}}],
    } for finding in result.findings]
    return json.dumps({"version": "2.1.0", "$schema": "https://json.schemastore.org/sarif-2.1.0.json",
                       "runs": [{"tool": {"driver": {"name": "Data Change Review Agent", "rules": list(rules.values())}}, "results": results}]}, indent=2) + "\n"
