# Data Change Review Agent

Local-first impact reviews for dbt and SQL changes. It reads repository files and Git history, then reports downstream model impact and deterministic review findings. It never connects to a warehouse or changes project files.

## Quick start

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -e '.[dev]'
data-review scan --base main --project /path/to/dbt-project --output artifacts/review.md
```

Use `--format json` for machine-readable output. The initial release detects changed SQL models, extracts dbt `ref()` dependencies, traces model-level downstream impact, and checks for missing tests, documentation, and `SELECT *`.

## Privacy

The MVP is local-only. It reads Git metadata and repository files on your machine; it does not call external services or an LLM.
