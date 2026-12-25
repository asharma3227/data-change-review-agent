from pathlib import Path

from data_review.schema_parser import parse_schema


def test_reads_schema_columns_and_tests():
    root = Path(__file__).parents[1] / "examples/retail_dbt_project"
    schema = parse_schema(root / "models/schema.yml")
    assert [column.name for column in schema["dim_customer"]] == ["customer_id", "email"]
    assert schema["dim_customer"][0].tests == ("unique", "not_null")
