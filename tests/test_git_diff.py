from data_review.git_diff import changed_model_names, changed_paths, file_at, renamed_models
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
ORDERS = "  - name: orders\n    columns:\n      - name: order_id\n        description: Identifier\n"
WITHOUT_EMAIL = SCHEMA.split("      - name: email")[0]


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
    git_repo.write("analytics/models/schema.yml", WITHOUT_EMAIL)
    git_repo.commit("drop email")
    result = inspect_project(git_repo.root / "analytics", ["customers"], base=base)
    assert "DCR-001" in {finding.rule_id for finding in result.findings}


def test_changed_paths_are_relative_to_the_project(git_repo):
    git_repo.write("analytics/models/customers.sql", "select 1")
    base = git_repo.commit("base")
    git_repo.write("analytics/models/customers.sql", "select 2")
    git_repo.write("other/models/ignored.sql", "select 3")
    git_repo.commit("change")
    assert changed_paths(git_repo.root / "analytics", base) == ["models/customers.sql"]


def test_schema_only_change_selects_the_affected_model(git_repo):
    git_repo.write("models/customers.sql", "select customer_id, email from raw")
    git_repo.write("models/orders.sql", "select order_id from raw")
    git_repo.write("models/schema.yml", SCHEMA + ORDERS)
    base = git_repo.commit("base")
    git_repo.write("models/schema.yml", WITHOUT_EMAIL + ORDERS)
    git_repo.commit("drop email from docs")
    assert changed_model_names(git_repo.root, base) == ["customers"]
    result = inspect_project(git_repo.root, changed_model_names(git_repo.root, base), base=base)
    assert {"DCR-001", "DCR-013"} <= {finding.rule_id for finding in result.findings}


def test_moving_unchanged_properties_between_files_selects_nothing(git_repo):
    git_repo.write("models/schema.yml", SCHEMA + ORDERS)
    base = git_repo.commit("base")
    git_repo.write("models/schema.yml", SCHEMA)
    git_repo.write("models/orders.yml", "models:\n" + ORDERS)
    git_repo.commit("split schema file")
    assert changed_model_names(git_repo.root, base) == []


def test_deleted_property_file_is_compared_against_its_base_content(git_repo):
    git_repo.write("models/customers.sql", "select customer_id, email from raw")
    git_repo.write("models/customers.yml", SCHEMA)
    base = git_repo.commit("base")
    git_repo.remove("models/customers.yml")
    git_repo.write("models/schema.yml", WITHOUT_EMAIL)
    git_repo.commit("rename and trim properties")
    assert changed_model_names(git_repo.root, base) == ["customers"]
    findings = inspect_project(git_repo.root, ["customers"], base=base).findings
    assert [finding.evidence for finding in findings if finding.rule_id == "DCR-001"] == ["Removed columns: email."]


def test_reports_renamed_models_and_keeps_old_paths(git_repo):
    git_repo.write("models/customers.sql", "select customer_id from raw\n-- a model body long enough to be detected as a rename\n")
    base = git_repo.commit("base")
    git_repo.git("mv", "models/customers.sql", "models/dim_customers.sql")
    git_repo.commit("rename")
    assert renamed_models(git_repo.root, base) == {"customers": "dim_customers"}
    assert changed_model_names(git_repo.root, base) == ["customers", "dim_customers"]


def test_changes_are_read_from_the_declared_model_paths(git_repo):
    git_repo.write("dbt_project.yml", "name: shop\nmodel-paths: [transform]\n")
    git_repo.write("transform/orders.sql", "select 1")
    git_repo.write("macros/helper.sql", "select 1")
    base = git_repo.commit("base")
    git_repo.write("transform/orders.sql", "select 2")
    git_repo.write("macros/helper.sql", "select 2")
    git_repo.commit("change")
    assert changed_model_names(git_repo.root, base) == ["orders"]
