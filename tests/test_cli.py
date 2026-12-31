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
