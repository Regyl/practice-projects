from client import (
    airflow, aws_open_source, aws_security, clickhouse, cloudflare, confluent,
    engineering_at_meta, flink, inside_java, linkedin, netflix,
    postgresql, python_org, redis, spark, spotify, stripe, uber,
)

READERS = {
    reader.SOURCE: reader.read
    for reader in (
        inside_java, netflix, linkedin, confluent, flink, spark, python_org,
        postgresql, clickhouse, redis, airflow, spotify, uber, stripe,
        engineering_at_meta, aws_open_source, aws_security, cloudflare,
    )
}
