import json

from data_review.models import Finding, ReviewResult, Severity
from data_review.report_sarif import render


def test_sarif_has_standard_version_and_rule():
    result = ReviewResult(findings=[Finding("DCR-004", Severity.WARNING, "No tests", "orders", "", "")])
    report = json.loads(render(result))
    assert report["version"] == "2.1.0"
    assert report["runs"][0]["results"][0]["ruleId"] == "DCR-004"
