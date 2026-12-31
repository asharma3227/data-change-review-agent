from data_review.columns import select_items, selected_columns


def test_extracts_explicit_columns_and_aliases():
    assert selected_columns("select customer.id as customer_id, email from customers") == ("customer_id", "email")


def test_skips_select_star_as_ambiguous():
    assert selected_columns("select * from customers") == ()
    assert selected_columns("select c.*, o.amount from c join o on c.id = o.id") == ()


def test_reads_the_final_select_of_a_cte_model():
    sql = (
        "with orders as (select order_id, customer_id, amount from {{ ref('stg_orders') }}),\n"
        "totals as (select customer_id, sum(amount) as lifetime_value from orders group by 1)\n"
        "select customer_id, lifetime_value from totals"
    )
    assert selected_columns(sql) == ("customer_id", "lifetime_value")


def test_resolves_select_star_from_a_final_cte():
    sql = (
        "with source as (select * from {{ ref('stg_customers') }}),\n"
        "final as (select id as customer_id, email as contact from source)\n"
        "select f.* from final f"
    )
    assert selected_columns(sql) == ("customer_id", "contact")
    assert [item.expression for item in select_items(sql)] == ["id", "email"]


def test_splits_only_top_level_commas_and_drops_distinct():
    sql = "select distinct customer_id, coalesce(email, backup_email) as email, round(amount, 2) amount_rounded from t"
    assert selected_columns(sql) == ("customer_id", "email", "amount_rounded")


def test_unnamed_expressions_and_keywords_are_not_column_names():
    sql = "select case when paid then 1 else 0 end, count(*) total, extract(year from ordered_at) as order_year from t"
    assert selected_columns(sql) == ("total", "order_year")


def test_uses_the_first_branch_of_a_union_and_handles_no_from():
    assert selected_columns("select a from x union all select b from y") == ("a",)
    assert selected_columns('select 1 as one, "Display Name" from t') == ("one", "Display Name")
