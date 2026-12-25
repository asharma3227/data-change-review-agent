from data_review.models import Column
from data_review.schema_diff import added, removed


def test_detects_added_and_removed_columns():
    assert removed((Column("old"),), (Column("new"),)) == ["old"]
    assert added((Column("old"),), (Column("new"),)) == ["new"]
