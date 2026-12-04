from collections.abc import Iterator
from datetime import date

from client.listing import ListingEntry, page, read_listing
from model.post import Post

SOURCE = "Stripe Blog"
URL = "https://stripe.com/blog"


def parse(body: bytes) -> Iterator[ListingEntry]:
    entries = []
    for card in page(body).select(".BlogIndexPost"):
        title = card.select_one("a.BlogIndexPost__titleLink[href]")
        if title is None:
            continue
        published = card.select_one("time.BlogIndexPost__date[datetime]")
        published_date = date.min
        if published is not None:
            try:
                published_date = date.fromisoformat(published["datetime"].split("T", 1)[0])
            except ValueError:
                pass
        entries.append((published_date, (title["href"], title.get_text(" ", strip=True))))

    for _, entry in sorted(entries, key=lambda item: item[0], reverse=True):
        yield entry


def read() -> list[Post]:
    return read_listing(SOURCE, URL, parse)
