from data_review.baseline import filter_accepted
from data_review.models import Finding, Severity


def test_filters_only_accepted_finding():
    finding = Finding("DCR-004", Severity.WARNING, "No tests", "orders", "", "")
    assert filter_accepted([finding], {("DCR-004", "orders")}) == []
