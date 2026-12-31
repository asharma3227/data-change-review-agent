from data_review.models import Finding, ReviewResult, Severity
from data_review.report_html import render


def test_html_report_has_document_shell():
    assert "<!doctype html>" in render(ReviewResult()).lower()


def test_html_report_renders_column_impact():
    result = ReviewResult(impacted_columns={"customers": {"email": ["orders"]}})
    assert "customers.email</code>: orders" in render(result)


def test_html_report_matches_the_markdown_sections():
    result = ReviewResult(
        changed_models=["customers"],
        impacted_models={"customers": ["orders", "revenue"]},
        impacted_dashboards={"customers": ["Customer 360"]},
        findings=[Finding("DCR-001", Severity.HIGH, "Documented columns removed", "customers",
                          "Removed columns: email.", "Deprecate columns first.")],
    )
    html = render(result)
    for section in ("Changed models", "Findings", "Downstream impact", "Dashboard impact", "Column impact"):
        assert f"<h2>{section}</h2>" in html
    assert "<td>Removed columns: email.</td><td>Deprecate columns first.</td>" in html
    assert "<code>customers</code> → <code>orders</code>, <code>revenue</code>" in html
    assert "href='https://github.com/asharma3227/data-change-review-agent/blob/main/docs/rules.md#dcr-001'" in html
    assert "<tr class='high'>" in html


def test_html_report_escapes_project_content():
    result = ReviewResult(changed_models=["<script>"], findings=[Finding("X-1", Severity.WARNING, "t", "m", "<b>", "r")])
    html = render(result)
    assert "<script>" not in html and "&lt;script&gt;" in html and "&lt;b&gt;" in html
