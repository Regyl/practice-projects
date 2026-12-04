from client.listing import feed_entries, read_listing
from model.post import Post

SOURCE = "Apache Flink"
URL = "https://flink.apache.org/posts/index.xml"


def read() -> list[Post]:
    return read_listing(SOURCE, URL, feed_entries)
