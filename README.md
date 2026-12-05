# data-engineering-agents

**A team of AI agents, skills and guardrails for Data Engineering.**

Plug a senior data team into your AI coding assistant (Claude Code first, other harnesses later): an architect, a platform engineer, senior data engineers, a data quality engineer, a governance & security specialist and more. They help you design, review and operate **pipelines, ETL/ELT, data validation, permissions, performance and cost** on the modern data stack.

> 🚧 **Status: Phase 1 (MVP team).** 4 agents, 6 skills and 2 commands are available. More are coming; see the [roadmap](docs/ROADMAP.md). Contributions are welcome!

## Why

Generic coding agents know Python and SQL, but they don't think like a data engineer: idempotency, incremental loads, late-arriving data, skew, small files, grants, PII, lineage, cost per job. This project packages that experience as reusable agents and skills.

## Focus stack

Databricks · Delta Lake · Unity Catalog · Spark/PySpark · dbt · Airflow · Azure DevOps · Azure / AWS · Terraform · SQL

## The team

| Agent | Role | Status |
|---|---|---|
| `senior-data-engineer` | Ingestion & ETL: incremental loads, idempotency, MERGE, SCD2 | ✅ available |
| `data-quality-engineer` | Validations, data contracts, expectations | ✅ available |
| `governance-security` | Unity Catalog grants, least privilege, PII, secrets | ✅ available |
| `platform-engineer` | Workspaces, compute, Asset Bundles, CI/CD, environments | ✅ available |
| `data-architect` | Lakehouse design, medallion layers, dimensional modeling, ADRs | planned |
| `spark-performance-tuner` | Skew, partitioning, AQE, clustering, small files | planned |
| `dbt-reviewer` | Models, materializations, tests, incremental strategies | planned |
| `airflow-reviewer` | DAG design, retries, sensors, idempotency, backfills | planned |
| `dataops-sre` | Incidents, observability, runbooks, failure triage | planned |
| `finops-optimizer` | Compute sizing, idle jobs, cost per pipeline | planned |

## Skills

`medallion-architecture` · `incremental-loading` · `data-quality-checks` · `unity-catalog-permissions` · `databricks-asset-bundles` · `azure-devops-yaml-pipelines`

## Commands

| Command | What it does |
|---|---|
| `/de-review-pipeline [path]` | Runs the engineer, quality, security and platform agents in parallel and returns one prioritized report |
| `/de-validate [table or model]` | Proposes data quality checks, ready to paste in your framework (dbt, SQL, expectations) |

## Repository layout

```
.claude-plugin/   plugin + marketplace manifests
agents/           the specialist agents (one Markdown file each)
skills/           reusable knowledge: patterns and checklists (skills/<name>/SKILL.md)
commands/         slash commands that orchestrate agents (/de-*)
hooks/            automatic guardrails (e.g. block DROP on prod)
rules/            shared conventions (naming, layers, SQL style)
fixtures/         synthetic sample projects with planted issues
evals/            automated tests that measure each agent against fixtures
docs/             roadmap and guides
scripts/          repository tooling (structure validation)
tests/            tests for the tooling
```

## Installation

```bash
/plugin marketplace add pedrojfilho/data-engineering-agents
/plugin install data-engineering-agents@data-engineering-agents
```

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md) and run the validator before opening a PR:

```bash
python scripts/validate_structure.py
```

## License

[MIT](LICENSE) © Pedro Filho
