from pathlib import Path

from data_review.sql_parser import dependencies, has_select_star, parse_sql_model, strip_comments


def test_extracts_dbt_ref():
    root = Path(__file__).parents[1] / "examples/retail_dbt_project"
    model = parse_sql_model(root / "models/marts/dim_customer.sql", root)
    assert model.dependencies == ("stg_customers",)
    assert model.materialized == "table"
    assert model.selected_columns == ("customer_id", "email")


def test_extracts_package_and_versioned_refs():
    sql = (
        "select * from {{ ref('analytics', 'dim_customer') }}\n"
        "join {{ ref(\"orders\", v=2) }} using (id)\n"
        "join {{ ref('finance', 'invoices', version='1') }} using (id)"
    )
    assert dependencies(sql) == ("dim_customer", "invoices", "orders")


def test_ignores_refs_and_select_star_in_comments(tmp_path):
    sql = (
        "-- select * from {{ ref('old_orders') }}\n"
        "{# select * from {{ ref('legacy') }} #}\n"
        "/* {{ ref('archived') }}\n   select * */\n"
        "select order_id from {{ ref('orders') }}"
    )
    path = tmp_path / "model.sql"
    path.write_text(sql)
    assert dependencies(sql) == ("orders",)
    assert not has_select_star(path)


def test_comment_markers_inside_string_literals_are_kept():
    sql = "select '--not a comment' as label, 'it''s /* fine */' as note from {{ ref('orders') }}"
    assert strip_comments(sql) == sql
    assert dependencies(sql) == ("orders",)


def test_detects_qualified_distinct_and_later_select_star(tmp_path):
    path = tmp_path / "model.sql"
    for sql in (
        "select distinct * from {{ ref('orders') }}",
        "select o.* from {{ ref('orders') }} o",
        "select c.customer_id, o.* from c join o using (customer_id)",
        "with src as (select * from {{ ref('orders') }}) select order_id from src",
    ):
        path.write_text(sql)
        assert has_select_star(path), sql


def test_count_star_and_exists_subqueries_are_not_select_star(tmp_path):
    path = tmp_path / "model.sql"
    path.write_text("select count(*) as orders from o where exists (select * from refunds r where r.id = o.id)")
    assert not has_select_star(path)
