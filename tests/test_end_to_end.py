"""Full review runs against a small retail project in a temporary Git repository."""
import json

import pytest

from data_review.cli import main
from data_review.git_diff import changed_model_names, merge_base
from data_review.service import inspect_project

SCHEMA = """version: 2

models:
  - name: dim_customer
    description: Customer dimension
    columns:
      - name: customer_id
        description: Stable customer identifier
        tests: [unique, not_null]
      - name: email
        description: Customer email address
      - name: loyalty_tier
        description: Loyalty programme tier
"""
CHANGED_SCHEMA = SCHEMA.replace(
    "      - name: email\n        description: Customer email address\n",
    "      - name: phone_number\n        description: Customer phone number\n",
)


@pytest.fixture
def retail(git_repo):
    git_repo.write("dbt_project.yml", "name: retail\nmodel-paths: [models]\n")
    git_repo.write("models/staging/stg_customers.sql", "select customer_id, email, phone_number, loyalty_tier\nfrom {{ source('raw', 'customers') }}\n")
    git_repo.write("models/marts/dim_customer.sql", "select customer_id, email, loyalty_tier\nfrom {{ ref('stg_customers') }}\n")
    git_repo.write("models/marts/fct_orders.sql", "select *\nfrom {{ ref('dim_customer') }}\n")
    git_repo.write("models/schema.yml", SCHEMA)
    git_repo.write("data_contracts/dim_customer.json", json.dumps({"required_columns": ["customer_id", "email"]}))
    git_repo.write("metadata/dashboards.json", json.dumps({"dashboards": [{"name": "Customer 360", "models": ["fct_orders"]}]}))
    git_repo.commit("base")
    git_repo.git("checkout", "-q", "-b", "feature")
    git_repo.write("models/marts/dim_customer.sql", "select customer_id, phone_number, loyalty_tier\nfrom {{ ref('stg_customers') }}\n")
    git_repo.write("models/schema.yml", CHANGED_SCHEMA)
    git_repo.commit("replace email with phone number")
    return git_repo


def _scan(retail, *options):
    return main(["scan", "--base", "main", "--project", str(retail.root), *options])


def test_service_reports_every_consequence_of_the_change(retail):
    base = merge_base(retail.root, "main")
    changed = changed_model_names(retail.root, base)
    assert changed == ["dim_customer"]
    result = inspect_project(retail.root, changed, base=base)
    by_rule = {finding.rule_id: finding for finding in result.findings}
    assert sorted(by_rule) == ["DCR-001", "DCR-011", "DCR-013", "DCR-014", "DCR-015"]
    assert by_rule["DCR-001"].evidence == "Removed columns: email."
    assert by_rule["DCR-011"].evidence == "Required columns removed: email."
    assert by_rule["DCR-014"].evidence == "Affected dashboards: Customer 360."
    assert by_rule["DCR-015"].evidence == "Potential PII columns: phone_number."
    assert result.impacted_models == {"dim_customer": ["fct_orders"]}
    assert result.impacted_columns == {"dim_customer": {"email": ["fct_orders"]}}


def test_json_report_is_written_with_an_audit_record(retail, capsys):
    output = retail.root / "artifacts" / "review.json"
    audit = retail.root / "artifacts" / "audit.jsonl"
    assert _scan(retail, "--format", "json", "--output", str(output), "--audit-log", str(audit)) == 0
    assert capsys.readouterr().out == ""
    report = json.loads(output.read_text())
    assert report["risk_level"] == "HIGH"
    assert report["impacted_dashboards"] == {"dim_customer": ["Customer 360"]}
    record = json.loads(audit.read_text().splitlines()[-1])
    assert record["changed_models"] == ["dim_customer"]
    assert record["finding_count"] == len(report["findings"])


@pytest.mark.parametrize("threshold", ["warning", "high", "critical"])
def test_critical_findings_fail_every_threshold(retail, capsys, threshold):
    assert _scan(retail, "--format", "json", "--fail-on", threshold) == 2


@pytest.mark.parametrize(("threshold", "status"), [(None, 0), ("warning", 2), ("high", 0), ("critical", 0)])
def test_warning_only_change_fails_only_the_warning_threshold(retail, capsys, threshold, status):
    retail.git("checkout", "-q", "main")
    retail.git("checkout", "-q", "-b", "warning-only")
    retail.write("models/marts/fct_orders.sql", "select *\nfrom {{ ref('dim_customer') }}\nwhere customer_id is not null\n")
    retail.commit("filter orders")
    options = ["--fail-on", threshold] if threshold else []
    assert _scan(retail, "--format", "json", *options) == status
    findings = json.loads(capsys.readouterr().out)["findings"]
    assert {finding["severity"] for finding in findings} == {"warning"}


def test_baseline_and_disabled_rules_relax_the_gate(retail, capsys):
    baseline = retail.root / "baseline.json"
    baseline.write_text(json.dumps({"accepted_findings": [{"rule_id": "DCR-011", "model": "dim_customer"}]}))
    config = retail.root / "review.json"
    config.write_text(json.dumps({"disabled_rules": ["DCR-015"]}))
    assert _scan(retail, "--format", "json", "--fail-on", "critical", "--baseline", str(baseline), "--config", str(config)) == 0
    rules = {finding["id"] for finding in json.loads(capsys.readouterr().out)["findings"]}
    assert "DCR-011" not in rules and "DCR-015" not in rules and "DCR-001" in rules


def test_migration_note_satisfies_dcr_013(retail, capsys):
    retail.write("migrations/dim_customer.md", "# dim_customer migration\n")
    retail.commit("document migration")
    assert _scan(retail, "--format", "json") == 0
    assert "DCR-013" not in {finding["id"] for finding in json.loads(capsys.readouterr().out)["findings"]}


def test_markdown_and_explain_describe_the_change(retail, capsys):
    assert _scan(retail) == 0
    markdown = capsys.readouterr().out
    assert "- `dim_customer` → `fct_orders`" in markdown
    assert "- `dim_customer.email` → `fct_orders`" in markdown
    assert '```mermaid\ngraph LR\n    n1["dim_customer"]\n    n2["fct_orders"]\n    n1 --> n2\n' in markdown
    assert main(["explain", "--base", "main", "--project", str(retail.root)]) == 0
    explanation = capsys.readouterr().out
    assert explanation.startswith("The deterministic risk level is HIGH for dim_customer.")
    assert "required contract column removed in dim_customer" in explanation


def test_unchanged_branch_reports_no_findings(retail, capsys):
    retail.git("checkout", "-q", "main")
    assert _scan(retail, "--format", "json", "--fail-on", "warning") == 0
    report = json.loads(capsys.readouterr().out)
    assert report["changed_models"] == [] and report["findings"] == [] and report["risk_level"] == "LOW"
