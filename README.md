# data-engineering-agents

**A team of AI agents, skills and guardrails for Data Engineering.**

Plug a senior data team into your AI coding assistant: an architect, a data modeler, senior data engineers, a dbt engineer, an orchestration engineer, a data quality engineer, a governance & security specialist, a platform engineer, a Spark performance tuner, a FinOps optimizer, a streaming engineer, a DataOps / SRE engineer and a technical writer. They help you design, build, review, operate and debug **pipelines, ETL/ELT, data models, data quality, orchestration, permissions, releases, incidents, performance and cost**, on the platform you actually use, and write the tickets, PR descriptions and reports about it.

> 🚧 **Status: Phase 5 in progress.** 13 agents, 32 skills, 12 commands, 3 guardrail hooks and 8 opt-in team rules; every agent is measured by at least one of 13 synthetic fixtures with 67 planted issues. First [eval baseline](evals/BASELINE.md) with Sonnet: 100% of the planted issues found, 14 of 15 runs within the false-positive target. A real-world pilot is next; see the [roadmap](docs/ROADMAP.md). Contributions are welcome!

## Why

Generic coding agents know Python and SQL, but they don't think like a data engineer: grain, idempotency, incremental loads, late-arriving data, join fan-out, SCD history, cross-DAG dependencies, lineage, grants, PII, cost per query. This project packages that experience as reusable agents and skills.

## How the agents work

They are not chatbots that explain concepts. Every agent follows the same [six-step method](skills/working-method/SKILL.md):

1. **Context**: project, environment, component, goal, expected vs actual behaviour.
2. **Investigate**: code, YAML, logs, SQL, configuration and error messages.
3. **Probable cause**: ranked hypotheses, evidence, and the command that confirms each.
4. **Solution**: corrected code, explanation and impact.
5. **Validation**: tests, expected results, checks in QA before PROD.
6. **Document**: ready-to-paste ticket comments, PR descriptions and reports.

And they **never invent your project's conventions**. They read a `DATA_PLATFORM.md` file in your repository (stack, environments, naming, wrappers, procedures) and the repository itself, and ask when something is missing. Run `/de-init-context` to draft that file.

## Coverage

| Area | Covered |
|---|---|
| Platforms | Databricks, Google Cloud (BigQuery), Snowflake, Microsoft Fabric, AWS (S3, Glue, Athena, Redshift) |
| Architecture | Medallion and its variants, data products / data mesh, layers and environments |
| Data modeling | Kimball (star, snowflake), one big table, Data Vault 2.0, normalized, semantic layer and metrics |
| Transformation | dbt (layers, incremental, snapshots, macros, tests, contracts, troubleshooting), SQL, PySpark |
| Streaming | Spark Structured Streaming, Auto Loader, Kafka, Kinesis, Pub/Sub, checkpoints, watermarks, idempotent sinks |
| Orchestration | Airflow (open source, Astronomer, Cloud Composer), Databricks Lakeflow Jobs, dependencies and lineage |
| Data quality | Profiling, validations, join integrity, reconciliation, data contracts |
| Governance | Unity Catalog, BigQuery IAM, Snowflake RBAC, PII, secrets, access errors |
| Delivery | Databricks Asset Bundles, Terraform, Azure DevOps, GitHub Actions, Cloud Build, release plans and rollback |
| Operations | Troubleshooting from errors and logs (Databricks, Airflow, Log Analytics KQL, Cloud Logging), incidents, QA vs PROD comparison, automation of recurring checks |
| Performance & cost | Spark tuning (skew, spill, shuffles, pruning, small files), warehouse sizing, FinOps (billing data, waste, tags, budgets) |
| Communication | Ticket comments, PR descriptions, deployment notices, reports and status updates in English, Portuguese (Portugal) or Portuguese (Brazil) |

## Agents

| Agent | Role |
|---|---|
| `data-architect` | Architecture reviews and designs; finds structural problems; target architecture, ADRs, roadmap |
| `data-modeler` | Dimensional, Data Vault and OBT models: grain, keys, facts, dimensions, SCD |
| `senior-data-engineer` | Ingestion & ETL in SQL/PySpark: correctness, idempotency, incremental loads, joins, performance |
| `dbt-engineer` | Builds, reviews and debugs dbt projects: models, macros, tests, environments, parse/compile/run errors |
| `orchestration-engineer` | DAGs and jobs: parameters, environment references, dependencies, lineage, pre-deployment checks |
| `data-quality-engineer` | Profiling, validations, join cardinality, reconciliation, data contracts |
| `governance-security` | Least privilege, service identities, PII, secrets, diagnosing access errors |
| `platform-engineer` | Infrastructure as code, bundles, CI/CD, environment promotion, compute sizing |
| `dataops-sre` | Investigates failures from errors, stack traces and logs; incidents; QA vs PROD differences; automation of operational work |
| `spark-performance-tuner` | Slow or out-of-memory Spark jobs: skew, spill, shuffles, broadcasts, pruning, small files, cluster sizing |
| `finops-optimizer` | Where the money goes and how to spend less: idle compute, schedules, full rebuilds, tags, budgets |
| `streaming-engineer` | Streaming pipelines: checkpoints, watermarks and state, triggers, idempotent sinks, lag |
| `tech-writer` | Ticket comments, PR descriptions, deployment notices, reports and status updates, in English or Portuguese |

## Commands

| Command | What it does |
|---|---|
| `/de-init-context` | Drafts `DATA_PLATFORM.md` from your repository, marking unknowns as `TO CONFIRM` |
| `/de-review-pipeline [path]` | Multi-agent review of a pipeline, consolidated into one prioritized report |
| `/de-architecture-review [scope]` | Architecture findings, target architecture, decisions and roadmap |
| `/de-review-dbt [scope]` | dbt project or models review, with missing tests ready to paste |
| `/de-check-joins [query or model]` | Join-by-join analysis with validation queries in your dialect |
| `/de-validate-orchestration [dag] [env]` | Dependency map and pre-deployment checklist for QA or PROD |
| `/de-validate [table or model]` | Data quality checks ready to paste in your framework |
| `/de-investigate [problem]` | Routes a failure to the right agent; hypotheses, root cause, fix, validation and ticket comment |
| `/de-compare-envs [tables] [env A] [env B]` | Schema, freshness, rows per day, keys and history between environments, with a report |
| `/de-release-checklist [branch or PR] [env]` | Deployment order, QA validation, post-deployment checks, rollback and communication |
| `/de-optimize [scope] [goal]` | Performance and cost review with actions ranked by gain, effort and risk |
| `/de-write [type] [language] [notes]` | Ticket comments, PR descriptions, notices and reports, ready to paste |

## Skills

| Group | Skills |
|---|---|
| Method | `working-method`, `project-context` |
| Architecture & modeling | `medallion-architecture`, `dimensional-modeling`, `data-vault-modeling`, `data-products`, `semantic-layer` |
| Engineering | `incremental-loading`, `join-integrity`, `data-quality-checks` |
| dbt | `dbt-project-structure`, `dbt-macros`, `dbt-troubleshooting` |
| Orchestration | `airflow-dag-patterns`, `lineage-and-dependencies` |
| Platforms | `platform-equivalents`, `bigquery-patterns`, `snowflake-patterns`, `microsoft-fabric`, `aws-data-platform`, `unity-catalog-permissions`, `databricks-asset-bundles`, `azure-devops-yaml-pipelines` |
| Operations | `databricks-troubleshooting`, `log-analysis`, `incident-management`, `environment-comparison`, `release-management` |
| Performance, cost & streaming | `spark-performance-tuning`, `cost-optimization`, `streaming-patterns` |
| Communication | `technical-communication` |

## Guardrails

Three hooks run around the assistant's tool calls ([details and settings](hooks/README.md)):

- **Production guard**: asks you to confirm destructive SQL and commands that target production (`DROP`, `DELETE`, `MERGE`, `dbt build --target prod`, `databricks bundle deploy -t prod`, `terraform destroy`...). Reading production is never stopped.
- **Secret detection**: blocks cloud keys, tokens and private keys from being written to files or used in commands, and asks about hard-coded passwords.
- **Lint after edits**: runs `ruff` on Python and `sqlfluff` on SQL (when installed and configured) and reports the problems back to the assistant.

## Team rules

Optional conventions your team can copy into the project's `.claude/rules/` and adapt ([how](rules/README.md)): naming, layers, environments and deployment, data quality, security and privacy, plus SQL, PySpark and dbt style that load only when Claude works on those files. The agents treat them as project context, and follow what the project already does when the two disagree.

## How the agents are tested

Each agent is measured against [fixtures](fixtures/README.md): small synthetic projects with planted issues (join fan-out, SCD2 joins, incremental models losing late data, jobs hard-coded to PROD, over-permissive grants, hash keys that differ between platforms, unsafe deployment pipelines, incident notes that blame the wrong cause, messages that contradict the facts...) and an answer key. The [eval runner](evals/README.md) runs an agent on a fixture and scores **recall** (planted issues found) and **false positives**; the target is recall ≥ 80% with at most 2 false positives. The latest results are in the [baseline](evals/BASELINE.md).

```bash
python evals/run_eval.py --list
python evals/run_eval.py --fixture dbt-incremental-schema --agent dbt-engineer
```

## Installation

```bash
/plugin marketplace add pedrojfilho/data-engineering-agents
/plugin install data-engineering-agents@data-engineering-agents
```

Then, in your data project:

```bash
/de-init-context
```

Optionally, copy the [team rules](rules/README.md) you want into the project's `.claude/rules/` and adapt them.

## Repository layout

```
.claude-plugin/   plugin + marketplace manifests
agents/           the specialist agents (one Markdown file each)
skills/           reusable knowledge: patterns and checklists (skills/<name>/SKILL.md)
commands/         slash commands that orchestrate agents (/de-*)
hooks/            guardrails: production guard, secret detection, lint after edits
rules/            opt-in team conventions to copy into a project's .claude/rules/
fixtures/         synthetic sample projects with planted issues and answer keys
evals/            eval runner and scoring: measures each agent against the fixtures
docs/             roadmap and guides
scripts/          repository tooling (structure and fixture validation)
tests/            tests for the tooling
```

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md) and run the validator before opening a PR:

```bash
pip install -r requirements-dev.txt
python scripts/validate_structure.py
python scripts/validate_fixtures.py
python -m unittest discover -s tests
```

## License

[MIT](LICENSE) © Pedro Filho
