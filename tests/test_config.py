from data_review.config import load


def test_missing_config_has_safe_defaults(tmp_path):
    assert load(tmp_path / "missing.json").disabled_rules == frozenset()
