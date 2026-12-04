from collections.abc import Iterator

from client.listing import ListingEntry, links, page, read_listing
from model.post import Post

SOURCE = "Uber Engineering"
URL = "https://www.uber.com/us/en/blog/engineering/"


def parse(body: bytes) -> Iterator[ListingEntry]:
    return links(page(body), '[data-testid="newsroom-article-feed-card"] a[href]:not([aria-hidden="true"])')


def read() -> list[Post]:
    return read_listing(SOURCE, URL, parse)
