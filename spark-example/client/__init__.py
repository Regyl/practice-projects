from client import (
    airflow, clickhouse, confluent, flink, inside_java, linkedin, netflix,
    postgresql, python_org, redis, spark, spotify,
)

READERS = {
    reader.SOURCE: reader.read
    for reader in (
        inside_java, netflix, linkedin, confluent, flink, spark, python_org,
        postgresql, clickhouse, redis, airflow, spotify,
    )
}
