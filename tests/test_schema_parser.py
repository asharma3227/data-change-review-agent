from pathlib import Path

from data_review.schema_parser import parse_exposures_text, parse_properties_text, parse_schema, parse_schema_text


def test_reads_schema_columns_and_tests():
    root = Path(__file__).parents[1] / "examples/retail_dbt_project"
    schema = parse_schema(root / "models/schema.yml")
    assert [column.name for column in schema["dim_customer"]] == ["customer_id", "email"]
    assert schema["dim_customer"][0].tests == ("unique", "not_null")


def test_description_text_is_not_mistaken_for_tests():
    schema = parse_schema_text(
        "models:\n  - name: orders\n    columns:\n      - name: id\n"
        "        description: Should be unique and not_null\n"
    )
    assert schema["orders"][0].tests == ()
    assert schema["orders"][0].description == "Should be unique and not_null"


def test_reads_four_space_and_unindented_sequences():
    four = "models:\n    - name: orders\n      columns:\n          - name: id\n            tests: [unique]\n"
    flat = "models:\n- name: orders\n  columns:\n  - name: id\n    tests:\n    - unique\n"
    for text in (four, flat):
        assert parse_schema_text(text)["orders"][0].tests == ("unique",)


def test_sources_are_not_parsed_as_models():
    text = (
        "sources:\n  - name: raw\n    tables:\n      - name: customers\n        columns:\n          - name: id\n"
        "models:\n  - name: stg_customers\n    columns:\n      - name: id\n"
    )
    assert set(parse_schema_text(text)) == {"stg_customers"}


def test_empty_description_does_not_swallow_the_next_key():
    text = "models:\n  - name: orders\n    columns:\n      - name: id\n        description:\n        tests: [not_null]\n"
    column = parse_schema_text(text)["orders"][0]
    assert column.description is None
    assert column.tests == ("not_null",)


def test_reads_package_and_configured_test_names():
    text = (
        "models:\n  - name: orders\n    columns:\n      - name: status\n        tests:\n"
        "          - dbt_expectations.expect_column_to_exist\n"
        "          - accepted_values:\n              values: ['placed', 'shipped']\n"
    )
    assert parse_schema_text(text)["orders"][0].tests == ("dbt_expectations.expect_column_to_exist", "accepted_values")


def test_non_schema_yaml_yields_no_models():
    assert parse_schema_text("name: retail_demo\nmodels:\n  retail_demo:\n    +materialized: view\n") == {}


def test_reads_data_tests_and_model_level_tests():
    text = (
        "models:\n  - name: orders\n    data_tests:\n      - dbt_utils.unique_combination_of_columns:\n"
        "          combination_of_columns: [order_id, line]\n    columns:\n      - name: order_id\n"
        "        data_tests: [not_null]\n        tests: [unique]\n"
    )
    properties = parse_properties_text(text)["orders"]
    assert properties.tests == ("dbt_utils.unique_combination_of_columns",)
    assert properties.columns[0].tests == ("unique", "not_null")


def test_reads_exposure_dependencies():
    text = (
        "exposures:\n"
        "  - name: weekly_revenue\n    label: Weekly Revenue\n    type: dashboard\n"
        "    depends_on:\n      - ref('fct_orders')\n      - ref(\"analytics\", \"dim_customer\")\n"
        "      - source('raw', 'targets')\n      - metric('revenue')\n"
        "  - name: churn_model\n    type: ml\n    depends_on:\n      - ref('dim_customer', v=2)\n"
        "  - name: no_dependencies\n"
    )
    assert parse_exposures_text(text) == {"fct_orders": ["Weekly Revenue"], "dim_customer": ["Weekly Revenue", "churn_model"]}


def test_files_without_exposures_yield_none():
    assert parse_exposures_text("models:\n  - name: orders\n") == {}


def test_reads_contract_enforcement_and_column_data_types():
    text = (
        "models:\n  - name: orders\n    config:\n      contract:\n        enforced: true\n    columns:\n"
        "      - name: order_id\n        data_type: bigint\n"
        "  - name: draft\n    config: {contract: {enforced: false}}\n    columns:\n      - name: id\n"
    )
    properties = parse_properties_text(text)
    assert properties["orders"].contract_enforced is True
    assert properties["orders"].columns[0].data_type == "bigint"
    assert properties["draft"].contract_enforced is False
    assert properties["draft"].columns[0].data_type is None


def test_columns_of_an_enforced_contract_are_required():
    text = "models:\n  - name: orders\n    config: {contract: {enforced: true}}\n    columns:\n      - name: order_id\n  - name: loose\n    columns:\n      - name: id\n"
    properties = parse_properties_text(text)
    assert properties["orders"].columns[0].required is True
    assert properties["loose"].columns[0].required is False
