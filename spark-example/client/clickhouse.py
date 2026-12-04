from client.listing import page, read_listing

SOURCE = "ClickHouse Engineering"
URL = "https://clickhouse.com/blog?category=engineering"


def parse(body):
    for heading in page(body).select("#main h2, #main h3"):
        label = heading.find_previous_sibling()
        anchor = heading.select_one('a[href^="/blog/"]')
        if anchor and label and label.get_text(" ", strip=True) == "Engineering":
            yield anchor["href"], anchor.get_text(" ", strip=True)


def read():
    return read_listing(SOURCE, URL, parse)
