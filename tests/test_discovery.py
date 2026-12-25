from pathlib import Path

from data_review.discovery import model_files


def test_finds_only_sql_models():
    root = Path(__file__).parents[1] / "examples/retail_dbt_project"
    assert [path.stem for path in model_files(root)] == ["dim_customer", "fct_orders", "stg_customers"]
