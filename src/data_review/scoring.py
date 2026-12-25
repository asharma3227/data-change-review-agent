from __future__ import annotations

from .models import Finding, Severity

WEIGHTS = {Severity.INFO: 0, Severity.WARNING: 7, Severity.HIGH: 20, Severity.CRITICAL: 40}


def score(findings: list[Finding], impacted_count: int = 0) -> int:
    return min(100, sum(WEIGHTS[finding.severity] for finding in findings) + min(30, impacted_count * 5))


def level(value: int) -> str:
    if value >= 70:
        return "HIGH"
    if value >= 30:
        return "MEDIUM"
    return "LOW"
