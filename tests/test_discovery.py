from pathlib import Path

from data_review.discovery import model_files, project_files


def test_finds_only_sql_models():
    root = Path(__file__).parents[1] / "examples/retail_dbt_project"
    assert [path.stem for path in model_files(root)] == ["dim_customer", "fct_orders", "stg_customers"]


def test_skips_ignored_directories_inside_the_project(tmp_path):
    (tmp_path / "models").mkdir()
    (tmp_path / "models" / "orders.sql").write_text("select 1")
    (tmp_path / "target" / "compiled").mkdir(parents=True)
    (tmp_path / "target" / "compiled" / "orders.sql").write_text("select 1")
    (tmp_path / "dbt_packages" / "pkg").mkdir(parents=True)
    (tmp_path / "dbt_packages" / "pkg" / "schema.yml").write_text("version: 2")
    assert [path.relative_to(tmp_path).as_posix() for path in project_files(tmp_path)] == ["models/orders.sql"]


def test_scans_project_located_under_an_ignored_directory_name(tmp_path):
    root = tmp_path / "target" / "checkout" / "project"
    (root / "models").mkdir(parents=True)
    (root / "models" / "orders.sql").write_text("select 1")
    assert [path.stem for path in model_files(root)] == ["orders"]
