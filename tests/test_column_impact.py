from pathlib import Path

from data_review.column_impact import downstream_consumers
from data_review.sql_parser import model_from_sql, parse_sql_model


def _models(**sql):
    return {name: model_from_sql(name, f"models/{name}.sql", text) for name, text in sql.items()}


def test_identifies_direct_consumers_of_removed_column():
    models = _models(
        customers="select customer_id, email, phone from raw",
        orders="select o.order_id, c.email from {{ ref('customers') }} c join o using (customer_id)",
    )
    assert downstream_consumers(models, "customers", ["email", "phone"]) == {"email": ["orders"], "phone": []}


def test_select_star_models_consume_every_upstream_column():
    root = Path(__file__).parents[1] / "examples/retail_dbt_project"
    models = {path.stem: parse_sql_model(path, root) for path in (root / "models").rglob("*.sql")}
    assert downstream_consumers(models, "dim_customer", ["email"]) == {"email": ["fct_orders"]}


def test_follows_renamed_columns_downstream():
    models = _models(
        customers="select customer_id, email from raw",
        contacts="select customer_id, lower(email) as contact from {{ ref('customers') }}",
        mailing="select contact from {{ ref('contacts') }}",
        unrelated="select customer_id from {{ ref('contacts') }}",
    )
    assert downstream_consumers(models, "customers", ["email"]) == {"email": ["contacts", "mailing"]}


def test_columns_used_only_in_filters_or_joins_count_as_consumed():
    models = _models(
        customers="select customer_id, is_deleted from raw",
        active="select customer_id from {{ ref('customers') }} where not is_deleted",
    )
    assert downstream_consumers(models, "customers", ["IS_DELETED"]) == {"IS_DELETED": ["active"]}


def test_explicit_columns_stop_the_trace():
    models = _models(
        customers="select customer_id, email from raw",
        slim="with src as (select * from {{ ref('customers') }}) select customer_id from src",
        report="select * from {{ ref('slim') }}",
    )
    assert downstream_consumers(models, "customers", ["email"]) == {"email": []}
