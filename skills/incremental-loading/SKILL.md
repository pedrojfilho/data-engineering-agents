---
name: incremental-loading
description: Patterns for incremental and idempotent loads on Delta Lake - watermarks, MERGE upserts, deduplication before MERGE, change data feed, late-arriving data and SCD Type 2. Use when building or reviewing a pipeline that processes only new or changed data.
---

# Incremental Loading

## When to use

- A pipeline reprocesses full history every run and is getting slow or expensive.
- A pipeline produces duplicates or misses rows after re-runs.
- Implementing upserts, CDC or slowly changing dimensions.

## Choose the pattern

| Source offers | Pattern |
|---|---|
| Files landing in storage | Auto Loader (`cloudFiles`) with checkpoint |
| Reliable `updated_at` column | Watermark + lookback + MERGE |
| Delta table upstream | Change Data Feed (`readChangeFeed`) |
| CDC stream (Debezium, etc.) | Apply changes / MERGE ordered by sequence |
| Nothing reliable | Full snapshot + compare (last resort) |

## Patterns

### Watermark with lookback

Process from the last successful watermark minus a lookback window, to catch late-arriving rows. Save the new watermark **only after** the write succeeds.

```python
from pyspark.sql import functions as F

last_wm = get_watermark("silver.orders")            # stored in a control table
lookback = F.expr("INTERVAL 2 HOURS")

batch = (spark.read.table("bronze.orders_raw")
         .where(F.col("updated_at") > F.lit(last_wm) - lookback))
```

### Deduplicate before MERGE

`MERGE` fails if several source rows match the same target row. Keep one row per key first.

```python
from pyspark.sql import Window

w = Window.partitionBy("order_id").orderBy(F.col("updated_at").desc(), F.col("_ingested_at").desc())
latest = (batch.withColumn("_rn", F.row_number().over(w))
                .where("_rn = 1").drop("_rn"))
```

### Idempotent MERGE upsert

```sql
MERGE INTO silver.orders AS t
USING latest_orders AS s
  ON t.order_id = s.order_id
WHEN MATCHED AND s.updated_at > t.updated_at THEN UPDATE SET *
WHEN NOT MATCHED THEN INSERT *
```

The `s.updated_at > t.updated_at` condition makes re-runs and out-of-order batches safe.

### Partition overwrite for batch facts

When a batch fully owns a date range, replace exactly that range:

```python
(df.write.format("delta").mode("overwrite")
   .option("replaceWhere", f"order_date >= '{start}' AND order_date < '{end}'")
   .saveAsTable("gold.fct_orders"))
```

### SCD Type 2

- Close the current row (`is_current = false`, `valid_to = change timestamp`) and insert the new version.
- Compare a hash of tracked columns to detect real changes and avoid new versions for no-op updates.
- Guarantee exactly one `is_current = true` row per business key (add a quality check).

## Anti-patterns

- **Blind `append` on a re-runnable batch**: every retry duplicates data.
- **Watermark saved before the write**: a failed write skips data forever.
- **`max(updated_at)` from the target as the watermark** with no lookback: misses late rows.
- **MERGE without dedup**: fails on duplicates, or silently picks an arbitrary row in custom logic.
- **Using processing time instead of event time** for business ordering.

## Checklist

- [ ] Load pattern chosen on purpose and documented.
- [ ] Re-running the same batch produces the same result.
- [ ] Source is deduplicated on the key before MERGE.
- [ ] Watermark committed after the write, with a lookback for late data.
- [ ] Backfill for a date range possible through parameters.

## References

- Delta Lake MERGE: https://docs.delta.io/latest/delta-update.html
- Databricks Change Data Feed: https://docs.databricks.com/aws/en/delta/delta-change-data-feed
- Databricks Auto Loader: https://docs.databricks.com/aws/en/ingestion/cloud-object-storage/auto-loader/
