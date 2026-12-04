import io
import json
from typing import NoReturn
from urllib.error import HTTPError, URLError
from urllib.request import Request

import pytest

from client.telegram import TelegramClient, configured_client
from exception.telegram import TelegramDeliveryError, TelegramRateLimitError
from model.post import Post

POST = Post("A source", "https://example.com/post", "A title")


def test_rate_limit_then_success(monkeypatch: pytest.MonkeyPatch) -> None:
    requests = []
    waited = []
    body = io.BytesIO(b'{"ok": false, "parameters": {"retry_after": 2}}')

    def endpoint(request: Request, timeout: float) -> io.BytesIO:
        requests.append(json.loads(request.data))
        if len(requests) == 1:
            raise HTTPError(request.full_url, 429, "Rate limited", {}, body)
        response = io.BytesIO(b'{"ok": true}')
        response.status = 200
        return response

    monkeypatch.setattr("client.telegram.urlopen", endpoint)
    monkeypatch.setattr("client.telegram.sleep", waited.append)

    TelegramClient("test-token", "test-chat").send(POST)

    assert waited == [2]
    assert len(requests) == 2
    assert requests[0] == requests[1]
    assert requests[0]["text"] == "A source\nA title\nhttps://example.com/post"
    assert requests[0]["chat_id"] == "test-chat"
    assert "parse_mode" not in requests[0]


def test_long_rate_limit_defers_delivery(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(TelegramClient, "_request", staticmethod(
        lambda request: (429, {"parameters": {"retry_after": 90}})
    ))
    with pytest.raises(TelegramRateLimitError):
        TelegramClient("test-token", "test-chat").send(POST)


def test_transport_error_does_not_expose_token(monkeypatch: pytest.MonkeyPatch) -> None:
    waited = []

    def endpoint(request: Request, timeout: float) -> NoReturn:
        raise URLError(request.full_url)

    monkeypatch.setattr("client.telegram.urlopen", endpoint)
    monkeypatch.setattr("client.telegram.sleep", waited.append)
    with pytest.raises(TelegramDeliveryError) as raised:
        TelegramClient("test-token", "test-chat").send(POST)
    assert waited == [30]
    assert "test-token" not in str(raised.value)
    assert raised.value.__suppress_context__


def test_unconfirmed_delivery_then_success(monkeypatch: pytest.MonkeyPatch) -> None:
    responses = iter([b'invalid JSON', b'{"ok": true}'])
    waited = []

    def endpoint(request: Request, timeout: float) -> io.BytesIO:
        response = io.BytesIO(next(responses))
        response.status = 200
        return response

    monkeypatch.setattr("client.telegram.urlopen", endpoint)
    monkeypatch.setattr("client.telegram.sleep", waited.append)

    TelegramClient("test-token", "test-chat").send(POST)

    assert waited == [30]


def test_preflight_config(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("TELEGRAM_BOT_TOKEN", raising=False)
    monkeypatch.delenv("TELEGRAM_CHAT_ID", raising=False)
    assert configured_client() is None

    monkeypatch.setenv("TELEGRAM_CHAT_ID", "test-chat")
    with pytest.raises(ValueError, match="TELEGRAM_BOT_TOKEN"):
        configured_client()
