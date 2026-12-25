from __future__ import annotations

from .models import Finding, Severity

ORDER = {Severity.INFO: 0, Severity.WARNING: 1, Severity.HIGH: 2, Severity.CRITICAL: 3}


def exceeds(findings: list[Finding], threshold: str | None) -> bool:
    if threshold is None:
        return False
    minimum = Severity(threshold)
    return any(ORDER[finding.severity] >= ORDER[minimum] for finding in findings)
