from collections.abc import Iterator

from client.listing import ListingEntry, links, page, read_listing
from model.post import Post

SOURCE = "PostgreSQL"
URL = "https://www.postgresql.org/about/newsarchive/"


def parse(body: bytes) -> Iterator[ListingEntry]:
    return links(page(body), '#pgContentWrap h2 a[href^="/about/news/"]')


def read() -> list[Post]:
    return read_listing(SOURCE, URL, parse)
