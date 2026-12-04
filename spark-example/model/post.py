from dataclasses import dataclass


@dataclass(frozen=True)
class Post:
    source: str
    url: str
    title: str
