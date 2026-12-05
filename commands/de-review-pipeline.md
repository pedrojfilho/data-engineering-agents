---
description: Full multi-agent review of a data pipeline - correctness, joins, data quality, modeling, dbt, orchestration, security and deployment - consolidated into one prioritized report.
argument-hint: "[path to the pipeline, job, DAG or project folder]"
---

# Review a data pipeline

Target: $ARGUMENTS (if empty, use the files changed on the current branch compared with `main`; if there are none, ask which pipeline to review).

## Steps

1. **Context.** Read `DATA_PLATFORM.md` if it exists. List the files that make up the pipeline: SQL, notebooks, Python/PySpark, dbt models and YAML, DAGs and their config, job or bundle definitions, CI/CD files, grants. Summarize in 3 to 5 lines what the pipeline does (sources → layers → targets, platform, orchestrator, schedule).

2. **Review in parallel.** Launch these agents at the same time, each with the context summary and the file list:
   - `senior-data-engineer`: correctness, idempotency, incremental logic, joins, performance.
   - `data-quality-engineer`: grain, keys, join cardinality and missing validations.
   - `governance-security`: grants, secrets and sensitive data.
   - `data-modeler`: only if tables or marts are created or changed.
   - `dbt-engineer`: only if dbt files are in scope.
   - `orchestration-engineer`: only if DAGs, jobs or schedules are in scope.
   - `platform-engineer`: only if bundles, infrastructure or CI/CD files are in scope.
   - `streaming-engineer`: only if the pipeline has streaming jobs (Structured Streaming, Auto Loader, Kafka, Kinesis, Pub/Sub...).
   - `spark-performance-tuner`: only if Spark code is in scope and the pipeline is large or slow.
   - `finops-optimizer`: only if compute, schedules or warehouse definitions are in scope.

3. **Consolidate.** Merge the findings into one report:
   - Remove duplicates (keep the most specific one).
   - Sort by severity: critical → high → medium → low.
   - Keep each finding as: severity, where (`file:line`), problem, fix.

## Report format

```
## Pipeline review: <name>

**Summary**: <what the pipeline does, in 2 lines>
**Verdict**: ready | ready with fixes | not ready

### Critical / High
...
### Medium / Low
...
### Missing data quality checks
...
### What is already good
...
### Top 3 actions
1. ...
```

Do not change any file during the review. Offer to apply the fixes after the report.
