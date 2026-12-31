from pathlib import Path

from data_review.lineage import downstream, impact_edges, impact_mermaid
from data_review.sql_parser import model_from_sql, parse_sql_model

ROOT = Path(__file__).parents[1] / "examples/retail_dbt_project"


def _example_models():
    return {path.stem: parse_sql_model(path, ROOT) for path in (ROOT / "models").rglob("*.sql")}


def test_finds_transitive_downstream_models():
    assert downstream(_example_models(), "stg_customers") == ["dim_customer", "fct_orders"]


def test_impact_edges_cover_only_changed_models_and_their_downstream():
    models = _example_models()
    models["unrelated"] = model_from_sql("unrelated", "models/unrelated.sql", "select * from {{ ref('other') }}")
    assert impact_edges(models, ["dim_customer"]) == [("dim_customer", "fct_orders")]
    assert impact_edges(models, ["stg_customers"]) == [("dim_customer", "fct_orders"), ("stg_customers", "dim_customer")]


def test_impact_mermaid_highlights_changed_models():
    graph = impact_mermaid([("dim_customer", "fct_orders"), ("stg_customers", "dim_customer")], ["stg_customers"])
    assert graph == (
        "graph LR\n"
        '    n1["dim_customer"]\n    n2["fct_orders"]\n    n3["stg_customers"]\n'
        "    n1 --> n2\n    n3 --> n1\n"
        "    classDef changed fill:#fff3bf,stroke:#e8590c,stroke-width:2px\n"
        "    class n3 changed\n"
    )
