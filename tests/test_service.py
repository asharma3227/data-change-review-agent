from data_review.service import inspect_project


def test_model_level_data_tests_satisfy_dcr_004(tmp_path):
    (tmp_path / "models").mkdir()
    (tmp_path / "models" / "orders.sql").write_text("select order_id from raw")
    (tmp_path / "models" / "schema.yml").write_text(
        "models:\n  - name: orders\n    data_tests:\n      - dbt_utils.expression_is_true:\n          expression: \"order_id > 0\"\n"
        "    columns:\n      - name: order_id\n        description: Identifier\n"
    )
    assert "DCR-004" not in {finding.rule_id for finding in inspect_project(tmp_path).findings}
