import io
import json
import urllib.error

import pytest

from wetter import http


class FakeResponse(io.BytesIO):
    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False


def make_opener(*outcomes):
    """Each outcome is either a payload (returned) or an Exception (raised)."""
    calls = []
    queue = list(outcomes)

    def opener(request, timeout):
        calls.append(request.full_url)
        outcome = queue.pop(0)
        if isinstance(outcome, Exception):
            raise outcome
        return FakeResponse(json.dumps(outcome).encode())

    opener.calls = calls
    return opener


def http_error(code):
    return urllib.error.HTTPError("http://x", code, "err", {}, io.BytesIO(b"nope"))


def test_returns_parsed_json_and_builds_query():
    opener = make_opener({"ok": True})
    result = http.get_json(
        "http://example.test/api", {"models": "a,b", "t": "2026-12-13T18:00"}, opener=opener
    )
    assert result == {"ok": True}
    # commas and colons stay readable in the URL
    assert opener.calls == ["http://example.test/api?models=a,b&t=2026-12-13T18:00"]


def test_retries_on_server_errors_then_succeeds():
    opener = make_opener(http_error(503), urllib.error.URLError("boom"), {"ok": 1})
    waits = []
    assert http.get_json("http://x", opener=opener, sleep=waits.append) == {"ok": 1}
    assert waits == [2, 4]


def test_client_errors_are_not_retried():
    opener = make_opener(http_error(400))
    with pytest.raises(http.HttpError, match="400"):
        http.get_json("http://x", opener=opener, sleep=lambda s: None)
    assert len(opener.calls) == 1


def test_gives_up_after_all_retries():
    opener = make_opener(http_error(429), http_error(429), http_error(429))
    with pytest.raises(http.HttpError, match="after 3 attempts"):
        http.get_json("http://x", opener=opener, sleep=lambda s: None)
