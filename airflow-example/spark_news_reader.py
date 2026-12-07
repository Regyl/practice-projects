"""Run the engineering news reader on Spark/YARN every hour."""

import logging
import os
import shutil
import subprocess
from datetime import datetime, timezone
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from airflow.sdk import DAG, task

PROJECT_ROOT = Path("/opt/spark-jobs/news-reader")
SPARK_SUBMIT = Path("/usr/local/bin/spark-submit")
log = logging.getLogger(__name__)


def submit_news_reader(project_root: Path, spark_submit: Path) -> None:
    egg = project_root / "news_reader.egg"
    dotenv = project_root / ".env"

    for path in (egg, dotenv):
        if not path.is_file() or not os.access(path, os.R_OK):
            raise RuntimeError(f"Expected a readable file at {path}")
    if not spark_submit.is_file() or not os.access(spark_submit, os.X_OK):
        raise RuntimeError(f"Expected an executable Spark launcher at {spark_submit}")

    with TemporaryDirectory(prefix="spark-news-reader-") as directory:
        stage = Path(directory)
        staged_egg = stage / egg.name
        staged_entry_point = stage / "main.py"
        staged_dotenv = stage / dotenv.name
        shutil.copyfile(egg, staged_egg)
        with ZipFile(staged_egg) as archive:
            script = archive.read("main.py")
        if not script:
            raise RuntimeError(f"Expected a nonempty main.py in {egg}")
        staged_entry_point.write_bytes(script)
        shutil.copyfile(dotenv, staged_dotenv)
        staged_dotenv.chmod(0o600)

        command = [
            str(spark_submit),
            "--master", "yarn",
            "--deploy-mode", "cluster",
            "--conf", "spark.yarn.submit.waitAppCompletion=true",
            "--py-files", str(staged_egg),
            "--files", str(staged_dotenv),
            str(staged_entry_point),
        ]
        with subprocess.Popen(
            command, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, errors="replace"
        ) as process:
            assert process.stdout is not None
            for line in process.stdout:
                log.info("%s", line.rstrip("\r\n"))
            return_code = process.wait()
        if return_code:
            raise subprocess.CalledProcessError(return_code, command)


with DAG(
    dag_id="spark_news_reader",
    description="Fetch engineering news and deliver pending Telegram notifications",
    schedule="0 * * * *",
    start_date=datetime(2026, 12, 4, tzinfo=timezone.utc),
    catchup=False,
    max_active_runs=1,
    is_paused_upon_creation=True,
    tags=["spark", "yarn", "custom"],
) as dag:

    @task(retries=0)
    def run_news_reader() -> None:
        submit_news_reader(PROJECT_ROOT, SPARK_SUBMIT)

    run_news_reader()
