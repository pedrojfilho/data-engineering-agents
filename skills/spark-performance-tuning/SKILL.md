---
name: spark-performance-tuning
description: Spark performance tuning on Databricks, EMR, Glue, Fabric and Dataproc - reading the Spark UI and query plans, skew, spill, shuffle partitions and AQE, broadcast joins, partition pruning, small files and table layout, windows without partitions, repeated actions and caching, Python UDFs, driver memory, and cluster sizing. Use when a Spark job or query is slow, runs out of memory, or costs more than it should.
---

# Spark Performance Tuning

## When to use

- A Spark job, notebook or Spark SQL query is slow, getting slower, or fails with out-of-memory errors.
- Reviewing Spark code or table layout before it goes to production.
- A Spark workload is the top line of the compute bill.

## Measure before changing

1. Find the **slowest stage** in the Spark UI (or the query profile on Databricks SQL).
2. In that stage, compare task durations: the **max** far above the **median** means skew; all tasks slow means too much data per task or expensive work.
3. Read **shuffle read/write**, **spill (memory and disk)**, **input size** and **GC time**.
4. Read the physical plan (`df.explain("formatted")` or `EXPLAIN FORMATTED`):
   - `PartitionFilters` / `PushedFilters` on the scan show whether pruning happened;
   - `BroadcastHashJoin` vs `SortMergeJoin`, and which side is broadcast;
   - `Exchange` nodes are shuffles; count them.
5. Change one thing at a time and compare the same metrics on the same data.

## Symptoms, causes and fixes

| Symptom | Likely cause | Fix |
|---|---|---|
| A few tasks run far longer than the rest | Skewed keys (NULLs, `-1`, default values, a giant customer) | Handle NULL keys separately, AQE skew join, salt the hot key, broadcast the other side |
| Spill to disk, slow shuffles | Partitions too large | AQE (on by default since Spark 3.2), more shuffle partitions, filter and project earlier, memory-optimized workers |
| Thousands of tiny tasks | Too many shuffle partitions or small files | AQE partition coalescing; compact files |
| Scan reads the whole table | Filter on an expression of a column instead of the partition or clustering column | Filter directly on the partition column (`event_date >= ...`), not on `to_date(event_ts)` |
| Driver out of memory | `collect()`, `toPandas()`, broadcasting a large table, very large plans | Keep work distributed; broadcast only small tables; break up generated plans |
| "No Partition Defined for Window operation" | `Window.orderBy(...)` without `partitionBy` | Partition the window by a key; all rows otherwise go to one task |
| Same stages run several times | Several actions (`count()`, `show()`, writes) on an uncached DataFrame | Remove actions used only for logging, or `cache()`/`persist()` and `unpersist()` when reused |
| High CPU in Python workers | Row-by-row Python UDFs | Built-in functions; pandas UDFs when Python is unavoidable |
| Job slower every day | Small files accumulating, growing state, unpartitioned history reprocessed | Compaction, incremental processing (`incremental-loading`) |
| Join output far larger than inputs | Fan-out on non-unique keys | Check cardinality (`join-integrity`) |

## Joins

- Spark broadcasts tables under `spark.sql.autoBroadcastJoinThreshold` (10 MB by default), and AQE can switch to a broadcast at run time based on actual sizes.
- A `broadcast()` hint on the **large** side sends the whole table to every executor through the driver: out-of-memory errors or minutes of overhead. Broadcast only the small side.
- Join on columns of the same type; casting inside the join condition blocks optimizations.
- Filter and select columns **before** the join, not after.

## Table layout and files

- Target files of roughly 128 MB to 1 GB. Small files mean slow scans and slow metadata operations.
- Partition columns must have low cardinality (dates, regions), never IDs. On Databricks, tables under about 1 TB usually need no partitioning at all; prefer **liquid clustering**.
- `partitionBy` on a high-cardinality column, or `repartition(n)` with a large `n` before writing a partitioned table, produces up to `n` files per partition value.
- Compact with `OPTIMIZE`; on Databricks enable optimized writes and auto compaction (or predictive optimization) for tables written often.

## Code patterns

- Build columns with one `select` instead of hundreds of `withColumn` calls in a loop.
- No Python loops that run a Spark action per item; express the work as one DataFrame operation.
- Cut very long lineages (iterative algorithms) with `checkpoint()` or `localCheckpoint()`.
- `coalesce(1)` and `repartition(1)` force one task: only for genuinely small outputs.

## Cluster and configuration

- Size from the metrics: spill suggests more memory per core; idle CPUs during shuffles suggest fewer, larger workers or fewer partitions; long GC suggests memory pressure.
- Photon (Databricks) speeds up SQL and DataFrame operations at a higher DBU rate; worth it when run time drops more than the rate rises.
- Leave AQE on. Set `spark.sql.shuffle.partitions` explicitly only when measurements show the default is wrong (or use `auto` on Databricks).
- Autoscaling helps batch jobs with uneven stages; streaming jobs often scale poorly with it.

## Platform notes

| Platform | Notes |
|---|---|
| Databricks | Photon, liquid clustering, predictive optimization, disk cache, query profile in SQL warehouses |
| AWS Glue / EMR | Glue worker types and auto scaling; EMR instance types and Spark defaults set by EMR |
| Microsoft Fabric | Starter pools, V-Order writes, native execution engine, capacity limits |
| Dataproc | Serverless batches or clusters; enhanced flexibility mode for shuffle-heavy jobs |

## Checklist

- [ ] The slowest stage and its cause identified from metrics, not guessed.
- [ ] Filters prune partitions or clusters; columns selected early.
- [ ] Only small tables broadcast; skewed keys handled.
- [ ] No unpartitioned windows, driver-side collects or repeated uncached actions on large data.
- [ ] Output files of reasonable size; partition columns of low cardinality.
- [ ] Before/after run time and cost recorded for the change.

## References

- Spark SQL performance tuning: https://spark.apache.org/docs/latest/sql-performance-tuning.html
- Databricks optimization recommendations: https://docs.databricks.com/aws/en/optimizations/
- Spark monitoring and the web UI: https://spark.apache.org/docs/latest/web-ui.html
