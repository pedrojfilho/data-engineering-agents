# Fixtures

Small synthetic projects with **planted issues**, used by the [evals](../evals/README.md) to measure whether an agent finds real problems without inventing others.

**Never** add real company or client code, names or data. Everything here is invented.

## Layout

```
fixtures/<fixture-name>/
  expected.yaml     answer key: never shown to the agent
  project/          the files the agent reviews (copied to a temporary folder for each run)
    DATA_PLATFORM.md
    ...
```

## Answer key (`expected.yaml`)

```yaml
fixture: pyspark-skew-collect           # must match the folder name
description: What the project is and what is being tested.
request: Investigate why ...            # optional: what a user would ask; default: review it like a pull request
agents:                                 # agents expected to find the issues
  - senior-data-engineer
issues:                                 # the planted problems
  - id: collect-to-driver               # kebab-case, unique in the file
    file: jobs/daily_sales.py           # path inside project/, or a list when the issue shows in several files
    severity: high                      # high | medium | low
    summary: collect() brings every recent returner to the driver to build an isin() list.
    match:                              # regular expressions (case-insensitive); one is enough
      - 'collect'
      - 'driver'
allowed_findings:                       # optional: reasonable findings that are not planted
  - id: single-output-file
    match: ['coalesce\(1\)']
decoys:                                 # optional: correct code that looks suspicious
  - file: jobs/daily_sales.py
    note: The broadcast join with dim_store (about 1,200 rows) is intended.
```

How a run is scored:

- A finding **matches** an issue when it points to the same file (one of its files, if the issue lists several; or names no file) and its text matches one of the issue's `match` patterns. Each finding matches at most one issue and each issue at most one finding.
- **Recall** = matched issues / planted issues.
- A **duplicate** is a finding whose title names an issue already matched by another finding (the same problem reported once per file, or split in two). Duplicates are listed but are not false positives.
- A **false positive** is a finding that matches no issue, is not a duplicate and matches no `allowed_findings` entry. Flagging a decoy is a false positive.
- A run **passes** with recall ≥ 80% and at most 2 false positives.

## Rules for writing a fixture

1. **Realistic and small**: a few files, the size of a real PR or a single job.
2. **No hints in the project files**: no comments such as `# bug` or `-- wrong`. Context that a real team would know (volumes, grains, environments, standards) goes in `project/DATA_PLATFORM.md`.
3. **Every planted issue is unambiguous**: a senior engineer reading the project and `DATA_PLATFORM.md` would agree it is a problem.
4. **Include decoys**: correct code that a careless reviewer would flag, to measure false positives.
5. **Patterns that describe the problem, not one wording**: list the different words an engineer could use for the same issue. Each issue's `summary` must match its own patterns (the validator checks this).
6. **A real request when the task is not a review**: for an incident to investigate or drafts to check, set `request` to what a user would ask the agent. It must not point at the planted issues.

Validate with:

```bash
python scripts/validate_fixtures.py
```

## Current fixtures

| Fixture | Agents | Planted issues |
|---|---|---|
| `pyspark-skew-collect` | `senior-data-engineer` | `collect()` to the driver, skewed left join on null keys, Python UDF, full overwrite erasing history |
| `join-fanout-scd2` | `data-quality-engineer`, `data-modeler` | SCD2 join without validity interval, fan-out across two one-to-many joins, outer join cancelled by a `WHERE` filter |
| `dbt-incremental-schema` | `dbt-engineer` | merge without `unique_key`, incremental filter losing late data, `generate_schema_name` ignoring the target, hard-coded prod source, no test on the grain |
| `airflow-env-dependencies` | `orchestration-engineer` | job name hard-coded to PROD, time-based dependency between DAGs, unintended catchup, job scheduled twice |
| `permissions-overgrant` | `governance-security` | `ALL PRIVILEGES` for people in PROD, PII to all users, personal owner, write access for consumers, basic roles, service account key |
| `data-vault-hash-mismatch` | `data-modeler`, `senior-data-engineer` | hash keys computed differently on BigQuery and Databricks: NULL handling, delimiter, lost leading zeros, missing trim |
| `spark-pruning-small-files` | `spark-performance-tuner` | filter that prevents partition pruning, broadcast of the large table, window without partition, repeated actions, partitioning by a high-cardinality column |
| `databricks-cost-waste` | `finops-optimizer` | cluster that never terminates, all-purpose cluster for a job, schedule far faster than the data, missing cost tags, daily full rebuild, warehouse that never stops |
| `streaming-state-checkpoints` | `streaming-engineer` | checkpoint in `/tmp`, `failOnDataLoss` disabled, aggregation without watermark, always-on stream for hourly consumers, non-idempotent `foreachBatch` |
| `architecture-layer-violations` | `data-architect` | gold built straight from bronze, the same source ingested twice, BI reading silver, a second revenue definition, gold table without owner or SLA |
| `cicd-bundle-deployment` | `platform-engineer` | any branch deploys to QA and PROD, PROD deployment without the approval environment, personal access token, no validation or tests, PROD target in development mode, PROD target without `run_as` |
| `incident-wrong-catalog` | `dataops-sre` | PROD job hard-coded to the QA catalog, a fix that grants PROD access to QA, publish task running after the load failed, impact and communication understated, a rerun that duplicates the snapshot |
| `communication-drafts` | `tech-writer` | notice announcing PROD when the release is only in QA, metric definition change left out, tests reported as all passed, Brazilian Portuguese instead of pt-PT, invented root cause, customer e-mails, wrong time |
