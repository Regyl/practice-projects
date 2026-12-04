from client.listing import links, page, read_listing

SOURCE = "Python.org"
URL = "https://www.python.org/blogs/"


def parse(body):
    return links(page(body), '.most-recent-posts li h3 a[href]')


def read():
    return read_listing(SOURCE, URL, parse)
