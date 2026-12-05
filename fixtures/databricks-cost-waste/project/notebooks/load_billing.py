# Databricks notebook source
from pyspark.sql import functions as F

catalog = dbutils.widgets.get("catalog")

new_files = (
    spark.read.format("parquet")
    .load(f"/Volumes/{catalog}/raw/landing/billing/")
    .withColumn("_source_file", F.col("_metadata.file_path"))
)
new_files.createOrReplaceTempView("billing_batch")

spark.sql(f"""
MERGE INTO {catalog}.silver.billing AS t
USING (
  SELECT *
  FROM billing_batch
  QUALIFY ROW_NUMBER() OVER (PARTITION BY billing_event_id ORDER BY updated_at DESC) = 1
) AS s
ON t.billing_event_id = s.billing_event_id
WHEN MATCHED AND s.updated_at > t.updated_at THEN UPDATE SET *
WHEN NOT MATCHED THEN INSERT *
""")

spark.sql(f"""
INSERT OVERWRITE {catalog}.gold.mrr_daily
SELECT billing_date, plan_id, SUM(monthly_amount) AS mrr
FROM {catalog}.silver.billing
WHERE status = 'active'
GROUP BY billing_date, plan_id
""")
