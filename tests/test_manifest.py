import json

import pytest

from data_review.cli import main
from data_review.manifest import load_dependencies
from data_review.service import inspect_project


def _node(name, file_path, depends_on, resource_type="model", package="shop"):
    return {"resource_type": resource_type, "name": name, "package_name": package,
            "original_file_path": file_path, "depends_on": {"nodes": depends_on, "macros": ["macro.dbt.ref"]}}


MANIFEST = {"metadata": {"dbt_schema_version": "https://schemas.getdbt.com/dbt/manifest/v12.json"}, "nodes": {
    "model.shop.stg_customers": _node("stg_customers", "models/staging/stg_customers.sql", ["source.shop.raw.customers"]),
    "model.shop.dim_customer.v2": _node("dim_customer", "models/marts/dim_customer_v2.sql", ["model.shop.stg_customers"]),
    "model.shop.fct_orders": _node("fct_orders", "models/marts/fct_orders.sql",
                                   ["model.shop.dim_customer.v2", "model.utils.calendar", "seed.shop.regions", "snapshot.shop.orders_snapshot"]),
    "model.utils.calendar": _node("calendar", "models/calendar.sql", [], package="utils"),
    "test.shop.not_null_fct_orders_id": _node("not_null", "models/schema.yml", ["model.shop.fct_orders"], resource_type="test"),
}}


@pytest.fixture
def project(tmp_path):
    files = {
        "models/staging/stg_customers.sql": "select * from {{ source('raw', 'customers') }}",
        "models/marts/dim_customer_v2.sql": "select * from {{ ref('stg_customers') }}",
        "models/marts/fct_orders.sql": "{% set target = 'dim_customer' %}\nselect * from {{ ref(target, v=2) }}",
    }
    for relative, text in files.items():
        (tmp_path / relative).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / relative).write_text(text)
    (tmp_path / "target").mkdir()
    (tmp_path / "target" / "manifest.json").write_text(json.dumps(MANIFEST))
    return tmp_path


def test_reads_model_dependencies_by_file_name(project):
    assert load_dependencies(project / "target" / "manifest.json") == {
        "stg_customers": (),
        "dim_customer_v2": ("stg_customers",),
        "fct_orders": ("calendar", "dim_customer_v2", "orders_snapshot", "regions"),
        "calendar": (),
    }


def test_manifest_lineage_resolves_refs_the_sql_parser_cannot(project):
    assert inspect_project(project, ["dim_customer_v2"]).impacted_models == {"dim_customer_v2": []}
    with_manifest = inspect_project(project, ["dim_customer_v2"], manifest=project / "target" / "manifest.json")
    assert with_manifest.impacted_models == {"dim_customer_v2": ["fct_orders"]}


def test_models_missing_from_a_stale_manifest_keep_parsed_refs(project):
    (project / "models" / "marts" / "new_mart.sql").write_text("select * from {{ ref('fct_orders') }}")
    result = inspect_project(project, ["stg_customers"], manifest=project / "target" / "manifest.json")
    assert result.impacted_models == {"stg_customers": ["dim_customer_v2", "fct_orders", "new_mart"]}


def test_rejects_files_that_are_not_manifests(tmp_path):
    path = tmp_path / "manifest.json"
    path.write_text("[]")
    with pytest.raises(ValueError, match="no 'nodes' mapping"):
        load_dependencies(path)
    path.write_text("{oops")
    with pytest.raises(ValueError, match="invalid JSON in manifest"):
        load_dependencies(path)


def test_cli_uses_the_manifest_and_warns_when_it_is_missing(git_repo, capsys):
    git_repo.write("models/staging/stg_customers.sql", "select 1 as id")
    git_repo.write("models/marts/dim_customer_v2.sql", "select * from {{ ref('stg_customers') }}")
    git_repo.write("models/marts/fct_orders.sql", "select * from {{ ref('dim_customer', v=2) }}")
    git_repo.commit("base")
    git_repo.write("models/marts/dim_customer_v2.sql", "select id from {{ ref('stg_customers') }}")
    git_repo.commit("change v2")
    manifest = git_repo.root / "manifest.json"
    manifest.write_text(json.dumps(MANIFEST))
    common = ["scan", "--base", "HEAD~1", "--project", str(git_repo.root), "--format", "json"]

    assert main([*common, "--manifest", str(manifest)]) == 0
    assert json.loads(capsys.readouterr().out)["impacted_models"] == {"dim_customer_v2": ["fct_orders"]}

    assert main([*common, "--manifest", str(git_repo.root / "missing.json")]) == 0
    captured = capsys.readouterr()
    assert "warning: manifest" in captured.err and "not found" in captured.err
    assert json.loads(captured.out)["impacted_models"] == {"dim_customer_v2": []}
