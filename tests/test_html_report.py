from data_review.models import ReviewResult
from data_review.report_html import render


def test_html_report_has_document_shell():
    assert "<!doctype html>" in render(ReviewResult()).lower()


def test_html_report_renders_column_impact():
    result = ReviewResult(impacted_columns={"customers": {"email": ["orders"]}})
    assert "customers.email" in render(result)
