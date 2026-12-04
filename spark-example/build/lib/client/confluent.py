from client.listing import feed_entries, read_listing

SOURCE = "Confluent Developer Blog"
URL = "https://developer.confluent.io/blog/rss.xml"


def read():
    return read_listing(SOURCE, URL, feed_entries)
