import argparse

from pyspark.sql import SparkSession
from pyspark.sql import functions as F


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--catalog", required=True)
    parser.add_argument("--run-date", required=True)
    args = parser.parse_args()

    spark = SparkSession.builder.getOrCreate()

    snapshot = spark.table(f"{args.catalog}.gold.customer_360").withColumn(
        "snapshot_date", F.lit(args.run_date).cast("date")
    )
    snapshot.write.mode("append").saveAsTable(f"{args.catalog}.gold.customer_360_snapshots")


if __name__ == "__main__":
    main()
