"""Fetch one batch of engineering news on the Spark/YARN driver."""

import argparse
import logging
from collections.abc import Callable, Iterator, Mapping
from concurrent.futures import Future, ThreadPoolExecutor, as_completed
from os import environ
from pathlib import Path
from dotenv import load_dotenv

from client import READERS
from client.telegram import TelegramClient, configured_client
from exception.telegram import TelegramRateLimitError
from model.post import Post
from repository.posts import PostRepository, connect

log = logging.getLogger(__name__)
Readers = Mapping[str, Callable[[], list[Post]]]


def fetch_all(readers: Readers) -> Iterator[tuple[str, Future[list[Post]]]]:
    if not readers:
        return

    with ThreadPoolExecutor(max_workers=len(readers), thread_name_prefix="publisher") as executor:
        futures = {executor.submit(read): source for source, read in readers.items()}
        for future in as_completed(futures):
            yield futures[future], future


def run(repository: PostRepository, telegram: TelegramClient | None, readers: Readers) -> set[str]:
    failed = set()
    fetched_urls: dict[str, list[str]] = {}
    for source, future in fetch_all(readers):
        try:
            posts = future.result()
            if telegram:
                fetched_urls[source] = [post.url for post in posts]
            added = repository.save(source, posts)
            log.info("%s: fetched %d, saved %d", source, len(posts), added)
        except Exception:
            failed.add(source)
            log.exception("%s: ingestion failed", source)

    if telegram:
        for source in readers:
            try:
                for post in repository.pending(source, fetched_urls.get(source, ())):
                    telegram.send(post)
                    repository.mark_sent(post)
            except TelegramRateLimitError:
                failed.add(source)
                log.warning("%s: Telegram rate limit reached, deferring remaining deliveries", source)
                break
            except Exception:
                failed.add(source)
                log.exception("%s: notification delivery failed", source)
    return failed


def main() -> int:
    if "PYSPARK_GATEWAY_PORT" in environ and Path(".env").is_file():
        load_dotenv(Path(".env").resolve())
    else:
        load_dotenv()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s %(message)s")

    # Spark's YARN ApplicationMaster waits for a context from the driver.
    spark = None
    try:
        if "PYSPARK_GATEWAY_PORT" in environ:
            from pyspark import SparkContext

            spark = SparkContext(appName="Unified News Reader")
        return execute()
    finally:
        if spark is not None:
            spark.stop()


def execute() -> int:
    try:
        telegram = configured_client()
        with connect() as repository:
            failed = run(repository, telegram, READERS)
    except Exception:
        log.exception("Batch could not run")
        return 1

    if failed:
        log.error("Batch failed for: %s", ", ".join(sorted(failed)))
    return int(bool(failed))


if __name__ == "__main__":
    raise SystemExit(main())
