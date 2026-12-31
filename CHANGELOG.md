# Changelog

## Unreleased

### Added

- `DCR-012` (high): a column of a model with an enforced dbt contract changed its declared `data_type`. Type-only YAML changes now select the model for review.
- Removing a column from a model whose dbt contract is enforced at the base revision is reported as `DCR-011`, as for columns listed in `data_contracts/<model>.json`.
- `--manifest target/manifest.json` (on `scan`, `explain` and `propose`) takes model lineage from dbt's manifest, resolving dynamic, package and versioned refs exactly; it falls back to parsing `ref()` when the file is missing.
- The Markdown report includes a Mermaid graph of the changed models and everything downstream of them, with changed models highlighted; GitHub renders it in pull request comments.
- dbt `exposures:` declared in schema YAML count as dashboard dependencies for `DCR-014` and the dashboard impact sections, alongside (or instead of) `metadata/dashboards.json`.
- `scan --format text`: a compact plain-text summary with each finding's evidence and the downstream impact.
- `docs/rules.md` documents every rule; it is rendered from a single rule registry (`make docs`) that also supplies finding titles and severities.
- SARIF results point at the model's file relative to the repository root (DCR-002 points at a model that still references the deleted one), reference their rule by `ruleIndex`, and every rule carries a short and full description, help text and a `helpUri` into `docs/rules.md`. `info` findings map to the `note` level. JSON findings include the same `path`.
- The HTML report shows the same content as Markdown: changed models, each finding's evidence and recommendation (with a link to the rule reference), and downstream model impact.
- `DCR-002` (critical): a deleted or renamed model that other models still `ref()`. Renames are detected from Git and named in the evidence.

### Fixed

- Projects located under a directory named like an ignored folder (for example `target/` or `artifacts/`) are scanned; ignored folders are matched only inside the project.
- Base-revision schemas are read relative to `--project`, so projects in a repository subdirectory (such as `examples/retail_dbt_project`) detect removed columns.
- Schema YAML is read structurally: any consistent indentation (including unindented lists) works, `sources:` entries are no longer treated as models, an empty `description:` no longer swallows the next key, and only entries under `tests:` count as tests (description text such as "should be unique" no longer does). Package tests such as `dbt_utils.*` are recognised.
- `DCR-004` counts tests declared under `data_tests:` (dbt 1.8+) and model-level tests such as `dbt_utils.unique_combination_of_columns`.
- Base schemas are read from the merge base of `--base` and `HEAD`, the same commit the changed-file list is computed from, so columns added to the base branch after branching are no longer reported as removed.
- A change made only in schema YAML (for example removing a documented column) now selects the affected models for review, and property files that were deleted or renamed are still compared against their base content.
- `ref('package', 'model')` and versioned `ref('model', v=2)` calls are part of the lineage, and refs, sources and `SELECT *` inside `--`, `/* */` or Jinja `{# #}` comments are ignored.
- Selected columns come from the model's final `SELECT` (CTE bodies are skipped and `select * from <cte>` is resolved), are split only at top-level commas so `coalesce(a, b) as c` is one column, and no longer include `distinct`.
- `DCR-006` detects `select distinct *` and qualified `alias.*` items anywhere in a SELECT list, and no longer flags `exists (select * ...)`.
- Column impact finds models that consume a removed column through `select *`, under a new alias (`email as contact`), or only in joins and filters, and follows renames and pass-throughs further downstream. Previously only downstream models with an output column of the same name were listed.
- An unknown `--base` revision, a project outside Git, a missing project directory or invalid `--config`/`--baseline` JSON now prints one `data-review: error: ...` line and exits with status 1 instead of a traceback.
- `propose` and the `DCR-013` recommendation use the configured `migration_notes_dir` instead of always pointing at `migrations/`.
- Models are read only from the `model-paths` declared in `dbt_project.yml` (default `models/`), so macros, singular tests and analyses are no longer reviewed as models or counted as downstream impact; Git changes are read from the same directories.
- `DCR-015` matches PII terms against column-name tokens instead of raw substrings, removing false positives such as `classname` (ssn), `adobe_campaign_id` (dob) and `automobile_type` (mobile).

## 0.1.0

- Local dbt/SQL impact review CLI.
- Deterministic lineage, schema, contract, PII, dashboard, and migration checks.
- Markdown, JSON, HTML, and SARIF reports.
- Local explanations and non-applied remediation proposals.
