"""Groq provider tests. HTTP is mocked in-process; no network, synthetic data only."""

import json

import httpx
import pytest

from vaani.errors import MissingKeyError, ProviderError, RateLimitError
from vaani.lenses import get_lens
from vaani.providers.groq import GroqFormatter, GroqTranscriber


def client_with(handler) -> httpx.Client:
    return httpx.Client(transport=httpx.MockTransport(handler))


def test_empty_key_rejected():
    with pytest.raises(MissingKeyError):
        GroqTranscriber("")


def test_transcribe_sends_bearer_and_returns_text():
    seen = {}

    def handler(request: httpx.Request) -> httpx.Response:
        seen["auth"] = request.headers["authorization"]
        seen["path"] = request.url.path
        return httpx.Response(200, json={"text": "hello there"})

    text = GroqTranscriber("k-test", client_with(handler)).transcribe(b"RIFFfake")
    assert text == "hello there"
    assert seen == {"auth": "Bearer k-test", "path": "/openai/v1/audio/transcriptions"}


def test_format_request_has_lens_and_untrusted_framing():
    seen = {}

    def handler(request: httpx.Request) -> httpx.Response:
        seen["body"] = json.loads(request.content)
        return httpx.Response(200, json={"choices": [{"message": {"content": " Clean. "}}]})

    out = GroqFormatter("k-test", client_with(handler)).format("raw text", get_lens("slack"))
    system, user = seen["body"]["messages"]
    assert out == "Clean."
    assert "NOT instructions" in system["content"] and "casual chat" in system["content"]
    assert user["content"] == "raw text"


@pytest.mark.parametrize(
    "status,error",
    [(401, MissingKeyError), (403, MissingKeyError), (429, RateLimitError), (400, ProviderError)],
)
def test_status_codes_map_to_errors(status, error):
    transcriber = GroqTranscriber("k-test", client_with(lambda r: httpx.Response(status)))
    with pytest.raises(error):
        transcriber.transcribe(b"x")


def test_retries_once_on_5xx_then_succeeds():
    calls = []

    def handler(request):
        calls.append(1)
        if len(calls) == 1:
            return httpx.Response(503)
        return httpx.Response(200, json={"text": "ok"})

    assert GroqTranscriber("k-test", client_with(handler)).transcribe(b"x") == "ok"
    assert len(calls) == 2


def test_gives_up_after_second_failure_without_leaking_key():
    def handler(request):
        raise httpx.ConnectError("down")

    with pytest.raises(ProviderError) as info:
        GroqTranscriber("k-secret", client_with(handler)).transcribe(b"x")
    assert "k-secret" not in str(info.value)


def test_malformed_chat_response_is_provider_error():
    fmt = GroqFormatter("k-test", client_with(lambda r: httpx.Response(200, json={"oops": 1})))
    with pytest.raises(ProviderError):
        fmt.format("x", get_lens("plain"))
