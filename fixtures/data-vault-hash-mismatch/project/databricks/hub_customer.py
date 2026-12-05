from delta.tables import DeltaTable
from pyspark.sql import SparkSession, functions as F

spark = SparkSession.builder.getOrCreate()

crm = spark.table("staging.crm_customers")

hub = (
    crm.select(
        F.col("customer_number").cast("bigint").alias("customer_number"),
        F.upper(F.col("country_code")).alias("country_code"),
    )
    .withColumn(
        "hk_customer",
        F.md5(F.concat_ws("|", F.col("customer_number").cast("string"), F.col("country_code"))),
    )
    .withColumn("load_ts", F.current_timestamp())
    .withColumn("record_source", F.lit("crm"))
    .dropDuplicates(["hk_customer"])
)

(
    DeltaTable.forName(spark, "raw_vault.hub_customer")
    .alias("t")
    .merge(hub.alias("s"), "t.hk_customer = s.hk_customer")
    .whenNotMatchedInsertAll()
    .execute()
)
