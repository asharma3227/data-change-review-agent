"""The catalogue of built-in rules, shared by the rules, SARIF output and docs/rules.md."""
from __future__ import annotations

from dataclasses import dataclass

from .models import Severity
from .scoring import WEIGHTS

DOCS_URL = "https://github.com/asharma3227/data-change-review-agent/blob/main/docs/rules.md"


@dataclass(frozen=True)
class Rule:
    id: str
    title: str
    severity: Severity
    description: str

    @property
    def anchor(self) -> str:
        return self.id.lower()

    @property
    def help_uri(self) -> str:
        return f"{DOCS_URL}#{self.anchor}"


RULES: dict[str, Rule] = {rule.id: rule for rule in (
    Rule("DCR-001", "Documented columns removed", Severity.HIGH,
         "A column documented in schema YAML at the base revision is no longer documented on the branch. "
         "Downstream models, dashboards and ad-hoc queries that select it will fail or silently lose data."),
    Rule("DCR-002", "Deleted model is still referenced", Severity.CRITICAL,
         "A changed model was deleted or renamed while other models still `ref()` it under its old name, "
         "so the project no longer compiles. Renames detected by Git are named in the evidence."),
    Rule("DCR-004", "Changed model has no tests", Severity.WARNING,
         "A changed model documents columns but declares no tests. Tests under `tests:` or `data_tests:`, "
         "on the model or on any column, including package tests such as `dbt_utils.*`, all count."),
    Rule("DCR-005", "Columns lack documentation", Severity.WARNING,
         "A changed model documents columns in schema YAML without a `description`."),
    Rule("DCR-006", "SELECT * detected", Severity.WARNING,
         "A changed model selects `*` (including `SELECT DISTINCT *` and qualified `alias.*` items), so "
         "upstream schema changes flow through unreviewed. `count(*)` and `exists (select * ...)` are not flagged."),
    Rule("DCR-011", "Required contract column removed", Severity.CRITICAL,
         "A removed column is listed in `required_columns` of the model's data contract "
         "(`data_contracts/<model>.json`), or belonged to the model's enforced dbt contract "
         "(`config: {contract: {enforced: true}}`) at the base revision."),
    Rule("DCR-012", "Contracted column data type changed", Severity.HIGH,
         "The model has an enforced dbt contract (`config: {contract: {enforced: true}}`) at the base or on the branch, "
         "and the declared `data_type` of an existing column changed. Comparison ignores case and whitespace, so "
         "`VARCHAR(10)` equals `varchar( 10 )`, but aliases such as `int` and `integer` are reported."),
    Rule("DCR-013", "Breaking schema change lacks migration note", Severity.HIGH,
         "Columns were removed but there is no migration note at `<migration_notes_dir>/<model>.md` "
         "(default `migrations/`) describing consumers, rollout and rollback."),
    Rule("DCR-014", "Dashboard dependencies affected", Severity.WARNING,
         "Dashboards depend on the changed model or one of its downstream models. Dependencies come from dbt "
         "`exposures:` (`depends_on: [ref(...)]`, any exposure type) and the optional `dashboard_metadata` JSON file."),
    Rule("DCR-015", "Potential PII columns added", Severity.HIGH,
         "A column whose name suggests personal data (for example email, phone, address, date of birth or SSN) "
         "was added. The match is a heuristic prompt for classification, not a compliance decision."),
)}


def rule(rule_id: str) -> Rule:
    return RULES[rule_id]


def render_markdown() -> str:
    """The contents of docs/rules.md."""
    weights = ", ".join(f"{severity.value} {WEIGHTS[severity]}" for severity in Severity if WEIGHTS[severity])
    lines = [
        "# Built-in rules",
        "",
        "<!-- Rendered from src/data_review/registry.py by `make docs`; edit the registry, not this file. -->",
        "",
        "Every finding carries evidence and a recommendation. The risk score adds a weight per finding "
        f"({weights}) plus 5 per impacted downstream model (at most 30), capped at 100; "
        "70 or more is HIGH and 30 or more is MEDIUM.",
        "",
        "Disable a rule with `disabled_rules` in `config.json`, or accept a known finding for one model in a baseline file.",
        "",
        "| Rule | Severity | Title |",
        "|---|---|---|",
    ]
    lines.extend(f"| [`{item.id}`](#{item.anchor}) | {item.severity.value} | {item.title} |" for item in RULES.values())
    for item in RULES.values():
        lines.extend(["", f"## {item.id}", "", f"**{item.title}** (severity: {item.severity.value})", "", item.description])
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    print(render_markdown(), end="")
