import json

from data_review.dashboards import load


def test_reverses_dashboard_dependencies(tmp_path):
    path = tmp_path / "dashboards.json"
    path.write_text(json.dumps({"dashboards": [{"name": "Retention", "models": ["mart_retention"]}]}))
    assert load(path) == {"mart_retention": ["Retention"]}
