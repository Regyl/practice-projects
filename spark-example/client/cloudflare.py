from client.listing import feed_entries, read_listing
from model.post import Post

SOURCE = "Cloudflare Blog"
URL = "https://blog.cloudflare.com/rss/"


def read() -> list[Post]:
    return read_listing(SOURCE, URL, feed_entries)
