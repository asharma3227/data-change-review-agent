import re
from pathlib import Path

from data_review import rules
from data_review.registry import RULES, render_markdown

SOURCE = Path(__file__).parents[1] / "src/data_review"


def test_docs_rules_page_is_generated_from_the_registry():
    docs = (Path(__file__).parents[1] / "docs/rules.md").read_text(encoding="utf-8")
    assert docs == render_markdown(), "docs/rules.md is stale; run `make docs`"


def test_every_rule_id_used_in_code_is_registered():
    used = set()
    for path in SOURCE.glob("*.py"):
        if path.name != "registry.py":
            used |= set(re.findall(r"\"(DCR-\d{3})\"", path.read_text(encoding="utf-8")))
    assert used == set(RULES)


def test_findings_take_title_and_severity_from_the_registry():
    finding = rules.contract_break("orders", ["order_id"], {"order_id"})[0]
    assert (finding.title, finding.severity) == (RULES["DCR-011"].title, RULES["DCR-011"].severity)
