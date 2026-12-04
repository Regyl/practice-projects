from collections.abc import Iterator

from client.listing import ListingEntry, page, read_listing
from model.post import Post

SOURCE = "ClickHouse Engineering"
URL = "https://clickhouse.com/blog?category=engineering"


def parse(body: bytes) -> Iterator[ListingEntry]:
    for heading in page(body).select("#main h2, #main h3"):
        label = heading.find_previous_sibling()
        anchor = heading.select_one('a[href^="/blog/"]')
        if anchor and label and label.get_text(" ", strip=True) == "Engineering":
            yield anchor["href"], anchor.get_text(" ", strip=True)


def read() -> list[Post]:
    return read_listing(SOURCE, URL, parse)
