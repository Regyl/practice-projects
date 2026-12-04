from client.listing import feed_entries, read_listing
from model.post import Post

SOURCE = "AWS Open Source Blog"
URL = "https://aws.amazon.com/blogs/opensource/feed/"


def read() -> list[Post]:
    return read_listing(SOURCE, URL, feed_entries)
