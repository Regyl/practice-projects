from client.listing import links, page, read_listing

SOURCE = "Inside Java"
URL = "https://inside.java/"


def parse(body):
    return links(page(body), 'h2[class*="PostHeaderItem-"][class*="-title"] a[href]')


def read():
    return read_listing(SOURCE, URL, parse)
