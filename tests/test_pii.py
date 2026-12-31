from data_review.pii import detect


def test_detects_common_sensitive_field_names():
    assert detect(["customer_id", "email", "shipping_address"]) == ["email", "shipping_address"]


def test_matches_name_tokens_including_camel_case_and_suffixes():
    names = ["customerEmail", "phone_number", "phonenumber", "ssn_last4", "date_of_birth", "billing_address2", "E_Mail", "dob"]
    assert detect(names) == sorted(names)


def test_ignores_terms_hidden_inside_unrelated_words():
    assert detect(["classname", "adobe_campaign_id", "automobile_type", "headphone_sku", "birth_order"]) == []
