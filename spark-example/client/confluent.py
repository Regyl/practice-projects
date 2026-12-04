from client.listing import feed_entries, read_listing
from model.post import Post

SOURCE = "Confluent Developer Blog"
URL = "https://developer.confluent.io/blog/rss.xml"


def read() -> list[Post]:
    return read_listing(SOURCE, URL, feed_entries)
