from pathlib import Path

from data_review.lineage import downstream
from data_review.sql_parser import parse_sql_model


def test_finds_transitive_downstream_models():
    root = Path(__file__).parents[1] / "examples/retail_dbt_project"
    models = {path.stem: parse_sql_model(path, root) for path in (root / "models").rglob("*.sql")}
    assert downstream(models, "stg_customers") == ["dim_customer", "fct_orders"]
