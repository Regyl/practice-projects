"""Shared transport and normalization for publisher listings."""

from collections.abc import Callable, Iterable, Iterator
from datetime import datetime
from time import sleep
from urllib.error import HTTPError, URLError
from urllib.parse import unquote_plus, urljoin, urlsplit, urlunsplit
from urllib.request import Request, urlopen
from xml.etree import ElementTree

from bs4 import BeautifulSoup, Tag

from model.post import Post

USER_AGENT = "YarnNewsReader/1.0"
RETRYABLE = {408, 429, 500, 502, 503, 504}
MAX_BYTES = 16 * 1024 * 1024
MAX_POSTS = 5
TRACKING = {"fbclid", "gclid", "mc_cid", "mc_eid"}
ListingEntry = tuple[str | None, str | None]


def fetch(url: str) -> tuple[bytes, str]:
    request = Request(url, headers={"User-Agent": USER_AGENT})
    for attempt in range(3):
        try:
            with urlopen(request, timeout=15) as response:
                body = response.read(MAX_BYTES + 1)
                if len(body) > MAX_BYTES:
                    raise ValueError("Publisher response exceeds size limit")
                return body, response.url
        except HTTPError as error:
            status = error.code
            error.close()
            if status not in RETRYABLE or attempt == 2:
                raise
        except (URLError, TimeoutError):
            if attempt == 2:
                raise
        sleep(2 ** attempt)


def normalize_url(base: str, href: str) -> str | None:
    try:
        parts = urlsplit(urljoin(base, href.strip()))
        if parts.scheme not in {"http", "https"} or not parts.hostname or parts.username is not None:
            return None
        query = []
        for field in parts.query.split("&"):
            key = unquote_plus(field.partition("=")[0]).lower()
            if not key.startswith("utm_") and key not in TRACKING:
                query.append(field)
        return urlunsplit((parts.scheme, parts.netloc.lower(), parts.path or "/", "&".join(query), parts.fragment))
    except ValueError:
        return None


def normalize_posts(source: str, base: str, entries: Iterable[ListingEntry]) -> list[Post]:
    posts = {}
    for href, title in entries:
        if not href or not title:
            continue
        url = normalize_url(base, href)
        title = " ".join(title.split())
        if url and title:
            posts.setdefault(url, Post(source, url, title))
    if not posts:
        raise ValueError("Listing contains no usable posts")
    return list(posts.values())


def page(body: bytes) -> BeautifulSoup:
    return BeautifulSoup(body, "html.parser")


def links(document: BeautifulSoup, selector: str) -> Iterator[ListingEntry]:
    for anchor in document.select(selector):
        yield anchor.get("href"), anchor.get_text(" ", strip=True)


def newest_first(entries: Iterable[tuple[ListingEntry, Tag | None]]) -> Iterator[ListingEntry]:
    ranked = []
    for entry, date_element in entries:
        published = datetime.min
        if date_element:
            try:
                published = datetime.strptime(date_element.get_text(" ", strip=True), "%b %d, %Y")
            except ValueError:
                pass
        ranked.append((published, entry))
    for _, entry in sorted(ranked, key=lambda item: item[0], reverse=True):
        yield entry


def feed_entries(body: bytes) -> Iterator[ListingEntry]:
    root = ElementTree.fromstring(body)
    for entry in root.findall("./channel/item"):
        yield entry.findtext("link"), entry.findtext("title")
    atom = {"a": "http://www.w3.org/2005/Atom"}
    for entry in root.findall("a:entry", atom):
        for link in entry.findall("a:link", atom):
            if link.get("rel", "alternate") == "alternate":
                yield link.get("href"), entry.findtext("a:title", namespaces=atom)
                break


def read_listing(
    source: str, url: str, parse: Callable[[bytes], Iterable[ListingEntry]]
) -> list[Post]:
    body, base = fetch(url)
    return normalize_posts(source, base, parse(body))[:MAX_POSTS]
