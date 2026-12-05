"""Daily sales by store: recomputes the last 30 days of gold.daily_sales_by_store."""
import sys

from pyspark.sql import SparkSession, functions as F
from pyspark.sql.types import StringType

spark = SparkSession.builder.getOrCreate()

env, run_date = sys.argv[1], sys.argv[2]
catalog = f"{env}_retail"
end_date = F.lit(run_date).cast("date")
start_date = F.date_sub(end_date, 29)

orders = spark.table(f"{catalog}.silver.orders").filter(
    F.col("order_date").between(start_date, end_date)
)
customers = spark.table(f"{catalog}.silver.customers").select("customer_id", "segment")
stores = spark.table(f"{catalog}.silver.dim_store").select("store_id", "store_name", "region")
returns = spark.table(f"{catalog}.silver.returns")


def normalize_channel(channel):
    if channel is None:
        return "unknown"
    return channel.strip().lower()


normalize_channel_udf = F.udf(normalize_channel, StringType())

recent_returners = [
    row.customer_id
    for row in returns.filter(F.col("return_date") >= F.date_sub(end_date, 90))
    .select("customer_id")
    .distinct()
    .collect()
]

enriched = (
    orders.withColumn("channel", normalize_channel_udf("channel"))
    .withColumn("is_recent_returner", F.col("customer_id").isin(recent_returners))
    .join(customers, "customer_id", "left")
    .join(F.broadcast(stores), "store_id", "inner")
)

daily = enriched.groupBy(
    "order_date", "store_id", "store_name", "region", "channel", "segment"
).agg(
    F.count("*").alias("orders"),
    F.sum("amount").alias("revenue"),
    F.sum(F.col("is_recent_returner").cast("int")).alias("orders_from_recent_returners"),
)

(
    daily.coalesce(1)
    .write.format("delta")
    .mode("overwrite")
    .saveAsTable(f"{catalog}.gold.daily_sales_by_store")
)
