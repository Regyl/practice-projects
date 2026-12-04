from collections.abc import Iterator

from client.listing import ListingEntry, newest_first, page, read_listing
from model.post import Post

SOURCE = "LinkedIn Engineering"
URL = "https://www.linkedin.com/blog/engineering"


def parse(body: bytes) -> Iterator[ListingEntry]:
    document = page(body)
    anchors = document.select("a.featured-post__headline[href], a.grid-post__link[href], .post-title a[href]")
    entries = []
    for anchor in anchors:
        card = anchor.find_parent(class_=["featured-post", "grid-post"])
        date_element = card.select_one(".featured-post__date, .grid-post__date") if card else None
        entries.append(((anchor.get("href"), anchor.get_text(" ", strip=True)), date_element))
    return newest_first(entries)


def read() -> list[Post]:
    return read_listing(SOURCE, URL, parse)
