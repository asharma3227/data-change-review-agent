import json
from pathlib import Path

from data_review.dashboards import load, merge
from data_review.service import inspect_project


def test_reverses_dashboard_dependencies(tmp_path):
    path = tmp_path / "dashboards.json"
    path.write_text(json.dumps({"dashboards": [{"name": "Retention", "models": ["mart_retention"]}]}))
    assert load(path) == {"mart_retention": ["Retention"]}


def test_merges_dashboard_sources_without_duplicates():
    assert merge({"orders": ["Sales"]}, {"orders": ["Sales", "Ops"], "customers": ["CRM"]}) == {
        "orders": ["Ops", "Sales"], "customers": ["CRM"],
    }


def test_example_exposure_marks_upstream_models_as_dashboard_dependencies():
    root = Path(__file__).parents[1] / "examples/retail_dbt_project"
    result = inspect_project(root, ["dim_customer"])
    assert result.impacted_dashboards == {"dim_customer": ["Customer Orders"]}
    assert "DCR-014" in {finding.rule_id for finding in result.findings}


def test_exposures_combine_with_dashboard_metadata(tmp_path):
    (tmp_path / "models").mkdir()
    (tmp_path / "models" / "orders.sql").write_text("select 1 as id")
    (tmp_path / "models" / "exposures.yml").write_text("exposures:\n  - name: ops_app\n    type: application\n    depends_on: [ref('orders')]\n")
    (tmp_path / "metadata").mkdir()
    (tmp_path / "metadata" / "dashboards.json").write_text(json.dumps({"dashboards": [{"name": "Sales", "models": ["orders"]}]}))
    assert inspect_project(tmp_path, ["orders"]).impacted_dashboards == {"orders": ["Sales", "ops_app"]}
