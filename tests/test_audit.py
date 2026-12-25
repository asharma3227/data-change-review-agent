import json

from data_review.audit import append
from data_review.models import ReviewResult


def test_appends_a_review_audit_record(tmp_path):
    path = tmp_path / "audit.jsonl"
    append(path, ReviewResult(changed_models=["orders"]))
    assert json.loads(path.read_text())["changed_models"] == ["orders"]
