from collections.abc import Iterator

from client.listing import ListingEntry, page, read_listing
from model.post import Post

SOURCE = "Spotify Engineering"
URL = "https://engineering.atspotify.com/"


def parse(body: bytes) -> Iterator[ListingEntry]:
    document = page(body)
    for heading in document.select("main .sticky-post__content a[href] > h4, main .post-card__content a[href] > h4"):
        yield heading.parent["href"], heading.get_text(" ", strip=True)


def read() -> list[Post]:
    return read_listing(SOURCE, URL, parse)
