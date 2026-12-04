# Unified engineering news reader

This one-shot batch reads Inside Java, Netflix TechBlog, LinkedIn Engineering,
Confluent Developer Blog, Apache Flink, Apache Spark, Python.org, PostgreSQL,
ClickHouse Engineering, Redis, Apache Airflow, and Spotify Engineering.
The YARN driver fetches the listings concurrently and stores posts in Cassandra
by source and URL. The first successful ingestion for each source seeds a silent
baseline. Later discoveries are saved before Telegram delivery.

## Cassandra

The default endpoint is `192.168.1.134:9042`. Set the replication data center and
factor in [the schema](repository/schema.cql) to match the deployment before
applying it once with an account that can provision the keyspace:

```bash
cqlsh 192.168.1.134 9042 -f repository/schema.cql
```

The driver account needs read and write access to `news_reader.posts`.
The deployment can supply these environment variables to the driver:

| Variable | Default or behavior |
| --- | --- |
| `CASSANDRA_HOST` | `192.168.1.134` |
| `CASSANDRA_PORT` | `9042` |
| `CASSANDRA_USERNAME`, `CASSANDRA_PASSWORD` | Optional pair |
| `TELEGRAM_BOT_TOKEN`, `TELEGRAM_CHAT_ID` | Optional pair. With both unset, new notifications remain pending. |

Inject credentials into the YARN driver environment through your deployment's
secret mechanism. Avoid including them in the command line or Spark configuration.

## Build and submit

Install the runtime dependencies in the Python environment available on the YARN
driver nodes. Use a Python version supported by the cluster's PySpark distribution.

```bash
/path/to/driver-python -m pip install .
zip -FS news_reader.zip client/*.py model/*.py repository/*.py exception/*.py
```

Submit from a machine configured for the cluster. The Python path must resolve
inside the driver container. If the environment is distributed as a YARN archive,
use its localized path instead.

```bash
spark-submit --master yarn --deploy-mode cluster \
  --conf spark.pyspark.driver.python=/path/to/driver-python \
  --py-files news_reader.zip main.py
```

Append `--check-sources` after `main.py` to verify publisher access from the YARN
driver without opening Cassandra or contacting Telegram. The same check works
locally with `python3 main.py --check-sources` after installing runtime dependencies.

Run one batch at a time for the shared keyspace and Telegram destination.
A publisher's initial listing may contain historical entries, especially on
the Airflow announcements page. Those entries are saved silently with the baseline.
A failed source does not prevent other sources from being saved. The job reports
failures through a nonzero exit status. Pending notifications survive failed
runs and remain eligible even after posts leave the publisher's listing.
A successful send followed by an unconfirmed response or a failed Cassandra
update can result in a duplicate message on the next run. Use the YARN logs
to identify the sources and stages that failed.

## Tests

```bash
python3 -m pip install '.[dev]'
python3 -m pytest
```

To include the integration test, load the schema into a disposable Cassandra
instance on localhost and set `NEWS_READER_TEST_CASSANDRA_PORT` to its port.
