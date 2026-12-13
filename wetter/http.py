"""Minimal JSON-over-HTTP helper (standard library only) with retries."""

from __future__ import annotations

import json
import logging
import time
import urllib.error
import urllib.parse
import urllib.request
from typing import Any, Callable

log = logging.getLogger(__name__)

# Generic client name on purpose: no personal details in outgoing requests.
USER_AGENT = "private-weather-logger/0.1"

RETRY_STATUS = {429, 500, 502, 503, 504}


class HttpError(RuntimeError):
    """A request failed for good (after retries, or with a non-retryable status)."""


def get_json(
    url: str,
    params: dict[str, Any] | None = None,
    *,
    retries: int = 3,
    timeout: float = 30,
    sleep: Callable[[float], None] = time.sleep,
    opener: Callable[..., Any] = urllib.request.urlopen,
) -> Any:
    query = urllib.parse.urlencode(params or {}, safe=",:", quote_via=urllib.parse.quote)
    full_url = f"{url}?{query}" if query else url
    last_problem = "unknown error"

    for attempt in range(1, retries + 1):
        request = urllib.request.Request(
            full_url, headers={"User-Agent": USER_AGENT, "Accept": "application/json"}
        )
        try:
            with opener(request, timeout=timeout) as response:
                return json.loads(response.read().decode("utf-8"))
        except urllib.error.HTTPError as err:
            body = err.read()[:300].decode("utf-8", "replace")
            last_problem = f"HTTP {err.code}: {body}"
            if err.code not in RETRY_STATUS:
                raise HttpError(f"{url} -> {last_problem}") from err
        except (urllib.error.URLError, TimeoutError, ConnectionError, json.JSONDecodeError) as err:
            last_problem = f"{type(err).__name__}: {err}"

        if attempt < retries:
            delay = 2**attempt
            log.warning("Request to %s failed (%s); retry %d/%d in %ds", url, last_problem, attempt, retries - 1, delay)
            sleep(delay)

    raise HttpError(f"{url} failed after {retries} attempts ({last_problem})")
