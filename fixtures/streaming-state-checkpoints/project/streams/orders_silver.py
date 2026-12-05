"""orders_silver: every version of every order from Kafka into silver.order_events."""
import os

from pyspark.sql import SparkSession, functions as F
from pyspark.sql.types import DecimalType, IntegerType, StringType, StructField, StructType, TimestampType

spark = SparkSession.builder.getOrCreate()
catalog = os.environ["CATALOG"]

schema = StructType([
    StructField("order_id", StringType()),
    StructField("version", IntegerType()),
    StructField("customer_id", StringType()),
    StructField("status", StringType()),
    StructField("total_amount", DecimalType(18, 2)),
    StructField("event_ts", TimestampType()),
])

orders = (
    spark.readStream.format("kafka")
    .option("kafka.bootstrap.servers", os.environ["KAFKA_BOOTSTRAP"])
    .option("subscribe", "ecom.orders")
    .option("startingOffsets", "earliest")
    .load()
    .select(F.from_json(F.col("value").cast("string"), schema).alias("o"))
    .select("o.*")
    .withWatermark("event_ts", "1 hour")
    .dropDuplicatesWithinWatermark(["order_id", "version"])
)


def append_versions(batch_df, batch_id):
    (
        batch_df.withColumn("loaded_at", F.current_timestamp())
        .write.format("delta")
        .mode("append")
        .saveAsTable(f"{catalog}.silver.order_events")
    )


(
    orders.writeStream.foreachBatch(append_versions)
    .option("checkpointLocation", f"/Volumes/{catalog}/ops/checkpoints/orders_silver")
    .trigger(processingTime="1 minute")
    .start()
)
