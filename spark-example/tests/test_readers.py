from types import ModuleType

import pytest

from client import (
    READERS, airflow, aws_open_source, aws_security, clickhouse, cloudflare,
    confluent, engineering_at_meta, flink, inside_java, linkedin,
    netflix, postgresql, python_org, redis, spark, spotify, stripe, uber,
)
from model.post import Post

RSS = b"<rss><channel><item><title>A post</title><link>/post</link></item></channel></rss>"


def test_stripe_orders_and_deduplicates_posts(monkeypatch: pytest.MonkeyPatch) -> None:
    body = b"""
    <article class="BlogIndexPost BlogIndexPost--variantFeatured">
        <a class="BlogIndexPost__titleLink" href="/blog/featured">Featured post</a>
        <time class="BlogIndexPost__date" datetime="2026-12-01T00:00-08:00"></time>
    </article>
    <article class="BlogIndexPost">
        <a class="BlogIndexPost__titleLink" href="/blog/new?utm_source=index">New post</a>
        <time class="BlogIndexPost__date" datetime="2026-12-03T00:00-08:00"></time>
    </article>
    <article class="BlogIndexPost">
        <a class="BlogIndexPost__titleLink" href="https://stripe.com/blog/new">New post</a>
        <time class="BlogIndexPost__date" datetime="2026-12-03T00:00-08:00"></time>
    </article>
    """
    monkeypatch.setattr("client.listing.fetch", lambda url: (body, url))

    assert READERS[stripe.SOURCE]() == [
        Post(stripe.SOURCE, "https://stripe.com/blog/new", "New post"),
        Post(stripe.SOURCE, "https://stripe.com/blog/featured", "Featured post"),
    ]


CASES = [
    (
        uber,
        '<a href="/us/en/blog/engineering/">Engineering</a>'
        '<div data-testid="newsroom-article-feed-card">'
        '<a href="/us/en/blog/post/?utm_source=test">A post</a>'
        '<a href="/us/en/blog/post/" aria-hidden="true"></a>'
        '</div><a href="?page=2">Next</a>',
        "https://www.uber.com/us/en/blog/post/",
    ),
    (inside_java, '<h2 class="PostHeaderItem-test-title"><a href="https://openjdk.org/post?keep=1&amp;utm_source=test#part">A  post</a></h2>', "https://openjdk.org/post?keep=1#part"),
    (netflix, RSS.replace(b"/post", b"/post?source=rss-test"), "https://netflixtechblog.com/post"),
    (linkedin, '<a href="/blog/engineering/topic">Topic</a><a class="featured-post__headline" href="/post">A post</a>', "https://www.linkedin.com/post"),
    (confluent, RSS, "https://developer.confluent.io/post"),
    (engineering_at_meta, RSS, "https://engineering.fb.com/post"),
    (aws_open_source, RSS, "https://aws.amazon.com/post"),
    (aws_security, RSS, "https://aws.amazon.com/post"),
    (cloudflare, RSS, "https://blog.cloudflare.com/post"),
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


def test_reader_limits_usable_unique_posts(monkeypatch: pytest.MonkeyPatch) -> None:
    items = [
        ("javascript:invalid", "Invalid URL"),
        ("/no-title", ""),
        ("/post/1?utm_source=feed", "Post 1"),
        ("/post/1", "Duplicate"),
        *((f"/post/{number}", f"Post {number}") for number in range(2, 8)),
    ]
    feed = "".join(f"<item><title>{title}</title><link>{url}</link></item>" for url, title in items)
    body = f"<rss><channel>{feed}</channel></rss>".encode()
    monkeypatch.setattr("client.listing.fetch", lambda url: (body, url))

    assert READERS[flink.SOURCE]() == [
        Post(flink.SOURCE, f"https://flink.apache.org/post/{number}", f"Post {number}")
        for number in range(1, 6)
    ]


@pytest.mark.parametrize("reader", [spotify, linkedin])
def test_older_featured_post_does_not_displace_recent_posts(
    monkeypatch: pytest.MonkeyPatch, reader: ModuleType
) -> None:
    if reader is spotify:
        featured = (
            '<div class="sticky-post__content"><div class="sticky-post__date">Jan 1, 2025</div>'
            '<a href="/featured"><h4>Featured</h4></a></div>'
        )
        card = (
            '<div class="post-card__content"><div class="post-card__date">Jan {day}, 2025</div>'
            '<a href="/{day}"><h4>Post {day}</h4></a></div>'
        )
    else:
        featured = '<section class="featured-post"><a class="featured-post__headline" href="/featured">Featured</a></section>'
        card = (
            '<div class="grid-post"><a class="grid-post__link" href="/{day}">Post {day}</a>'
            '<p class="grid-post__date">Jan {day}, 2025</p></div>'
        )
    cards = "".join(card.format(day=day) for day in [5, 6, 4, 3, 2])
    body = f"<main>{featured}{cards}</main>".encode()
    monkeypatch.setattr("client.listing.fetch", lambda url: (body, url))

    assert [post.title for post in READERS[reader.SOURCE]()] == [
        f"Post {day}" for day in range(6, 1, -1)
    ]
