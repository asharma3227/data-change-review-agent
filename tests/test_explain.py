from data_review.explain import render
from data_review.models import Finding, ReviewResult, Severity


def test_explanation_uses_evidence_based_recommendation():
    result = ReviewResult(changed_models=["orders"], findings=[Finding("DCR-004", Severity.WARNING, "No tests", "orders", "none", "add tests")])
    assert "add tests" in render(result)
