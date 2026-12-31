import json
import subprocess
import sys

from data_review.cli import main

SCHEMA = "models:\n  - name: customers\n    columns:\n      - name: customer_id\n        description: Identifier\n        tests: [unique]\n"


def test_version_command_is_available():
    result = subprocess.run([sys.executable, "-m", "data_review.cli", "--version"], capture_output=True, text=True, check=False)
    assert result.returncode == 0
    assert "data-review 0.1.0" in result.stdout


def test_compares_against_the_merge_base_not_the_moving_base_branch(git_repo, capsys):
    git_repo.write("models/customers.sql", "select customer_id from raw")
    git_repo.write("models/schema.yml", SCHEMA)
    git_repo.commit("base")
    git_repo.git("checkout", "-q", "-b", "feature")
    git_repo.write("models/customers.sql", "select customer_id, 1 as flag from raw")
    git_repo.commit("feature work")
    git_repo.git("checkout", "-q", "main")
    git_repo.write("models/schema.yml", SCHEMA + "      - name: phone\n        description: Phone\n")
    git_repo.commit("main moves on")
    git_repo.git("checkout", "-q", "feature")

    assert main(["scan", "--base", "main", "--project", str(git_repo.root), "--format", "json"]) == 0
    report = json.loads(capsys.readouterr().out)
    assert report["changed_models"] == ["customers"]
    assert "DCR-001" not in {finding["id"] for finding in report["findings"]}


def test_deleting_a_referenced_model_fails_a_critical_gate(git_repo, capsys):
    git_repo.write("models/stg_orders.sql", "select order_id from raw")
    git_repo.write("models/orders.sql", "select order_id from {{ ref('stg_orders') }}")
    git_repo.commit("base")
    git_repo.remove("models/stg_orders.sql")
    git_repo.commit("delete staging model")

    assert main(["scan", "--base", "HEAD~1", "--project", str(git_repo.root), "--format", "json", "--fail-on", "critical"]) == 2
    report = json.loads(capsys.readouterr().out)
    assert report["changed_models"] == ["stg_orders"]
    assert [finding["id"] for finding in report["findings"]] == ["DCR-002"]


def test_unknown_base_revision_is_a_one_line_error(git_repo, capsys):
    git_repo.write("models/orders.sql", "select 1")
    git_repo.commit("base")
    assert main(["scan", "--base", "no-such-branch", "--project", str(git_repo.root)]) == 1
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err.startswith("data-review: error: cannot compare with base revision 'no-such-branch':")
    assert len(captured.err.strip().splitlines()) == 1


def test_project_outside_git_and_missing_project_are_errors(tmp_path, capsys):
    assert main(["scan", "--project", str(tmp_path)]) == 1
    assert "data-review: error:" in capsys.readouterr().err
    assert main(["explain", "--project", str(tmp_path / "missing")]) == 1
    assert "project directory not found" in capsys.readouterr().err


def test_invalid_baseline_or_config_json_is_reported_with_its_path(git_repo, capsys):
    git_repo.write("models/orders.sql", "select 1")
    git_repo.commit("base")
    broken = git_repo.root / "broken.json"
    broken.write_text("{not json")
    for option in ("--baseline", "--config"):
        assert main(["scan", "--base", "HEAD", "--project", str(git_repo.root), option, str(broken)]) == 1
        err = capsys.readouterr().err
        assert "invalid JSON" in err and "broken.json" in err


def test_baseline_entries_without_required_keys_are_reported(git_repo, capsys):
    git_repo.write("models/orders.sql", "select 1")
    git_repo.commit("base")
    baseline = git_repo.root / "baseline.json"
    baseline.write_text(json.dumps({"accepted_findings": [{"rule_id": "DCR-006"}]}))
    assert main(["scan", "--base", "HEAD", "--project", str(git_repo.root), "--baseline", str(baseline)]) == 1
    assert "needs 'rule_id' and 'model'" in capsys.readouterr().err


def test_propose_honours_the_configured_migration_notes_dir(git_repo, capsys):
    git_repo.write("models/customers.sql", "select customer_id from raw")
    git_repo.write("models/schema.yml", SCHEMA + "      - name: email\n        description: Email\n")
    git_repo.commit("base")
    git_repo.write("models/schema.yml", SCHEMA)
    git_repo.write("review.json", json.dumps({"migration_notes_dir": "docs/migrations"}))
    git_repo.commit("drop email")
    assert main(["propose", "--base", "HEAD~1", "--project", str(git_repo.root), "--config", str(git_repo.root / "review.json")]) == 0
    assert "## `docs/migrations/customers.md`" in capsys.readouterr().out


def test_scan_supports_the_text_format(git_repo, capsys):
    git_repo.write("models/orders.sql", "select 1 as id")
    git_repo.commit("base")
    git_repo.write("models/orders.sql", "select * from raw")
    git_repo.commit("select star")
    assert main(["scan", "--base", "HEAD~1", "--project", str(git_repo.root), "--format", "text"]) == 0
    output = capsys.readouterr().out
    assert output.startswith("Data Change Review Agent\n")
    assert "- WARNING DCR-006: SELECT * detected (orders)" in output


def test_type_change_in_an_enforced_contract_is_reported(git_repo, capsys):
    contract = (
        "models:\n  - name: orders\n    config:\n      contract: {enforced: true}\n    columns:\n"
        "      - name: order_id\n        description: Identifier\n        data_type: TYPE\n        tests: [unique]\n"
    )
    git_repo.write("models/orders.sql", "select order_id from raw")
    git_repo.write("models/schema.yml", contract.replace("TYPE", "integer"))
    git_repo.commit("base")
    git_repo.write("models/schema.yml", contract.replace("TYPE", "varchar"))
    git_repo.commit("change type")
    assert main(["scan", "--base", "HEAD~1", "--project", str(git_repo.root), "--format", "json", "--fail-on", "high"]) == 2
    report = json.loads(capsys.readouterr().out)
    assert report["changed_models"] == ["orders"]
    assert [(finding["id"], finding["evidence"]) for finding in report["findings"]] == [
        ("DCR-012", "Contracted column types changed: order_id integer -> varchar."),
    ]


def test_removing_a_column_from_an_enforced_dbt_contract_is_critical(git_repo, capsys):
    schema = (
        "models:\n  - name: orders\n    config:\n      contract: {enforced: true}\n    columns:\n"
        "      - name: order_id\n        description: Identifier\n        data_type: integer\n        tests: [unique]\n"
    )
    status = "      - name: status\n        description: Status\n        data_type: varchar\n"
    git_repo.write("models/orders.sql", "select order_id, status from raw")
    git_repo.write("models/schema.yml", schema + status)
    git_repo.write("migrations/orders.md", "# orders migration\n")
    git_repo.commit("base")
    git_repo.write("models/orders.sql", "select order_id from raw")
    git_repo.write("models/schema.yml", schema)
    git_repo.commit("drop status")
    assert main(["scan", "--base", "HEAD~1", "--project", str(git_repo.root), "--format", "json", "--fail-on", "critical"]) == 2
    findings = {finding["id"]: finding["evidence"] for finding in json.loads(capsys.readouterr().out)["findings"]}
    assert findings == {"DCR-001": "Removed columns: status.", "DCR-011": "Required columns removed: status."}
