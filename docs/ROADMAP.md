# Roadmap

## Phase 0: Foundation ✅
- Plugin and marketplace manifests
- Repository layout, license, contributing guide
- Structure validator + CI (with secret scanning)

## Phase 1: Design & build team ✅
- Six-step working method and project context (`DATA_PLATFORM.md`, `/de-init-context`)
- Agents: `data-architect`, `data-modeler`, `senior-data-engineer`, `dbt-engineer`, `orchestration-engineer`, `data-quality-engineer`, `governance-security`, `platform-engineer`
- Skills: architecture and modeling (medallion, dimensional, Data Vault, data products), engineering (incremental loading, join integrity, data quality), dbt (structure, macros, troubleshooting), orchestration (Airflow, lineage), platforms (Databricks, BigQuery, Snowflake equivalents, Unity Catalog, bundles, Azure DevOps)
- Commands: `/de-review-pipeline`, `/de-architecture-review`, `/de-review-dbt`, `/de-check-joins`, `/de-validate-orchestration`, `/de-validate`, `/de-init-context`

## Phase 2: Operate & communicate
- `dataops-sre` agent: investigate job, pipeline and access failures from errors, stack traces and logs; separate symptoms from root cause; incident patterns and automation
- Environment validation: compare tables between environments (schema, counts, keys, history), Delta / time-travel history, freshness; classify expected differences vs real problems; `/de-compare-envs`
- Release management: pre-PR validation, deployment checklists, release dependencies, rollback procedures; `/de-release-checklist`
- `tech-writer` agent: ticket comments, PR descriptions, investigation reports and stakeholder messages (Portuguese or English)
- `/de-investigate`: entry point that routes a problem to the right agents using the working method
- Skills: log analysis (Azure Log Analytics KQL, Cloud Logging, Databricks system tables), environment comparison, release checklists

## Phase 3: Fixtures and evals
- Synthetic projects with planted issues, each with an `expected.yaml` answer key:
  - PySpark job with skew and `collect()`
  - Join fan-out and SCD2 join without validity interval
  - dbt incremental model without `unique_key`; `generate_schema_name` writing dev into prod
  - Airflow DAG with a time-based dependency and a job name that differs per environment
  - Over-permissive Unity Catalog grants; BigQuery basic roles
  - Data Vault hash computed differently on BigQuery and Databricks
- Eval runner: runs an agent on a fixture and scores **recall** (issues found) and **false positives**
- Targets: recall ≥ 80%, ≤ 2 false positives per review

## Phase 4: More coverage
- Agents: `spark-performance-tuner`, `finops-optimizer`, `streaming-engineer`
- Skills: Snowflake patterns, Microsoft Fabric, AWS (Glue, Redshift, Athena), semantic layer, streaming
- Hooks: guard destructive SQL on production targets, secret detection, `sqlfluff`/`ruff` after edits

## Phase 5: Real-world pilot and launch
- Use in day-to-day work, tune prompts from real misses and false positives
- Public marketplace release, docs in EN and PT, demo
