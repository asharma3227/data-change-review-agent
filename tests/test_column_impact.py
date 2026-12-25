from data_review.column_impact import downstream_consumers
from data_review.models import Model


def test_identifies_direct_consumers_of_removed_column():
    models = {"orders": Model("orders", "orders.sql", selected_columns=("email",))}
    assert downstream_consumers(models, ["orders"], ["email", "phone"]) == {"email": ["orders"], "phone": []}
