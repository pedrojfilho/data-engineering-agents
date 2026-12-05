---
paths:
  - "**/*.py"
---

# PySpark and Python jobs

> Team default. Where the project already follows a different convention, follow the project and point out the difference. Applies to Spark jobs and notebooks; ignore it for other Python code.

## Data stays on the cluster
- No `collect()`, `toPandas()` or `isin()` on lists built from a large table; join instead.
- Built-in functions instead of Python UDFs; when a UDF is unavoidable, a pandas UDF.
- One action per result: cache or write once instead of calling `count()`, `show()` and `write` on the same uncached DataFrame.

## Reading and writing
- Filter on partition or clustering columns directly (`event_date >= ...`), not through a function on the column, so pruning works.
- Writes are idempotent: `MERGE` on the key, or overwrite with `replaceWhere` on the slice being reprocessed. Never a full overwrite of a table that holds history.
- Partition only by low-cardinality columns (dates, countries); never by ids.
- Sources read with an explicit schema or a schema contract, not inference, in production jobs.

## Parameters and environments
- Run date, environment and catalog come from job parameters or configuration, never from hard-coded values or the current clock.
- The same code runs unchanged in DEV, QA and PROD.

## Streaming
- Checkpoints in durable storage dedicated to one query; never `/tmp`.
- Stateful operations (aggregations, deduplication, stream joins) have a watermark.
