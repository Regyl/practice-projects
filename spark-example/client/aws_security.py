from client.listing import feed_entries, read_listing
from model.post import Post

SOURCE = "AWS Security Blog"
URL = "https://aws.amazon.com/blogs/security/feed/"


def read() -> list[Post]:
    return read_listing(SOURCE, URL, feed_entries)
