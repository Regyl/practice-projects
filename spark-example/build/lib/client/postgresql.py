from client.listing import links, page, read_listing

SOURCE = "PostgreSQL"
URL = "https://www.postgresql.org/about/newsarchive/"


def parse(body):
    return links(page(body), '#pgContentWrap h2 a[href^="/about/news/"]')


def read():
    return read_listing(SOURCE, URL, parse)
