# Hooks

Automatic guardrails that run around the assistant's tool calls once the plugin is installed. They are configured in [`hooks.json`](hooks.json) and written in Python (standard library only).

| Hook | When | What it does |
|---|---|---|
| [`guard_production_sql.py`](scripts/guard_production_sql.py) | Before `Bash` and MCP tool calls | Asks you to confirm destructive operations on production |
| [`detect_secrets.py`](scripts/detect_secrets.py) | Before `Write`, `Edit`, `MultiEdit`, `NotebookEdit` and `Bash` | Blocks credentials; asks about hard-coded passwords |
| [`lint_after_edit.py`](scripts/lint_after_edit.py) | After `Write`, `Edit` and `MultiEdit` | Runs `ruff` on Python and `sqlfluff` on SQL and reports problems to the assistant |

## Production guard

A tool call is stopped for confirmation when it has **both**:

1. **A destructive operation**:
   - SQL: `DROP`, `TRUNCATE`, `DELETE`, `UPDATE`, `MERGE`, `INSERT OVERWRITE`, `REPLACE WHERE`, `CREATE OR REPLACE TABLE/SCHEMA`, `ALTER ... DROP/RENAME`, `RESTORE`, `VACUUM`, `GRANT`/`REVOKE`. In a Bash command, SQL counts only when a client that can run it is called (`bq`, `snowsql`, `snow`, `databricks`, `psql`, `spark-sql`, `dbt`, `python`, `curl`...), so searching code for `DELETE FROM` is not stopped. The `.sql` files passed to the client are read too.
   - Commands: `bq rm`, `bq load --replace`, `gcloud storage rm`, `gsutil rm`, `databricks fs rm`, `databricks <resource> delete`, `databricks bundle deploy/run/destroy`, `dbt run/build/seed/snapshot/run-operation`, `terraform apply/destroy`, `aws s3 rm/rb`, `az storage ... delete`, `airflow dags delete`, `airflow tasks clear`.
2. **A reference to production**: `prod`, `prd` or `production` as a word or part of a name (`prod_sales`, `-t prod`, `envs/production`), not inside another word (`product` is fine). Set `DE_AGENTS_PROD_PATTERN` if your production has another name.

Reading production (`SELECT`, `DESCRIBE`, `bundle validate`) is never stopped.

## Secret detection

- **Blocked**: AWS access key IDs, private key blocks, Databricks access tokens, GitHub and Slack tokens, Google API keys, Azure storage account keys and SAS signatures.
- **Asked**: hard-coded `password`, `secret`, `api_key`, `access_key`, `client_secret`... assignments and passwords inside connection URLs.
- **Not flagged**: references and placeholders such as `${DB_PASSWORD}`, `{{ env_var('DB_PASSWORD') }}`, `dbutils.secrets.get(...)`, `os.environ[...]`, `<password>`, `changeme`.

The message names the rule, the file and the line, with the value masked; it never repeats the secret.

## Lint after edits

- `.py`: `ruff check`, if `ruff` is on the `PATH`. Your project's ruff configuration applies.
- `.sql`: `sqlfluff lint`, if `sqlfluff` is on the `PATH` **and** the project has a sqlfluff configuration (`.sqlfluff`, or a sqlfluff section in `pyproject.toml`, `setup.cfg` or `tox.ini`), since sqlfluff needs at least the dialect. dbt projects that use the dbt templater need dbt installed as well.

Problems go back to the assistant next to the tool result, with the instruction to fix those introduced by the edit. Nothing is changed automatically, and a missing linter is not an error.

## Settings

Set these environment variables in your shell, or under `env` in your assistant's settings file:

| Variable | Values | Default |
|---|---|---|
| `DE_AGENTS_SQL_GUARD` | `ask`, `deny` (block and let a person run it), `off` | `ask` |
| `DE_AGENTS_SQL_GUARD_SCOPE` | `prod`, `all` (every environment) | `prod` |
| `DE_AGENTS_PROD_PATTERN` | regular expression that identifies production | `prod`, `prd`, `production` |
| `DE_AGENTS_SECRET_GUARD` | `on`, `ask` (never block), `off` | `on` |
| `DE_AGENTS_LINT` | `on`, `off` | `on` |
| `DE_AGENTS_LINT_TIMEOUT` | seconds | `60` |

## Requirements

- Python 3 (`python3`, `python`, or `py` on Windows). Without it the hooks are skipped, not failed.
- A POSIX `sh` (Git Bash on Windows, where hooks run through it).
- Optional: `ruff`, `sqlfluff`.

## Limitations

These are guardrails, not a security boundary:

- Production is recognized by name. A command that reaches production through a default profile or connection without naming it is not detected; set `DE_AGENTS_SQL_GUARD_SCOPE=all` if that is how your setup works.
- SQL built at run time inside Python or notebooks run by a script is not inspected.
- Secret detection covers common formats only. Keep the secret scan in CI, and keep real credentials in a secret manager.
- Permissions still matter: give the identities the assistant uses no write access to production at all, where possible.

## Testing

```bash
python -m unittest tests.test_hooks -v
```

To try a hook by hand, pipe a tool call to it:

```bash
echo '{"tool_name": "Bash", "tool_input": {"command": "databricks bundle destroy -t prod"}}' \
  | sh hooks/run-python.sh hooks/scripts/guard_production_sql.py
```
