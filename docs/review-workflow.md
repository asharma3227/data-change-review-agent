# Review workflow

Run `data-review scan --base main` on a feature branch. Store temporary accepted findings in a baseline JSON file only when the risk is understood and tracked elsewhere. Configure local paths and explicitly disabled rules in `config.json`.

For breaking schema changes, add a migration note at `migrations/<model>.md` (or under the directory set by `migration_notes_dir` in `config.json`). It should cover affected consumers, rollout steps, validation, rollback, and an owner.
