from urllib.parse import urlsplit, urlunsplit

from client.listing import feed_entries, read_listing

SOURCE = "Netflix TechBlog"
URL = "https://netflixtechblog.com/feed"


def parse(body):
    for href, title in feed_entries(body):
        if href:
            url = urlsplit(href)
            query = "&".join(field for field in url.query.split("&") if not field.startswith("source=rss"))
            href = urlunsplit(url._replace(query=query))
        yield href, title


def read():
    return read_listing(SOURCE, URL, parse)
