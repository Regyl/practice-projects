from collections.abc import Iterator

from client.listing import ListingEntry, page, read_listing
from model.post import Post

SOURCE = "Redis"
URL = "https://redis.io/company/news/"


def parse(body: bytes) -> Iterator[ListingEntry]:
    for anchor in page(body).select('main a[class*="_linkOverlay"][href][aria-label]'):
        yield anchor["href"], anchor["aria-label"]


def read() -> list[Post]:
    return read_listing(SOURCE, URL, parse)
