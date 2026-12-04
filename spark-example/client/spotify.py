from collections.abc import Iterator

from client.listing import ListingEntry, newest_first, page, read_listing
from model.post import Post

SOURCE = "Spotify Engineering"
URL = "https://engineering.atspotify.com/"


def parse(body: bytes) -> Iterator[ListingEntry]:
    document = page(body)
    headings = document.select("main .sticky-post__content a[href] > h4, main .post-card__content a[href] > h4")
    entries = []
    for heading in headings:
        card = heading.find_parent(class_=["sticky-post__content", "post-card__content"])
        date_element = card.select_one(".sticky-post__date, .post-card__date")
        entries.append(((heading.parent["href"], heading.get_text(" ", strip=True)), date_element))
    return newest_first(entries)


def read() -> list[Post]:
    return read_listing(SOURCE, URL, parse)
