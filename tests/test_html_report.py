from data_review.models import ReviewResult
from data_review.report_html import render


def test_html_report_has_document_shell():
    assert "<!doctype html>" in render(ReviewResult()).lower()
