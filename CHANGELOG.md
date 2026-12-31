# Changelog

## Unreleased

### Fixed

- Projects located under a directory named like an ignored folder (for example `target/` or `artifacts/`) are scanned; ignored folders are matched only inside the project.
- Base-revision schemas are read relative to `--project`, so projects in a repository subdirectory (such as `examples/retail_dbt_project`) detect removed columns.

## 0.1.0

- Local dbt/SQL impact review CLI.
- Deterministic lineage, schema, contract, PII, dashboard, and migration checks.
- Markdown, JSON, HTML, and SARIF reports.
- Local explanations and non-applied remediation proposals.
