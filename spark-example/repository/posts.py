"""Cassandra storage for posts and delivery state."""

from __future__ import annotations

from collections.abc import Iterable, Iterator
from contextlib import contextmanager
from datetime import datetime, timezone
from os import environ
from typing import TYPE_CHECKING

from model.post import Post

if TYPE_CHECKING:
    from cassandra.cluster import Session


@contextmanager
def connect() -> Iterator[PostRepository]:
    from cassandra import ConsistencyLevel
    from cassandra.auth import PlainTextAuthProvider
    from cassandra.cluster import EXEC_PROFILE_DEFAULT, Cluster, ExecutionProfile

    username = environ.get("CASSANDRA_USERNAME")
    password = environ.get("CASSANDRA_PASSWORD")
    if bool(username) != bool(password):
        raise ValueError("Set both CASSANDRA_USERNAME and CASSANDRA_PASSWORD")
    auth = PlainTextAuthProvider(username, password) if username else None
    profile = ExecutionProfile(
        consistency_level=ConsistencyLevel.LOCAL_QUORUM,
        serial_consistency_level=ConsistencyLevel.LOCAL_SERIAL,
    )
    with Cluster(
        contact_points=[environ.get("CASSANDRA_HOST", "192.168.1.142")],
        port=int(environ.get("CASSANDRA_PORT", "9042")),
        auth_provider=auth,
        execution_profiles={EXEC_PROFILE_DEFAULT: profile},
    ) as cluster:
        yield PostRepository(cluster.connect("news_reader"))


class PostRepository:
    def __init__(self, session: Session) -> None:
        self.session = session
        self.insert = session.prepare(
            "INSERT INTO posts (source, url, title, discovered_at, notification_state) "
            "VALUES (?, ?, ?, ?, 'pending') IF NOT EXISTS"
        )
        self.select_pending = session.prepare(
            "SELECT title, notification_state FROM posts WHERE source = ? AND url = ?"
        )
        self.sent = session.prepare(
            "UPDATE posts SET notification_state = 'sent' WHERE source = ? AND url = ?"
        )

    def save(self, source: str, posts: Iterable[Post]) -> int:
        discovered_at = datetime.now(timezone.utc)
        added = 0
        for post in posts:
            result = self.session.execute(
                self.insert, (source, post.url, post.title, discovered_at)
            )
            added += int(result.was_applied)
        return added

    def pending(self, source: str, urls: Iterable[str]) -> Iterator[Post]:
        for url in dict.fromkeys(urls):
            row = self.session.execute(self.select_pending, (source, url)).one()
            if row is not None and row.notification_state == "pending":
                yield Post(source, url, row.title)

    def mark_sent(self, post: Post) -> None:
        self.session.execute(self.sent, (post.source, post.url))
