# Unified engineering news reader

This one-shot batch reads Inside Java, Netflix TechBlog, LinkedIn Engineering,
Confluent Developer Blog, Apache Flink, Apache Spark, Python.org, PostgreSQL,
ClickHouse Engineering, Redis, Apache Airflow, Spotify Engineering, Uber Engineering,
Stripe Blog, Engineering at Meta, AWS Open Source Blog, AWS Security Blog, and
Cloudflare Blog.
The YARN driver fetches the listings concurrently and stores posts in Cassandra
by source and URL. Every new post is saved as pending before Telegram delivery.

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

From `spark-example`, build the egg with setuptools 61 or later installed:

```bash
python -m pip install 'setuptools>=61'
python setup.py bdist_egg
```

The egg is written to `dist/`. Install the runtime dependencies listed in
`pyproject.toml` in the Python environment available to the YARN driver.
For a manual submission, use the egg alongside its packaged entry point:

```bash
egg=$(find "$PWD/dist" -maxdepth 1 -name '*.egg' -print -quit)
work_dir=$(mktemp -d)
unzip -p "$egg" main.py > "$work_dir/main.py"
spark-submit --master yarn --deploy-mode cluster \
  --conf spark.pyspark.driver.python=/path/to/driver-python \
  --py-files "$egg" --files "$PWD/.env" "$work_dir/main.py"
rm -r "$work_dir"
```

Run one batch at a time for the shared keyspace and Telegram destination.
Each run keeps up to five latest usable, unique posts per publisher.
Newly saved entries are eligible for delivery.
A failed source does not prevent other sources from being saved. The job reports
failures through a nonzero exit status. Pending notifications survive failed
runs and are retried when the same URL appears among the posts kept in a
subsequent publisher fetch.
A successful send followed by an unconfirmed response or a failed Cassandra
update can result in a duplicate message on the next run. Use the YARN logs
to identify the sources and stages that failed.

## Hourly Airflow run

The `spark_news_reader` DAG submits at the top of each hour with one active
run at a time. Airflow waits for the YARN application to finish and records
the outcome in the task log.

From the Ansible control machine, deploy the egg produced by the build and
the existing `.env`. Substitute the actual egg filename:

```bash
cd /home/smith/repos/shell-setup/ansible
ansible-playbook playbooks/spark/deploy-job.yml \
  -e spark_egg_path=/home/smith/repos/practice-projects/spark-example/dist/YOUR_EGG_FILENAME.egg \
  -e spark_env_path=/home/smith/repos/practice-projects/spark-example/.env

ansible-playbook playbooks/airflow/deploy-dag.yml \
  -e '{"dag_path":"/home/smith/repos/practice-projects/airflow-example/spark_news_reader.py","dag_dependencies":[]}'
```

Airflow reads the deployed egg and dotenv file from
`/opt/spark-jobs/news-reader`.

Check that Airflow lists `spark_news_reader` with schedule `0 * * * *` and
reports no import errors. The DAG starts paused on first deployment. On
`erbox-1`, run the DAG locally through Airflow while it is paused:

```bash
sudo -u hadoop env HOME=/var/lib/airflow AIRFLOW_HOME=/var/lib/airflow \
  /opt/airflow/venv/bin/airflow dags test spark_news_reader
```

This runs the real job. Leave the schedule paused until the task log confirms
the YARN application reached `SUCCEEDED`, then unpause the DAG in Airflow.

## Tests

```bash
python3 -m pip install '.[dev]'
python3 -m pytest
```

To include the integration test, load the schema into a disposable Cassandra
instance on localhost and set `NEWS_READER_TEST_CASSANDRA_PORT` to its port.
