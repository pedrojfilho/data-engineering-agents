---
name: streaming-patterns
description: Streaming and near-real-time pipeline patterns - when streaming is worth it, delivery guarantees, checkpoints, watermarks and late data, state growth, triggers (including availableNow), idempotent sinks with foreachBatch and MERGE, Kafka, Event Hubs, Kinesis, Pub/Sub and Auto Loader options, schema evolution and dead-letter handling, monitoring lag, and platform options (Spark Structured Streaming, Lakeflow Declarative Pipelines, Dataflow, Snowpipe Streaming, Kinesis, Flink, Fabric Eventstream). Use when building, reviewing or debugging streaming pipelines, or when a stream lags, duplicates, loses data or grows its state.
---

# Streaming Patterns

## When to use

- Designing or reviewing a streaming or near-real-time pipeline.
- A stream lags, restarts from the beginning, duplicates rows, silently drops data, or its state keeps growing.
- Deciding between streaming and scheduled incremental batches.

## Do you need streaming?

| Freshness the consumers really need | Usual answer |
|---|---|
| Seconds | Continuous streaming |
| Minutes | Micro-batches, or a stream with a processing-time trigger |
| An hour or more | Incremental batch on a schedule: for example `trigger(availableNow=True)`, which processes what arrived and stops |

A stream running 24/7 for data read once an hour pays for idle compute all day. The same code with `availableNow` on a schedule keeps exactly-once processing and costs a fraction.

## Guarantees

- Sources deliver **at least once**. End-to-end **exactly once** needs a replayable source, a checkpoint and an **idempotent sink**.
- Delta Lake and file sinks with checkpoints are exactly once for appends. `foreachBatch` is at least once: a failed batch can run again.

## Checkpoints

- One checkpoint location per query, on durable storage (cloud storage, Unity Catalog volume). Never on local disk or `/tmp`: it disappears when the cluster restarts and the stream starts over.
- Never share a checkpoint between two queries.
- Deleting a checkpoint means reprocessing from the start (or skipping to the latest offsets). Treat it as a migration with a plan.
- Changing stateful operations (aggregation keys, joins, deduplication columns) usually needs a new checkpoint: plan the cut-over and the backfill.

## Event time, watermarks and state

- Windows, stream-stream joins and deduplication keep **state**. Without a watermark the state grows forever, and the job gets slower until it fails.
- `withWatermark("event_ts", "2 hours")` tells Spark how late data can arrive; older state is dropped and later events are discarded.
- Choose the delay from measured lateness, and count what is dropped (`numRowsDroppedByWatermark` in the query progress).
- For large state on Spark, use the RocksDB state store.

```python
(events
  .withWatermark("event_ts", "2 hours")
  .groupBy(F.window("event_ts", "10 minutes"), "store_id")
  .agg(F.sum("amount").alias("sales")))
```

## Idempotent sinks

```python
def upsert_orders(batch_df, batch_id):
    latest = (batch_df
        .withColumn("rn", F.row_number().over(
            Window.partitionBy("order_id").orderBy(F.col("updated_at").desc())))
        .filter("rn = 1").drop("rn"))
    (DeltaTable.forName(spark, "silver.orders").alias("t")
        .merge(latest.alias("s"), "t.order_id = s.order_id")
        .whenMatchedUpdateAll(condition="s.updated_at > t.updated_at")
        .whenNotMatchedInsertAll()
        .execute())

orders.writeStream.foreachBatch(upsert_orders).option("checkpointLocation", checkpoint).start()
```

- Deduplicate inside the batch before `MERGE`.
- A plain `append` inside `foreachBatch` duplicates rows when a batch is retried. Use `MERGE`, or Delta's idempotent writes (`txnAppId` and `txnVersion` options set from the batch id).
- External sinks (databases, APIs) need an idempotency key.

## Sources

| Source | Watch |
|---|---|
| Kafka / Event Hubs (Kafka endpoint) | `startingOffsets` for the first run; `maxOffsetsPerTrigger` to bound batches; keep `failOnDataLoss` true, so expired or deleted offsets fail loudly instead of being skipped; topic retention longer than the longest possible outage |
| Kinesis | Shard limits, enhanced fan-out, retention |
| Pub/Sub | Acknowledgement deadlines, ordering keys, dead-letter topics |
| Auto Loader (`cloudFiles`) | `cloudFiles.schemaLocation`, schema evolution mode, rescued data column, file notification vs directory listing |

## Bad records and schema changes

- Route unparseable or invalid records to a quarantine table (dead-letter) with the reason, instead of failing the stream or dropping them.
- Use a schema registry for Avro or Protobuf topics; decide what happens on new columns (evolve, rescue, or fail).

## Platform options

| Platform | Options |
|---|---|
| Databricks | Structured Streaming, Auto Loader, Lakeflow Declarative Pipelines (streaming tables with expectations) |
| Google Cloud | Pub/Sub, Dataflow (Apache Beam), BigQuery Storage Write API, BigQuery subscriptions |
| Snowflake | Snowpipe Streaming, dynamic tables, streams and tasks |
| AWS | Kinesis Data Streams, Data Firehose, MSK, Managed Service for Apache Flink, Glue streaming |
| Microsoft Fabric | Eventstream, Eventhouse (KQL), Spark Structured Streaming |

## Monitoring

- **Input rate vs processing rate**: processing below input means growing lag.
- **Batch duration vs trigger interval**: batches longer than the interval fall behind.
- **Consumer lag** (offsets or time behind the source).
- **State size** (rows and memory), **watermark delay**, **late rows dropped**.
- Alert on a stalled query (no progress for N minutes) and on lag above the freshness target.

## Anti-patterns

- Checkpoints on local disk, `/tmp`, or shared between queries.
- Aggregations, joins or deduplication without a watermark.
- `failOnDataLoss=false` to make errors go away.
- Appends in `foreachBatch` without idempotency.
- Always-on streams for hourly or daily consumers.
- Streaming sinks never compacted (small files).

## Checklist

- [ ] Freshness requirement written down; trigger chosen to match it.
- [ ] Durable, dedicated checkpoint per query.
- [ ] Watermark on every stateful operation; late data measured.
- [ ] Sink idempotent on retries.
- [ ] Data loss fails loudly; bad records quarantined.
- [ ] Lag, state and stalled queries monitored and alerted.

## References

- Structured Streaming guide: https://spark.apache.org/docs/latest/streaming/index.html
- Databricks streaming: https://docs.databricks.com/aws/en/structured-streaming/
- Delta idempotent writes in foreachBatch: https://docs.databricks.com/aws/en/structured-streaming/delta-lake#idempotent-table-writes-in-foreachbatch
