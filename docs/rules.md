# Built-in rules

<!-- Rendered from src/data_review/registry.py by `make docs`; edit the registry, not this file. -->

Every finding carries evidence and a recommendation. The risk score adds a weight per finding (warning 7, high 20, critical 40) plus 5 per impacted downstream model (at most 30), capped at 100; 70 or more is HIGH and 30 or more is MEDIUM.

Disable a rule with `disabled_rules` in `config.json`, or accept a known finding for one model in a baseline file.

| Rule | Severity | Title |
|---|---|---|
| [`DCR-001`](#dcr-001) | high | Documented columns removed |
| [`DCR-002`](#dcr-002) | critical | Deleted model is still referenced |
| [`DCR-004`](#dcr-004) | warning | Changed model has no tests |
| [`DCR-005`](#dcr-005) | warning | Columns lack documentation |
| [`DCR-006`](#dcr-006) | warning | SELECT * detected |
| [`DCR-011`](#dcr-011) | critical | Required contract column removed |
| [`DCR-012`](#dcr-012) | high | Contracted column data type changed |
| [`DCR-013`](#dcr-013) | high | Breaking schema change lacks migration note |
| [`DCR-014`](#dcr-014) | warning | Dashboard dependencies affected |
| [`DCR-015`](#dcr-015) | high | Potential PII columns added |

## DCR-001

**Documented columns removed** (severity: high)

A column documented in schema YAML at the base revision is no longer documented on the branch. Downstream models, dashboards and ad-hoc queries that select it will fail or silently lose data.

## DCR-002

**Deleted model is still referenced** (severity: critical)

A changed model was deleted or renamed while other models still `ref()` it under its old name, so the project no longer compiles. Renames detected by Git are named in the evidence.

## DCR-004

**Changed model has no tests** (severity: warning)

A changed model documents columns but declares no tests. Tests under `tests:` or `data_tests:`, on the model or on any column, including package tests such as `dbt_utils.*`, all count.

## DCR-005

**Columns lack documentation** (severity: warning)

A changed model documents columns in schema YAML without a `description`.

## DCR-006

**SELECT * detected** (severity: warning)

A changed model selects `*` (including `SELECT DISTINCT *` and qualified `alias.*` items), so upstream schema changes flow through unreviewed. `count(*)` and `exists (select * ...)` are not flagged.

## DCR-011

**Required contract column removed** (severity: critical)

A removed column is listed in `required_columns` of the model's data contract (`data_contracts/<model>.json`), or belonged to the model's enforced dbt contract (`config: {contract: {enforced: true}}`) at the base revision.

## DCR-012

**Contracted column data type changed** (severity: high)

The model has an enforced dbt contract (`config: {contract: {enforced: true}}`) at the base or on the branch, and the declared `data_type` of an existing column changed. Comparison ignores case and whitespace, so `VARCHAR(10)` equals `varchar( 10 )`, but aliases such as `int` and `integer` are reported.

## DCR-013

**Breaking schema change lacks migration note** (severity: high)

Columns were removed but there is no migration note at `<migration_notes_dir>/<model>.md` (default `migrations/`) describing consumers, rollout and rollback.

## DCR-014

**Dashboard dependencies affected** (severity: warning)

Dashboards depend on the changed model or one of its downstream models. Dependencies come from dbt `exposures:` (`depends_on: [ref(...)]`, any exposure type) and the optional `dashboard_metadata` JSON file.

## DCR-015

**Potential PII columns added** (severity: high)

A column whose name suggests personal data (for example email, phone, address, date of birth or SSN) was added. The match is a heuristic prompt for classification, not a compliance decision.
