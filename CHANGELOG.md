# Changelog

## Unreleased

### Fixed

- Projects located under a directory named like an ignored folder (for example `target/` or `artifacts/`) are scanned; ignored folders are matched only inside the project.

## 0.1.0

- Local dbt/SQL impact review CLI.
- Deterministic lineage, schema, contract, PII, dashboard, and migration checks.
- Markdown, JSON, HTML, and SARIF reports.
- Local explanations and non-applied remediation proposals.
