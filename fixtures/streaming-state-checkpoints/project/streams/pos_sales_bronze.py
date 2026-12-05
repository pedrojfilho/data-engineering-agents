"""pos_sales_bronze: point-of-sale events from Kafka into bronze.pos_sales."""
import os

from pyspark.sql import SparkSession, functions as F
from pyspark.sql.types import DecimalType, StringType, StructField, StructType, TimestampType

spark = SparkSession.builder.getOrCreate()
catalog = os.environ["CATALOG"]

schema = StructType([
    StructField("sale_id", StringType()),
    StructField("store_id", StringType()),
    StructField("terminal_id", StringType()),
    StructField("amount", DecimalType(18, 2)),
    StructField("currency", StringType()),
    StructField("event_ts", TimestampType()),
])

raw = (
    spark.readStream.format("kafka")
    .option("kafka.bootstrap.servers", os.environ["KAFKA_BOOTSTRAP"])
    .option("subscribe", "pos.sales")
    .option("startingOffsets", "earliest")
    .option("maxOffsetsPerTrigger", 500000)
    .option("failOnDataLoss", "false")
    .load()
)

sales = (
    raw.select(
        F.from_json(F.col("value").cast("string"), schema).alias("e"),
        F.col("timestamp").alias("kafka_ts"),
        F.col("partition").alias("kafka_partition"),
        F.col("offset").alias("kafka_offset"),
    )
    .select("e.*", "kafka_ts", "kafka_partition", "kafka_offset")
    .withColumn("ingested_at", F.current_timestamp())
)

(
    sales.writeStream.format("delta")
    .outputMode("append")
    .option("checkpointLocation", "/tmp/checkpoints/pos_sales_bronze")
    .trigger(processingTime="1 minute")
    .toTable(f"{catalog}.bronze.pos_sales")
)
