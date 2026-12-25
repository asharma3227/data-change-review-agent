from data_review.models import Finding, Severity
from data_review.scoring import level, score


def test_explains_high_risk():
    findings = [Finding("DCR-001", Severity.HIGH, "Removed", "model", "evidence", "fix")]
    assert score(findings, 10) == 50
    assert level(score(findings, 10)) == "MEDIUM"
