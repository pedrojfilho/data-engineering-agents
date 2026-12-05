"""store_sales_agg: 10-minute sales per store from bronze.pos_sales into gold.store_sales_10min."""
import os

from delta.tables import DeltaTable
from pyspark.sql import SparkSession, functions as F

spark = SparkSession.builder.getOrCreate()
catalog = os.environ["CATALOG"]
target = f"{catalog}.gold.store_sales_10min"

sales = spark.readStream.table(f"{catalog}.bronze.pos_sales")

per_window = (
    sales.groupBy(F.window("event_ts", "10 minutes"), "store_id")
    .agg(F.sum("amount").alias("sales_amount"), F.count("*").alias("transactions"))
    .select(
        F.col("window.start").alias("window_start"),
        F.col("window.end").alias("window_end"),
        "store_id",
        "sales_amount",
        "transactions",
    )
)


def upsert_windows(batch_df, batch_id):
    (
        DeltaTable.forName(spark, target).alias("t")
        .merge(batch_df.alias("s"), "t.window_start = s.window_start AND t.store_id = s.store_id")
        .whenMatchedUpdateAll()
        .whenNotMatchedInsertAll()
        .execute()
    )


(
    per_window.writeStream.outputMode("update")
    .foreachBatch(upsert_windows)
    .option("checkpointLocation", f"/Volumes/{catalog}/ops/checkpoints/store_sales_agg")
    .trigger(processingTime="0 seconds")
    .start()
)
