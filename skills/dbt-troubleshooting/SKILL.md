---
name: dbt-troubleshooting
description: How to debug dbt problems - which phase fails (parse, compile, run, test), the difference between dbt parse and dbt compile, models resolving the wrong catalog, database or schema, environment and target resolution, wrappers and variables, incremental and snapshot issues, and the artifacts to inspect. Use when a dbt command fails or produces unexpected results in one environment.
---

# dbt Troubleshooting

## When to use

- `dbt parse`, `compile`, `run`, `build` or `test` fails.
- A model reads from or writes to the wrong catalog, database or schema.
- Results differ between QA and PROD.

## Which phase is failing?

| Phase | What happens | Connects to the warehouse? | Typical errors |
|---|---|---|---|
| `dbt parse` | Reads YAML and Jinja, builds the manifest | No | YAML syntax, unknown `ref`/`source`, duplicate names, Jinja syntax |
| `dbt compile` | Renders SQL for selected nodes | Yes (introspection, `run_query`, ephemeral models) | Macro errors, missing relations, permissions, wrong target |
| `dbt run` / `build` | Executes SQL in the warehouse | Yes | SQL errors, permissions, contracts, timeouts |
| `dbt test` | Runs data and unit tests | Yes | Test failures (data problems, not code) |

If `parse` passes and `compile` fails, look at macros and connectivity. If `compile` passes and `run` fails, look at the compiled SQL and the warehouse.

## Where did the catalog or schema come from?

Resolution order to check, from most specific to least:

1. Model config in the SQL file: `{{ config(database=..., schema=...) }}`.
2. Properties YAML for the model.
3. `dbt_project.yml` folder configs (`+database`, `+schema`).
4. Overrides of `generate_database_name` / `generate_schema_name` in `macros/` (see `dbt-macros`).
5. The active **target** (`target.name`, `target.database` / `catalog`, `target.schema`), selected with `--target` or the `DBT_TARGET` environment variable, or the profile default.
6. `var()` and `env_var()` values passed by the caller: CLI `--vars`, wrapper scripts, orchestrator task parameters, CI variables.

Wrappers (scripts or notebooks that call dbt) often set targets, variables or dates. Read the wrapper and the orchestrator task that calls it before assuming dbt itself is wrong.

## Commands that help

```bash
dbt debug --target qa                       # which profile, target and connection
dbt ls --select my_model --output json      # resolved config for a node
dbt compile --select my_model --target qa   # look at target/compiled/... for the rendered SQL
dbt build --select my_model+ --target qa    # model and its children, in QA
```

Inside the warehouse, confirm the context the job really used:

```sql
SELECT current_catalog(), current_schema();     -- Databricks
SELECT @@project_id;                              -- BigQuery
SELECT CURRENT_DATABASE(), CURRENT_SCHEMA();     -- Snowflake
```

## Artifacts to inspect

| File | Shows |
|---|---|
| `target/manifest.json` | Every node with its resolved database, schema, config and dependencies |
| `target/compiled/` | SQL after Jinja rendering |
| `target/run/` | SQL actually executed (with DDL/DML wrappers) |
| `target/run_results.json` | Status, timing and messages per node |
| `logs/dbt.log` | Full debug log, including queries |

## Common problems

| Symptom | Likely cause | Check |
|---|---|---|
| Model written to a PROD catalog from QA | Target or variable not set by the wrapper; hard-coded `database` | Compiled SQL, wrapper parameters, `dbt debug` |
| Works locally, fails in the job | Different target, profile or environment variables in the job | Job parameters, CI variables |
| Incremental model duplicates rows | `unique_key` missing or source not unique | Key uniqueness on the source query |
| Incremental model misses rows | No lookback, or filter on the wrong column | `is_incremental()` block |
| Snapshot creates too many versions | `check` strategy on columns that change every load | Snapshot `check_cols` |
| `Compilation Error ... depends on a node named X which was not found` | Typo, disabled model, or package not installed | `dbt ls`, `dbt deps` |

## Checklist

- [ ] Failing phase identified (parse, compile, run, test).
- [ ] Active target and variables confirmed for the failing environment.
- [ ] Compiled SQL read for the failing model.
- [ ] Wrapper and orchestrator parameters checked.
- [ ] Fix validated with `dbt build --select <model>+` in QA.

## References

- dbt commands: https://docs.getdbt.com/reference/dbt-commands
- dbt artifacts: https://docs.getdbt.com/reference/artifacts/dbt-artifacts
