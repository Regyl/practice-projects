"""Telegram Bot API delivery with bounded retries."""

from __future__ import annotations

import json
from os import environ
from time import sleep
from typing import TypedDict
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from exception.telegram import TelegramDeliveryError, TelegramRateLimitError
from model.post import Post

MAX_RATE_LIMIT_WAIT = 30
DELIVERY_RETRY_DELAY = 30
MAX_MESSAGE_LENGTH = 4096


class _RetryParameters(TypedDict, total=False):
    retry_after: int


class _TelegramResponse(TypedDict, total=False):
    ok: bool
    parameters: _RetryParameters


def configured_client() -> TelegramClient | None:
    token = environ.get("TELEGRAM_BOT_TOKEN")
    chat_id = environ.get("TELEGRAM_CHAT_ID")
    if bool(token) != bool(chat_id):
        raise ValueError("Set both TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID")
    return TelegramClient(token, chat_id) if token else None


class TelegramClient:
    def __init__(self, token: str, chat_id: str, api_root: str = "https://api.telegram.org") -> None:
        self.endpoint = f"{api_root}/bot{token}/sendMessage"
        self.chat_id = chat_id

    def send(self, post: Post) -> None:
        available = MAX_MESSAGE_LENGTH - len(post.source) - len(post.url) - 2
        if available < 1:
            raise TelegramDeliveryError("Post URL exceeds Telegram message limit")
        payload = {
            "chat_id": self.chat_id,
            "text": f"{post.source}\n{post.title[:available]}\n{post.url}",
            "link_preview_options": {"is_disabled": True},
        }
        request = Request(
            self.endpoint,
            data=json.dumps(payload).encode(),
            headers={"Content-Type": "application/json"},
        )
        for attempt in range(2):
            try:
                status, response = self._request(request)
                if status == 200 and response.get("ok") is True:
                    return
                if status == 429:
                    delay = response.get("parameters", {}).get("retry_after")
                    if attempt == 0 and type(delay) is int and 0 <= delay <= MAX_RATE_LIMIT_WAIT:
                        sleep(delay)
                        continue
                    raise TelegramRateLimitError("Telegram rate limit reached")
                raise TelegramDeliveryError(f"Telegram rejected delivery (HTTP {status})")
            except (URLError, TimeoutError, OSError, ValueError, AttributeError):
                # Transport exceptions may include the URL, which contains the token.
                if attempt == 1:
                    raise TelegramDeliveryError("Telegram delivery could not be confirmed") from None
                sleep(DELIVERY_RETRY_DELAY)

    @staticmethod
    def _request(request: Request) -> tuple[int, _TelegramResponse]:
        try:
            with urlopen(request, timeout=15) as response:
                return response.status, json.load(response)
        except HTTPError as error:
            with error:
                try:
                    return error.code, json.load(error)
                except ValueError:
                    return error.code, {}
