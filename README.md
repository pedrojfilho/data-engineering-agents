# data-engineering-agents

**A team of AI agents, skills and guardrails for Data Engineering.**

Plug a senior data team into your AI coding assistant (Claude Code first, other harnesses later): an architect, a platform engineer, senior data engineers, a data quality engineer, a governance & security specialist and more. They help you design, review and operate **pipelines, ETL/ELT, data validation, permissions, performance and cost** on the modern data stack.

> 🚧 **Status: Phase 0 (foundation).** Agents and skills are being added in the next phases. See the [roadmap](docs/ROADMAP.md). Contributions are welcome!

## Why

Generic coding agents know Python and SQL, but they don't think like a data engineer: idempotency, incremental loads, late-arriving data, skew, small files, grants, PII, lineage, cost per job. This project packages that experience as reusable agents and skills.

## Focus stack

Databricks · Delta Lake · Unity Catalog · Spark/PySpark · dbt · Airflow · Azure DevOps · Azure / AWS · Terraform · SQL

## The team (planned)

| Agent | Role |
|---|---|
| `data-architect` | Lakehouse design, medallion layers, dimensional modeling, ADRs |
| `platform-engineer` | Workspaces, compute, Asset Bundles, Terraform, CI/CD, environments |
| `senior-data-engineer` | Ingestion & ETL: incremental loads, idempotency, MERGE, SCD2 |
| `spark-performance-tuner` | Skew, partitioning, AQE, clustering, small files |
| `dbt-reviewer` | Models, materializations, tests, incremental strategies |
| `airflow-reviewer` | DAG design, retries, sensors, idempotency, backfills |
| `data-quality-engineer` | Validations, data contracts, expectations |
| `governance-security` | Unity Catalog grants, least privilege, PII, secrets |
| `dataops-sre` | Incidents, observability, runbooks, failure triage |
| `finops-optimizer` | Compute sizing, idle jobs, cost per pipeline |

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
docs/             roadmap, templates and guides
scripts/          repository tooling (structure validation)
tests/            tests for the tooling
```

## Installation (once agents are released)

```bash
/plugin marketplace add pedrojfilho/data-engineering-agents
/plugin install data-engineering-agents@data-engineering-agents
```

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md). Start from the templates in [`docs/templates`](docs/templates) and run the validator before opening a PR:

```bash
python scripts/validate_structure.py
```

## License

[MIT](LICENSE) © Pedro Filho
