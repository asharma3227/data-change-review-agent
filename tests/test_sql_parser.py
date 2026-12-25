from pathlib import Path

from data_review.sql_parser import parse_sql_model


def test_extracts_dbt_ref():
    root = Path(__file__).parents[1] / "examples/retail_dbt_project"
    model = parse_sql_model(root / "models/marts/dim_customer.sql", root)
    assert model.dependencies == ("stg_customers",)
    assert model.materialized == "table"
    assert model.selected_columns == ("customer_id", "email")
