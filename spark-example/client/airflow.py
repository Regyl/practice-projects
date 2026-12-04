from client.listing import page, read_listing

SOURCE = "Apache Airflow"
URL = "https://airflow.apache.org/announcements/"


def parse(body):
    for heading in page(body).select("main h1[id]"):
        paragraph = heading.find_next_sibling()
        if paragraph and paragraph.name == "p":
            yield "#" + heading["id"], paragraph.get_text(" ", strip=True)


def read():
    return read_listing(SOURCE, URL, parse)
