from data_review.models import Finding, ReviewResult, Severity
from data_review.proposals import generate, render_markdown
from data_review.rules import missing_migration_note


def test_migration_finding_generates_non_applied_template():
    result = ReviewResult(findings=[Finding("DCR-013", Severity.HIGH, "Migration", "customers", "removed email", "document it")])
    assert generate(result)[0].path == "migrations/customers.md"


def test_proposals_use_the_configured_migration_notes_directory():
    result = ReviewResult(findings=[Finding("DCR-013", Severity.HIGH, "Migration", "customers", "removed email", "document it")])
    assert generate(result, "docs/migrations/")[0].path == "docs/migrations/customers.md"
    assert "## `docs/migrations/customers.md`" in render_markdown(result, "docs/migrations")


def test_migration_rule_recommends_the_configured_path():
    finding = missing_migration_note("customers", ["email"], False, "docs/migrations")[0]
    assert finding.recommendation == "Add docs/migrations/customers.md with rollout and rollback steps."
    assert missing_migration_note("customers", ["email"], True) == []
