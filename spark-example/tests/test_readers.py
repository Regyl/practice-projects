from types import ModuleType

import pytest

from client import (
    READERS, airflow, clickhouse, confluent, flink, inside_java, linkedin,
    netflix, postgresql, python_org, redis, spark, spotify,
)
from model.post import Post

RSS = b"<rss><channel><item><title>A post</title><link>/post</link></item></channel></rss>"
CASES = [
    (inside_java, '<h2 class="PostHeaderItem-test-title"><a href="https://openjdk.org/post?keep=1&amp;utm_source=test#part">A  post</a></h2>', "https://openjdk.org/post?keep=1#part"),
    (netflix, RSS.replace(b"/post", b"/post?source=rss-test"), "https://netflixtechblog.com/post"),
    (linkedin, '<a href="/blog/engineering/topic">Topic</a><a class="featured-post__headline" href="/post">A post</a>', "https://www.linkedin.com/post"),
    (confluent, RSS, "https://developer.confluent.io/post"),
    (flink, RSS, "https://flink.apache.org/post"),
    (spark, '<div id="content"><article><header class="entry-header"><h3><a href="/post">A post</a></h3></header></article></div>', "https://spark.apache.org/post"),
    (python_org, '<h3><a href="/unrelated">Ignore</a></h3><section class="most-recent-posts"><ul><li><h3><a href="https://blog.python.org/post">A post</a></h3></li></ul></section>', "https://blog.python.org/post"),
    (postgresql, '<div id="pgContentWrap"><h2><a href="/about/news/post/">A post</a></h2></div>', "https://www.postgresql.org/about/news/post/"),
    (clickhouse, '<main id="main"><div>Engineering</div><h3><a href="/blog/post">A post</a></h3><div>Product</div><h3><a href="/blog/other">Ignore</a></h3></main>', "https://clickhouse.com/blog/post"),
    (redis, '<main><a href="/post" class="test_linkOverlay" aria-label="A post"></a></main>', "https://redis.io/post"),
    (airflow, '<main><h1 id="first">Date</h1><p>A post</p><h1 id="second">Date</h1><p>A post</p></main>', "https://airflow.apache.org/announcements/#first"),
    (spotify, '<main><div class="post-card__content"><a href="/post"><h4>A post</h4></a></div></main>', "https://engineering.atspotify.com/post"),
]


@pytest.mark.parametrize(("reader", "body", "url"), CASES, ids=[case[0].SOURCE for case in CASES])
def test_reader(monkeypatch: pytest.MonkeyPatch, reader: ModuleType, body: str | bytes, url: str) -> None:
    body = body.encode() if isinstance(body, str) else body
    monkeypatch.setattr("client.listing.fetch", lambda address: (body, address))

    posts = READERS[reader.SOURCE]()

    expected = [Post(reader.SOURCE, url, "A post")]
    if reader is airflow:
        expected.append(Post(reader.SOURCE, url.replace("#first", "#second"), "A post"))
    assert posts == expected


@pytest.mark.parametrize("source", READERS)
def test_empty_listing_fails(monkeypatch: pytest.MonkeyPatch, source: str) -> None:
    monkeypatch.setattr("client.listing.fetch", lambda url: (b"<empty/>", url))
    with pytest.raises(ValueError, match="no usable posts"):
        READERS[source]()
