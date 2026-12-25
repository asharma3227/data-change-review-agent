from data_review.pii import detect


def test_detects_common_sensitive_field_names():
    assert detect(["customer_id", "email", "shipping_address"]) == ["email", "shipping_address"]
