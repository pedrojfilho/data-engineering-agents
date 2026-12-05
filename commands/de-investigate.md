---
description: Investigate a failure or unexpected behaviour (job, DAG, pipeline, query, dbt run, wrong data, QA vs PROD difference) with the working method - context, read-only investigation, ranked hypotheses, fix, validation and a ticket comment.
argument-hint: "[error message, run id, job or DAG name, or a short description of the problem]"
---

# Investigate a problem

Problem: $ARGUMENTS (if empty, ask what is failing or behaving unexpectedly).

## Steps

1. **Context.** Read `DATA_PLATFORM.md` if it exists. Collect, and ask for what is missing (never invent it):
   - environment (QA, PROD, other) and platform;
   - component: job, task, DAG, dbt model, table or query;
   - the error message or log excerpt, run id and time;
   - expected vs actual behaviour;
   - what changed recently (deployments, PRs, source data, permissions).

2. **Route** to the lead agent by the type of problem; involve a second one only when the evidence points there:
   - `dataops-sre`: job, task or DAG failures, stack traces, logs, environment differences, incidents. Start here when the type is unclear.
   - `dbt-engineer`: dbt parse, compile, run, test or snapshot errors.
   - `orchestration-engineer`: runs not triggered, wrong order, sensors waiting, schedules, cross-DAG dependencies.
   - `data-quality-engineer`: wrong numbers, duplicates, missing rows, join problems.
   - `governance-security`: permission denied, access and grant errors.
   - `senior-data-engineer`: SQL, Python or Spark errors.
   - `spark-performance-tuner`: slow Spark jobs, out-of-memory errors, skew, spill.
   - `streaming-engineer`: streams that lag, restart from the beginning, duplicate or lose data.
   - `finops-optimizer`: unexpected cost increases.
   - `platform-engineer`: deployment, CI/CD, bundles, compute and configuration problems.

3. **Investigation plan first.** Present the read-only checks (commands, queries, files to read) before running them. Run them only if the user agrees and read-only access is available; limit scans with time windows and partition filters.

4. **Present** the result:

```
## Investigation: <problem>

### Context
<environment, component, run id, time, expected vs actual>

### Facts (with source)
- ...

### Hypotheses
| # | Hypothesis | Evidence for | Evidence against | How to confirm | Likelihood |

### Root cause
<confirmed cause, or the next check that will confirm it>

### Solution
<fix with code, explanation and impact; recovery steps (rerun, backfill, restore)>

### Validation
<checks in QA, then PROD>

### Prevention
<test, alert, known-error entry or problem record>
```

5. **Document.** If the user wants a ticket comment or report, ask the `tech-writer` agent to turn the result into text in the requested language.

Read-only: do not rerun, repair, restore or change jobs, DAGs, tables, grants or files. Propose those actions with their risk and let the user decide.
