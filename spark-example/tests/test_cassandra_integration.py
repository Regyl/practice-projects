"""Run against an explicitly configured disposable Cassandra instance."""

import sys
from os import environ
from unittest.mock import Mock
from uuid import uuid4

import pytest

import main
from model.post import Post
from repository.posts import connect

pytestmark = pytest.mark.skipif(
    "NEWS_READER_TEST_CASSANDRA_PORT" not in environ,
    reason="Requires a disposable Cassandra instance with the news_reader schema",
)


def test_batch_lifecycle(monkeypatch):
    monkeypatch.setenv("CASSANDRA_HOST", "127.0.0.1")
    monkeypatch.setenv("CASSANDRA_PORT", environ["NEWS_READER_TEST_CASSANDRA_PORT"])
    monkeypatch.delenv("CASSANDRA_USERNAME", raising=False)
    monkeypatch.delenv("CASSANDRA_PASSWORD", raising=False)
    monkeypatch.delenv("PYSPARK_GATEWAY_PORT", raising=False)
    monkeypatch.setattr(sys, "argv", ["main.py"])
    source = f"working-{uuid4()}"
    recovering = f"recovering-{uuid4()}"
    original = Post(source, "https://example.com/old", "Old")
    new = Post(source, "https://example.com/new", "New")
    recovery = Post(recovering, "https://example.com/seed", "Seed")
    listing = [original]

    def unavailable():
        raise ValueError("Source unavailable")

    def flaky_baseline():
        yield recovery
        raise RuntimeError("Interrupted while writing baseline")

    monkeypatch.setattr(main, "READERS", {source: lambda: list(listing), recovering: unavailable})
    monkeypatch.setattr(main, "configured_client", lambda: None)
    with connect() as repository:
        with pytest.raises(RuntimeError, match="Interrupted"):
            repository.save(recovering, flaky_baseline())

    assert main.main() == 1
    listing.append(new)
    monkeypatch.setitem(main.READERS, recovering, lambda: [recovery])
    assert main.main() == 0
    assert main.main() == 0

    with connect() as repository:
        assert list(repository.pending(source)) == [new]
        assert list(repository.pending(recovering)) == []

    listing.remove(new)
    delivered = []

    def failed_delivery(post):
        raise RuntimeError("Telegram unavailable")

    telegram = Mock()
    telegram.send.side_effect = failed_delivery
    monkeypatch.setattr(main, "configured_client", lambda: telegram)
    assert main.main() == 1

    telegram.send.side_effect = delivered.append
    assert main.main() == 0
    assert main.main() == 0
    assert delivered == [new]
