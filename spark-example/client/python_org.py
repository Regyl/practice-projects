from collections.abc import Iterator

from client.listing import ListingEntry, links, page, read_listing
from model.post import Post

SOURCE = "Python.org"
URL = "https://www.python.org/blogs/"


def parse(body: bytes) -> Iterator[ListingEntry]:
    return links(page(body), '.most-recent-posts li h3 a[href]')


def read() -> list[Post]:
    return read_listing(SOURCE, URL, parse)
