from client.listing import links, page, read_listing

SOURCE = "Apache Spark"
URL = "https://spark.apache.org/news/"


def parse(body):
    return links(page(body), '#content article .entry-header h3 a[href]')


def read():
    return read_listing(SOURCE, URL, parse)
