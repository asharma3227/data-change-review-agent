from data_review.models import Finding, ReviewResult, Severity
from data_review.report_json import render as render_json
from data_review.report_markdown import render as render_markdown


def test_reports_contain_finding_details():
    result = ReviewResult(findings=[Finding("DCR-004", Severity.WARNING, "No tests", "orders", "none", "add tests")])
    assert '"risk_level"' in render_json(result)
    assert "DCR-004" in render_markdown(result)


def test_markdown_report_draws_the_impact_graph_only_when_there_is_lineage():
    result = ReviewResult(changed_models=["customers"], impacted_models={"customers": ["orders"]},
                          lineage_edges=[("customers", "orders")])
    markdown = render_markdown(result)
    assert "```mermaid\ngraph LR\n" in markdown
    assert "    n1 --> n2\n" in markdown and "    class n1 changed\n```" in markdown
    assert "```mermaid" not in render_markdown(ReviewResult(changed_models=["customers"], impacted_models={"customers": []}))
