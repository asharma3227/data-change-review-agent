# Architecture

`data-review scan` collects changed model files under the `model-paths` of `dbt_project.yml` (default `models/`) from Git (a changed schema YAML file selects the models whose columns or tests differ from the merge base), parses local SQL and schema YAML, creates a reverse dependency graph (from `ref()` calls, or from dbt's `manifest.json` with `--manifest`), executes deterministic rules, scores the results, and renders a report.

Schema YAML is read with a small built-in reader (`yaml_subset.py`) that covers the subset dbt property files use, so the tool keeps zero runtime dependencies.

The tool intentionally starts at model level. Column-level lineage and external metadata would be later enhancements, not hidden assumptions in Phase 1.

Column impact is a best-effort trace, not a SQL parser: a downstream model consumes a removed column when it mentions the column name anywhere outside string literals, or passes columns through with `*`. The trace follows renamed outputs (`email as contact`) and pass-throughs to later models. Identically named columns from other relations can produce false positives.
