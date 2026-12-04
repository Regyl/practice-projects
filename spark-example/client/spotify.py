from client.listing import page, read_listing

SOURCE = "Spotify Engineering"
URL = "https://engineering.atspotify.com/"


def parse(body):
    document = page(body)
    for heading in document.select("main .sticky-post__content a[href] > h4, main .post-card__content a[href] > h4"):
        yield heading.parent["href"], heading.get_text(" ", strip=True)


def read():
    return read_listing(SOURCE, URL, parse)
