from data_review.models import Finding, Severity
from data_review.policy import exceeds


def test_detects_threshold_breach():
    finding = Finding("DCR-011", Severity.CRITICAL, "Contract", "model", "", "")
    assert exceeds([finding], "high")
    assert not exceeds([], "warning")
