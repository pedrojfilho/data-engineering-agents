# Rules

Shared data engineering conventions as **opt-in project rules**: naming, layers, SQL and PySpark style, dbt, environments, data quality, security. They are defaults for a team to adopt and adapt, not facts about any project.

Claude Code loads every Markdown file under a project's `.claude/rules/` folder. Rules without `paths` load at the start of every session; rules with `paths` load only when Claude reads or edits a matching file. A plugin cannot install rules, so each team copies the ones it wants.

| Rule | Loads | Covers |
|---|---|---|
| [`naming.md`](naming.md) | always | Catalogs and schemas per environment, tables and models, columns, jobs and DAGs |
| [`layers.md`](layers.md) | always | What bronze, silver and gold hold; who reads what; one definition per metric |
| [`environments-and-deployment.md`](environments-and-deployment.md) | always | Environment separation, promotion through CI/CD, identities, changes in PROD |
| [`data-quality.md`](data-quality.md) | always | Grain, keys, freshness, reconciliation, rejected rows |
| [`security-and-privacy.md`](security-and-privacy.md) | always | Secrets, grants, personal data |
| [`sql-style.md`](sql-style.md) | `**/*.sql` | CTE structure, joins, expressions, no hard-coded environments |
| [`pyspark.md`](pyspark.md) | `**/*.py` | Driver-side collections, UDFs, pruning, idempotent writes, parameters, streaming |
| [`dbt.md`](dbt.md) | dbt models, macros, snapshots, `dbt_project.yml` | Staging, `ref`/`source`, incremental models, tests and documentation |

## Install

From the root of your project, with a copy of this repository in `<path>`:

```bash
mkdir -p .claude/rules/data-engineering
cp <path>/rules/*.md .claude/rules/data-engineering/
rm .claude/rules/data-engineering/README.md
```

```powershell
New-Item -ItemType Directory -Force .claude\rules\data-engineering
Copy-Item <path>\rules\*.md .claude\rules\data-engineering\ -Exclude README.md
```

Copy only the rules you want, then commit them so the whole team shares them. For rules that should follow you across projects, use `~/.claude/rules/` instead.

## Adapt

- **Edit the rules to match your team.** They are short on purpose; change prefixes, case, layer names or thresholds, and delete what does not apply.
- **Keep them consistent with `DATA_PLATFORM.md`.** The rules say *how the team works*; `DATA_PLATFORM.md` says *what this project is* (platform, environments, names, procedures). Agents treat both as project context. When a rule and the project disagree, they follow what the project already does and point out the difference.
- **Keep user and project rules consistent.** Claude Code does not make one override the other.
- **Enforce what a tool can check**: `sqlfluff` for SQL style, `ruff` for Python, dbt tests for data quality. The plugin's lint hook runs them after edits when the project has a configuration.

## Rules and the rest of the plugin

| Rules | Skills | Agents |
|---|---|---|
| Short conventions a team adopts | Reference knowledge loaded when relevant | Specialists that apply both to a task |
| Live in your project, edited by your team | Live in the plugin | Live in the plugin |
