from client.listing import feed_entries, read_listing
from model.post import Post

SOURCE = "Engineering at Meta"
URL = "https://engineering.fb.com/feed/"


def read() -> list[Post]:
    return read_listing(SOURCE, URL, feed_entries)
