# Architecture

`data-review scan` collects changed model paths from Git (a changed schema YAML file selects the models whose columns or tests differ from the merge base), parses local SQL and schema YAML, creates a reverse dependency graph, executes deterministic rules, scores the results, and renders a report.

Schema YAML is read with a small built-in reader (`yaml_subset.py`) that covers the subset dbt property files use, so the tool keeps zero runtime dependencies.

The tool intentionally starts at model level. Column-level lineage and external metadata would be later enhancements, not hidden assumptions in Phase 1.
