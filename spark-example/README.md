## Run locally
```bash
/home/smith/repos/practice-projects/spark-example/.venv/bin/python /home/smith/repos/practice-projects/spark-example/main.py file:///home/smith/repos/practice-projects/spark-example/fluent_bit_logs.jsonl
```

# Fluent Bit log counts on Spark

The job reads the Airflow export at `hdfs:///user/airflow/fluent_bit_logs.jsonl`.
The HDFS authority comes from the cluster's `fs.defaultFS`. Spark reads the
file through Hadoop and prints the number of lines containing each host in
`erbox-1:erbox-2:erbox-3` order. A line can count toward more than one host.

On the Hadoop controller, submit with the launcher installed by shell-setup.
The submitting user needs read access to the HDFS export.

```bash
spark-submit --master yarn --deploy-mode cluster main.py
```

With the shell-setup Spark deployment playbook, set `spark_job_path` to the
absolute path to `main.py` on the Ansible control machine. To override the
source, pass the path as the first application argument after `main.py` or
as the first item in `spark_job_args` when using the playbook.

In cluster mode, retrieve the counts from the YARN application logs.

```bash
yarn logs -applicationId <application_id>
```
