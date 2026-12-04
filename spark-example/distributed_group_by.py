"""Count Fluent Bit log lines mentioning each erbox host."""

import argparse

from pyspark.sql import SparkSession, functions as F

HOSTS = ("erbox-1", "erbox-2", "erbox-3")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "input_path",
        nargs="?",
        help="Spark-readable input path (default: %(default)s)",
    )
    args = parser.parse_args()

    spark = (
        SparkSession.builder.appName("Fluent Bit Log Processor")
        .config("spark.executor.cores", "4")
        .config("spark.executor.memory", "4G")
        .getOrCreate()
        )
    try:
        log_data = spark.read.text(args.input_path)
        counts = log_data.agg(
            *(F.count(F.when(F.col("value").contains(host), 1)) for host in HOSTS)
        ).first()
        print(":".join(str(count) for count in counts))
    finally:
        spark.stop()


if __name__ == "__main__":
    main()
