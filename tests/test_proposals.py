from data_review.models import Finding, ReviewResult, Severity
from data_review.proposals import generate


def test_migration_finding_generates_non_applied_template():
    result = ReviewResult(findings=[Finding("DCR-013", Severity.HIGH, "Migration", "customers", "removed email", "document it")])
    assert generate(result)[0].path == "migrations/customers.md"
