from client.listing import page, read_listing

SOURCE = "Redis"
URL = "https://redis.io/company/news/"


def parse(body):
    for anchor in page(body).select('main a[class*="_linkOverlay"][href][aria-label]'):
        yield anchor["href"], anchor["aria-label"]


def read():
    return read_listing(SOURCE, URL, parse)
