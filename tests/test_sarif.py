import json

from data_review.cli import main
from data_review.models import Finding, ReviewResult, Severity
from data_review.registry import RULES
from data_review.report_sarif import render


def _run(finding, prefix=""):
    return json.loads(render(ReviewResult(findings=[finding]), prefix))["runs"][0]


def test_sarif_has_standard_version_and_rule():
    result = ReviewResult(findings=[Finding("DCR-004", Severity.WARNING, "No tests", "orders", "", "")])
    report = json.loads(render(result))
    assert report["version"] == "2.1.0"
    assert report["runs"][0]["results"][0]["ruleId"] == "DCR-004"


def test_results_point_at_the_model_file_relative_to_the_repository():
    run = _run(Finding("DCR-001", Severity.HIGH, "Removed", "orders", "Removed columns: id.", "Deprecate first.", path="models/orders.sql"),
               "analytics/")
    location = run["results"][0]["locations"][0]["physicalLocation"]
    assert location["artifactLocation"]["uri"] == "analytics/models/orders.sql"
    assert location["region"] == {"startLine": 1}


def test_results_reference_full_rule_metadata_by_index():
    run = _run(Finding("DCR-015", Severity.HIGH, "PII", "orders", "Potential PII columns: email.", "Classify."))
    result = run["results"][0]
    rule = run["tool"]["driver"]["rules"][result["ruleIndex"]]
    assert rule["id"] == "DCR-015"
    assert rule["shortDescription"]["text"] == RULES["DCR-015"].title
    assert rule["fullDescription"]["text"] == RULES["DCR-015"].description
    assert rule["helpUri"].endswith("docs/rules.md#dcr-015")
    assert rule["defaultConfiguration"] == {"level": "error"}
    assert "locations" not in result


def test_severity_levels_map_to_sarif_levels():
    levels = {severity: _run(Finding("DCR-005", severity, "Docs", "orders", "", ""))["results"][0]["level"] for severity in Severity}
    assert levels == {Severity.INFO: "note", Severity.WARNING: "warning", Severity.HIGH: "error", Severity.CRITICAL: "error"}


def test_scan_anchors_sarif_results_in_a_project_subdirectory(git_repo, capsys):
    git_repo.write("analytics/models/stg_orders.sql", "select order_id from raw")
    git_repo.write("analytics/models/orders.sql", "select * from {{ ref('stg_orders') }}")
    git_repo.commit("base")
    git_repo.remove("analytics/models/stg_orders.sql")
    git_repo.write("analytics/models/orders.sql", "select * from {{ ref('stg_orders') }} where order_id > 0")
    git_repo.commit("delete staging model")
    assert main(["scan", "--base", "HEAD~1", "--project", str(git_repo.root / "analytics"), "--format", "sarif"]) == 0
    results = json.loads(capsys.readouterr().out)["runs"][0]["results"]
    uris = {item["ruleId"]: item["locations"][0]["physicalLocation"]["artifactLocation"]["uri"] for item in results}
    assert uris == {"DCR-002": "analytics/models/orders.sql", "DCR-006": "analytics/models/orders.sql"}
