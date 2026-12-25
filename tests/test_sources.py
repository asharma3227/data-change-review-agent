from data_review.sources import extract


def test_extracts_dbt_sources():
    assert extract("select * from {{ source('raw', 'customers') }}") == ("raw.customers",)
