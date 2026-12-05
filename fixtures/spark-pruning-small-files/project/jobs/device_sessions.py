"""Device sessions: builds sessions from one day of app events."""
import sys

from pyspark.sql import SparkSession, Window, functions as F

spark = SparkSession.builder.getOrCreate()

env, run_date = sys.argv[1], sys.argv[2]
catalog = f"{env}_telemetry"
day = F.lit(run_date).cast("date")

events = (
    spark.table(f"{catalog}.bronze.app_events")
    .filter(F.to_date(F.col("event_ts")) == day)
    .select("event_id", "device_id", "event_ts", "app_version_id", "event_name")
)
devices = spark.table(f"{catalog}.silver.devices").select("device_id", "platform", "country")
versions = spark.table(f"{catalog}.silver.dim_app_version").select("app_version_id", "app_version")

enriched = (
    devices.join(F.broadcast(events), "device_id")
    .join(F.broadcast(versions), "app_version_id", "left")
)

ordered = Window.orderBy("device_id", "event_ts")
sessions = (
    enriched.withColumn("prev_device_id", F.lag("device_id").over(ordered))
    .withColumn("prev_event_ts", F.lag("event_ts").over(ordered))
    .withColumn(
        "new_session",
        F.col("prev_device_id").isNull()
        | (F.col("prev_device_id") != F.col("device_id"))
        | (F.col("event_ts") > F.col("prev_event_ts") + F.expr("INTERVAL 30 MINUTES")),
    )
    .withColumn(
        "session_seq",
        F.sum(F.col("new_session").cast("int")).over(
            ordered.rowsBetween(Window.unboundedPreceding, Window.currentRow)
        ),
    )
)

session_count = sessions.select("session_seq").distinct().count()
if session_count == 0:
    raise ValueError(f"No sessions built for {run_date}")
print(f"{run_date}: {session_count} sessions from {sessions.count()} events")

daily = (
    sessions.groupBy("device_id", "session_seq", "platform", "country")
    .agg(
        F.min("event_ts").alias("session_start"),
        F.max("event_ts").alias("session_end"),
        F.count("*").alias("events"),
        F.max_by("app_version", "event_ts").alias("app_version"),
    )
    .withColumn("session_id", F.concat_ws("-", "device_id", F.date_format(day, "yyyyMMdd"), "session_seq"))
    .withColumn("session_date", day)
)

(
    daily.repartition(2000)
    .write.format("delta")
    .mode("overwrite")
    .option("replaceWhere", f"session_date = '{run_date}'")
    .partitionBy("session_date", "device_id")
    .saveAsTable(f"{catalog}.gold.device_sessions")
)
