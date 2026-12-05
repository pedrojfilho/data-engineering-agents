---
description: Check every join in a query, model or notebook for fan-out, lost rows, orphans, null and mismatched keys, SCD2 and unnest pitfalls, and generate the validation queries in the platform's dialect.
argument-hint: "[SQL file, dbt model, notebook or table names]"
---

# Check joins

Target: $ARGUMENTS (if empty, ask which query, model or notebook to check).

## Steps

1. **Detect the platform and dialect** (Databricks, BigQuery, Snowflake, Fabric, Athena, Redshift, dbt adapter) from the files or `DATA_PLATFORM.md`.

2. **List every join** in the target:

| # | Left | Right | Keys | Join type | Expected cardinality | Output grain |
|---|---|---|---|---|---|---|

   If the expected cardinality cannot be inferred from names, tests or documentation, ask the user.

3. **Delegate** to the `data-quality-engineer` agent, using the `join-integrity` skill, to:
   - review each join statically (filters in `WHERE` on outer joins, SCD2 without interval, unnest, `DISTINCT` hiding duplicates, type and format mismatches);
   - write the validation queries for each join in the platform's dialect: uniqueness of the "one" side, row count before and after, orphans, null and blank keys, format mismatches.

4. **Present** the result: one section per join with the findings, the validation queries and the expected result of each query.

Only run the validation queries if the user asks and read-only access is available; limit scans with partition filters on large tables. Do not change any file.
