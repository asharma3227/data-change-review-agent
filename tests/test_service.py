from data_review.service import inspect_project


def test_model_level_data_tests_satisfy_dcr_004(tmp_path):
    (tmp_path / "models").mkdir()
    (tmp_path / "models" / "orders.sql").write_text("select order_id from raw")
    (tmp_path / "models" / "schema.yml").write_text(
        "models:\n  - name: orders\n    data_tests:\n      - dbt_utils.expression_is_true:\n          expression: \"order_id > 0\"\n"
        "    columns:\n      - name: order_id\n        description: Identifier\n"
    )
    assert "DCR-004" not in {finding.rule_id for finding in inspect_project(tmp_path).findings}


def _project(tmp_path, files):
    for relative, text in files.items():
        path = tmp_path / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)
    return tmp_path


def test_deleted_model_still_referenced_downstream_is_critical(tmp_path):
    root = _project(tmp_path, {
        "models/orders.sql": "select * from {{ ref('stg_orders') }}",
        "models/revenue.sql": "select * from {{ ref('orders') }}",
    })
    result = inspect_project(root, ["stg_orders"])
    finding = next(finding for finding in result.findings if finding.rule_id == "DCR-002")
    assert finding.severity == "critical"
    assert finding.evidence == "The model was deleted, but ref('stg_orders') remains in: orders."
    assert result.impacted_models["stg_orders"] == ["orders", "revenue"]


def test_renamed_model_evidence_names_the_new_model(tmp_path):
    root = _project(tmp_path, {"models/dim_customers.sql": "select 1", "models/orders.sql": "select * from {{ ref('customers') }}"})
    result = inspect_project(root, ["customers", "dim_customers"], renamed={"customers": "dim_customers"})
    finding = next(finding for finding in result.findings if finding.rule_id == "DCR-002")
    assert "renamed to dim_customers" in finding.evidence


def test_deleted_model_without_references_has_no_finding(tmp_path):
    root = _project(tmp_path, {"models/orders.sql": "select 1"})
    assert [finding.rule_id for finding in inspect_project(root, ["legacy_orders"]).findings] == []
