from pathlib import Path

from data_review.models import Column, Model
from data_review.rules import contract_type_changes, missing_tests, select_star


def test_flags_untested_documented_model():
    model = Model("orders", "orders.sql", columns=(Column("id", "Order identifier"),))
    assert missing_tests(model)[0].rule_id == "DCR-004"


def test_model_level_tests_satisfy_the_test_rule():
    model = Model("orders", "orders.sql", columns=(Column("id", "Order identifier"),), tests=("dbt_utils.unique_combination_of_columns",))
    assert missing_tests(model) == []


def test_flags_select_star():
    root = Path(__file__).parents[1] / "examples/retail_dbt_project"
    model = Model("fct_orders", "models/marts/fct_orders.sql")
    assert select_star(model, root / model.path)[0].rule_id == "DCR-006"


def test_flags_data_type_changes_only_for_enforced_contracts():
    before = (Column("id", data_type="int"), Column("name", data_type="VARCHAR(10)"), Column("note", data_type="text"))
    after = (Column("id", data_type="bigint"), Column("name", data_type="varchar( 10 )"), Column("note"), Column("added", data_type="date"))
    finding = contract_type_changes("orders", before, after, enforced=True)[0]
    assert (finding.rule_id, finding.severity) == ("DCR-012", "high")
    assert finding.evidence == "Contracted column types changed: id int -> bigint, note text -> (none)."
    assert contract_type_changes("orders", before, after, enforced=False) == []
    assert contract_type_changes("orders", before, before, enforced=True) == []
