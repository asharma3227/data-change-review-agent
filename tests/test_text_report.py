from data_review.models import Finding, ReviewResult, Severity
from data_review.report_text import render


def test_text_report_lists_findings_with_evidence_and_impact():
    result = ReviewResult(
        changed_models=["customers"],
        impacted_models={"customers": ["orders"]},
        findings=[Finding("DCR-001", Severity.HIGH, "Documented columns removed", "customers", "Removed columns: email.", "Deprecate.")],
    )
    assert render(result) == (
        "Data Change Review Agent\nRisk level: LOW (25/100)\n\nChanged models:\n- customers\n\n"
        "Findings:\n- HIGH DCR-001: Documented columns removed (customers)\n  Removed columns: email.\n\n"
        "Downstream impact:\n- customers -> orders\n"
    )


def test_text_report_for_an_empty_review():
    assert render(ReviewResult()).endswith("Changed models:\n- None\n\nFindings:\n- None\n")
