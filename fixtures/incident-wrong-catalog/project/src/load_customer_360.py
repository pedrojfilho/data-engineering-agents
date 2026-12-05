import argparse

from pyspark.sql import SparkSession
from pyspark.sql import functions as F


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--source-catalog", required=True)
    parser.add_argument("--target-catalog", required=True)
    parser.add_argument("--run-date", required=True)
    args = parser.parse_args()

    spark = SparkSession.builder.getOrCreate()

    customers = spark.table(f"{args.source_catalog}.silver.customers").where(
        F.col("updated_date") == F.lit(args.run_date).cast("date")
    )
    segments = spark.table(f"{args.source_catalog}.silver.customer_segments").where(
        F.col("valid_to").isNull()
    )

    changes = customers.join(segments, "customer_id", "left").select(
        "customer_id",
        "country",
        "segment",
        "segment_score",
        "lifetime_value",
        "last_order_date",
        "updated_at",
    )
    changes.createOrReplaceTempView("customer_changes")

    spark.sql(
        f"""
        MERGE INTO {args.target_catalog}.gold.customer_360 AS t
        USING customer_changes AS s
        ON t.customer_id = s.customer_id
        WHEN MATCHED THEN UPDATE SET *
        WHEN NOT MATCHED THEN INSERT *
        """
    )


if __name__ == "__main__":
    main()
