from data_review.git_diff import file_at
from data_review.service import inspect_project

SCHEMA = """version: 2

models:
  - name: customers
    columns:
      - name: customer_id
        description: Identifier
        tests: [unique, not_null]
      - name: email
        description: Email address
"""


def test_reads_base_file_relative_to_a_project_subdirectory(git_repo):
    git_repo.write("analytics/models/schema.yml", SCHEMA)
    git_repo.commit("base")
    project = git_repo.root / "analytics"
    assert file_at(project, "HEAD", "models/schema.yml") == SCHEMA
    assert file_at(project, "HEAD", "models/missing.yml") is None


def test_detects_removed_column_for_project_in_subdirectory(git_repo):
    git_repo.write("analytics/models/customers.sql", "select customer_id, email from raw")
    git_repo.write("analytics/models/schema.yml", SCHEMA)
    base = git_repo.commit("base")
    git_repo.write("analytics/models/schema.yml", SCHEMA.split("      - name: email")[0])
    git_repo.commit("drop email")
    result = inspect_project(git_repo.root / "analytics", ["customers"], base=base)
    assert "DCR-001" in {finding.rule_id for finding in result.findings}
