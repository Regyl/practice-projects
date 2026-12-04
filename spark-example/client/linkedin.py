from collections.abc import Iterator

from client.listing import ListingEntry, links, page, read_listing
from model.post import Post

SOURCE = "LinkedIn Engineering"
URL = "https://www.linkedin.com/blog/engineering"


def parse(body: bytes) -> Iterator[ListingEntry]:
    return links(page(body), 'a.featured-post__headline[href], a.grid-post__link[href], .post-title a[href]')


def read() -> list[Post]:
    return read_listing(SOURCE, URL, parse)
