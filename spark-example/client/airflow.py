from collections.abc import Iterator

from client.listing import ListingEntry, page, read_listing
from model.post import Post

SOURCE = "Apache Airflow"
URL = "https://airflow.apache.org/announcements/"


def parse(body: bytes) -> Iterator[ListingEntry]:
    for heading in page(body).select("main h1[id]"):
        paragraph = heading.find_next_sibling()
        if paragraph and paragraph.name == "p":
            yield "#" + heading["id"], paragraph.get_text(" ", strip=True)


def read() -> list[Post]:
    return read_listing(SOURCE, URL, parse)
