from data_review.columns import selected_columns


def test_extracts_explicit_columns_and_aliases():
    assert selected_columns("select customer.id as customer_id, email from customers") == ("customer_id", "email")


def test_skips_select_star_as_ambiguous():
    assert selected_columns("select * from customers") == ()
