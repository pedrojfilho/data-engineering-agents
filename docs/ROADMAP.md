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

## Phase 2: Operate & communicate ✅
- Agents: `dataops-sre` (failures from errors, stack traces and logs; symptoms vs root cause; incidents; automation of operational work) and `tech-writer` (ticket comments, PR descriptions, notices, reports and status updates in English or Portuguese)
- Skills: `databricks-troubleshooting`, `log-analysis` (Azure Log Analytics KQL, Cloud Logging, Airflow logs, known-error catalog), `incident-management`, `environment-comparison` (schema, freshness, rows per day, keys, Delta and time-travel history), `release-management` (deployment order, QA validation, rollback), `technical-communication`
- Commands: `/de-investigate`, `/de-compare-envs`, `/de-release-checklist`, `/de-write`

## Phase 3: Fixtures and evals ✅
- Six synthetic projects with planted issues and decoys, each with an `expected.yaml` answer key (28 planted issues):
  - `pyspark-skew-collect`: `collect()` to the driver, skewed join on NULL keys, Python UDF, overwrite erasing history
  - `join-fanout-scd2`: SCD2 join without validity interval, fan-out across one-to-many joins, outer join cancelled in `WHERE`
  - `dbt-incremental-schema`: merge without `unique_key`, late data lost, `generate_schema_name` writing dev into prod, hard-coded prod source
  - `airflow-env-dependencies`: job name hard-coded to PROD, time-based dependency, unintended catchup, job scheduled twice
  - `permissions-overgrant`: over-permissive Unity Catalog grants, PII to all users, BigQuery basic roles, service account keys
  - `data-vault-hash-mismatch`: hash keys computed differently on BigQuery and Databricks
- Eval runner (`evals/run_eval.py`): runs an agent on a fixture with read-only tools and scores **recall** and **false positives**
- Fixture validation and scorer tests in CI
- Targets: recall ≥ 80%, ≤ 2 false positives per review

## Phase 4: More coverage ✅
- ✅ Fixtures for the agents without one yet: `architecture-layer-violations` (`data-architect`), `cicd-bundle-deployment` (`platform-engineer`), `incident-wrong-catalog` (`dataops-sre`), `communication-drafts` (`tech-writer`); an issue may now list several files, and a fixture may carry the request a user would make (such as investigating an incident)
- ✅ Agents: `spark-performance-tuner`, `finops-optimizer`, `streaming-engineer`, each with a fixture (`spark-pruning-small-files`, `databricks-cost-waste`, `streaming-state-checkpoints`), and the `/de-optimize` command
- ✅ Skills: `snowflake-patterns`, `microsoft-fabric`, `aws-data-platform` (S3, Glue, Athena, Redshift, Lake Formation), `semantic-layer`; Fabric and AWS added to `platform-equivalents`
- ✅ Skills: `spark-performance-tuning`, `cost-optimization`, `streaming-patterns`
- ✅ Hooks: production guard for destructive SQL and commands, secret detection, `ruff`/`sqlfluff` after edits

## Phase 5: Real-world pilot and launch (in progress)
- ✅ First eval baseline with Sonnet, published in [`evals/BASELINE.md`](../evals/BASELINE.md); the runner gained parallel runs, cost reporting, duplicates and `--rescore`
- Baselines for Haiku and Opus, repeated runs to measure the spread, and harder fixtures
- ✅ Rules: opt-in team conventions for `.claude/rules/` (naming, layers, environments and deployment, data quality, security and privacy; SQL, PySpark and dbt style scoped to their files), validated in CI
- Use in day-to-day work, tune prompts and skills from real misses and false positives
- Public marketplace release, docs in EN and PT, demo
