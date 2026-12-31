# Data Change Review Agent

Local-first impact reviews for dbt and SQL changes. It reads repository files and Git history, then reports downstream model impact and deterministic review findings. It never connects to a warehouse or changes project files.

## Quick start

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -e '.[dev]'
data-review scan --base main --project /path/to/dbt-project --output artifacts/review.md
```

The default Markdown report includes a Mermaid impact graph that GitHub renders in pull request comments. Use `--format json` for machine-readable output, `--format html` for a standalone page, `--format sarif` for code scanning, or `--format text` for a compact terminal summary. The initial release detects changed SQL models (and models whose columns or tests changed only in schema YAML), extracts dbt `ref()` dependencies, traces model-level downstream impact, and checks for missing tests, documentation, and `SELECT *`.

Dashboard impact (`DCR-014`) uses the dbt `exposures:` already declared in your schema YAML; a `metadata/dashboards.json` file mapping dashboards to models can add dashboards that are not modelled as exposures.

Lineage is read from `ref()` calls in the SQL by default. For exact lineage, including dynamic refs, package models and versioned models, pass the manifest dbt writes when it parses or compiles the project:

```bash
dbt parse
data-review scan --base main --manifest target/manifest.json
```

The path is relative to the current directory. Models missing from the manifest (for example ones added after it was built) keep their parsed `ref()` lineage, and if the file does not exist the scan warns and falls back to SQL parsing.

## Review commands

```bash
data-review scan --base main --format sarif --fail-on high
data-review explain --base main
data-review propose --base main
```

SARIF output can be uploaded to GitHub code scanning (for example with `github/codeql-action/upload-sarif`); each result points at the model's SQL file relative to the repository root, even when `--project` is a subdirectory.

`explain` uses the already-computed deterministic evidence; it does not call an external model. `propose` creates text-only suggestions and never edits a project.

Exit codes: `0` when the review completed, `2` when `--fail-on` found a finding at or above the chosen severity, and `1` when the review could not run (for example an unknown `--base` revision, a directory outside Git, or invalid JSON in `--config`/`--baseline`); the reason is printed as a single line on stderr.

## Privacy

The MVP is local-only. It reads Git metadata and repository files on your machine; it does not call external services or an LLM.
