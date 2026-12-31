# Built-in rules

- `DCR-002` (critical): a changed model was deleted or renamed while other models still `ref()` it under its old name.
- `DCR-004`: a documented changed model has no tests. Tests declared under `tests:` or `data_tests:`, on the model or on any column, all count.
- `DCR-005`: a documented column has no description.
- `DCR-006`: a model contains `SELECT *`, including `SELECT DISTINCT *` and qualified `alias.*` items. `count(*)` and `exists (select * ...)` are not flagged.

Findings contain evidence and a recommendation. Scores are deterministic and exposed in every JSON and Markdown report.
