---
description: Compare tables between two environments (QA vs PROD, old vs new pipeline) - schema, freshness, rows per day, keys and history - classify each difference as expected or a real problem, and produce a validation report.
argument-hint: "[tables or schema] [environment A] [environment B]"
---

# Compare environments

Scope: $ARGUMENTS (if empty, ask which tables or schema and which two environments to compare).

## Steps

1. **Context.** Read `DATA_PLATFORM.md` if it exists. Resolve each environment to its real location (catalog, project and dataset, or database and schema) from that file or from the project configuration (bundle targets, dbt targets, deployment variables). Never copy credentials from configuration files. Ask the user for anything that cannot be found.

2. **Define the scope** per table: business key, date column used to compare history, load timestamp column, and any expected difference (shorter history in QA, masked data, planned change not yet in PROD). Ask when it cannot be inferred.

3. **Delegate** to the `data-quality-engineer` agent, using the `environment-comparison` skill, to write the comparison queries in the platform's dialect, cheap to expensive: schema, freshness, rows per day, keys missing or duplicated on either side, history of tables with gaps. For many tables, a single notebook or script that loops over the list.

4. **Run** the queries only if the user asks and read-only access to both environments is available; limit scans with date filters on large tables. Otherwise deliver the queries ready to run.

5. **Explain real problems.** For each difference that is not expected, ask the `dataops-sre` agent to find the cause (failed or partial loads, overwrites in the table history, wrong environment parameters).

6. **Present** the report:

```
## Environment comparison: <scope>, <env A> vs <env B>

Summary: <n> match, <n> expected differences, <n> problems

| Table | Status | Finding | Classification | Action |
|---|---|---|---|---|

### Problems
<one section per problem: evidence, cause, fix, owner>

### Queries used
<queries, so the comparison can be repeated>
```

Read-only: do not backfill, restore or change any table or file. Propose the corrective actions and let the user decide.
