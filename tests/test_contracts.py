import json

from data_review.contracts import required_columns


def test_reads_required_contract_columns(tmp_path):
    directory = tmp_path / "data_contracts"
    directory.mkdir()
    (directory / "orders.json").write_text(json.dumps({"required_columns": ["order_id"]}))
    assert required_columns(tmp_path, "orders") == {"order_id"}
