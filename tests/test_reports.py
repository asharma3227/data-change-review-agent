from data_review.models import Finding, ReviewResult, Severity
from data_review.report_json import render as render_json
from data_review.report_markdown import render as render_markdown


def test_reports_contain_finding_details():
    result = ReviewResult(findings=[Finding("DCR-004", Severity.WARNING, "No tests", "orders", "none", "add tests")])
    assert '"risk_level"' in render_json(result)
    assert "DCR-004" in render_markdown(result)
