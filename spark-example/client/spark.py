from collections.abc import Iterator

from client.listing import ListingEntry, links, page, read_listing
from model.post import Post

SOURCE = "Apache Spark"
URL = "https://spark.apache.org/news/"


def parse(body: bytes) -> Iterator[ListingEntry]:
    return links(page(body), '#content article .entry-header h3 a[href]')


def read() -> list[Post]:
    return read_listing(SOURCE, URL, parse)
