from client.listing import links, page, read_listing

SOURCE = "LinkedIn Engineering"
URL = "https://www.linkedin.com/blog/engineering"


def parse(body):
    return links(page(body), 'a.featured-post__headline[href], a.grid-post__link[href], .post-title a[href]')


def read():
    return read_listing(SOURCE, URL, parse)
