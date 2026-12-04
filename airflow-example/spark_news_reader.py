"""Run the engineering news reader on Spark/YARN every hour."""

import logging
import os
import shutil
import subprocess
from datetime import datetime, timezone
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZIP_DEFLATED, ZipFile

from airflow.sdk import DAG, task

PROJECT_ROOT = Path("/opt/spark-jobs/news-reader")
SPARK_SUBMIT = Path("/usr/local/bin/spark-submit")
PACKAGES = ("client", "exception", "model", "repository")
log = logging.getLogger(__name__)


def submit_news_reader(project_root: Path, spark_submit: Path) -> None:
    entry_point = project_root / "main.py"
    dotenv = project_root / ".env"
    package_inits = [project_root / package / "__init__.py" for package in PACKAGES]

    for path in [entry_point, dotenv, *package_inits]:
        if not path.is_file() or not os.access(path, os.R_OK):
            raise RuntimeError(f"Expected a readable file at {path}")
    if entry_point.stat().st_size == 0:
        raise RuntimeError(f"Expected a nonempty entry point at {entry_point}")
    if not spark_submit.is_file() or not os.access(spark_submit, os.X_OK):
        raise RuntimeError(f"Expected an executable Spark launcher at {spark_submit}")

    with TemporaryDirectory(prefix="spark-news-reader-") as directory:
        stage = Path(directory)
        archive_path = stage / "news_reader.zip"
        with ZipFile(archive_path, "w", ZIP_DEFLATED) as archive:
            for package in PACKAGES:
                for source in sorted((project_root / package).rglob("*.py")):
                    if source.is_file():
                        archive.write(source, source.relative_to(project_root))

        staged_entry_point = stage / entry_point.name
        staged_dotenv = stage / dotenv.name
        shutil.copyfile(entry_point, staged_entry_point)
        shutil.copyfile(dotenv, staged_dotenv)
        staged_dotenv.chmod(0o600)

        command = [
            str(spark_submit),
            "--master", "yarn",
            "--deploy-mode", "cluster",
            "--conf", "spark.yarn.submit.waitAppCompletion=true",
            "--py-files", str(archive_path),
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
