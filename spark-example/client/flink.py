from client.listing import feed_entries, read_listing

SOURCE = "Apache Flink"
URL = "https://flink.apache.org/posts/index.xml"


def read():
    return read_listing(SOURCE, URL, feed_entries)
