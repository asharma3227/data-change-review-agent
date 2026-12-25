# Architecture

`data-review scan` collects changed model paths from Git, parses local SQL and schema YAML, creates a reverse dependency graph, executes deterministic rules, scores the results, and renders a report.

The tool intentionally starts at model level. Column-level lineage and external metadata would be later enhancements, not hidden assumptions in Phase 1.
