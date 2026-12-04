from collections.abc import Iterator

from client.listing import ListingEntry, links, page, read_listing
from model.post import Post

SOURCE = "Inside Java"
URL = "https://inside.java/"


def parse(body: bytes) -> Iterator[ListingEntry]:
    return links(page(body), 'h2[class*="PostHeaderItem-"][class*="-title"] a[href]')


def read() -> list[Post]:
    return read_listing(SOURCE, URL, parse)
