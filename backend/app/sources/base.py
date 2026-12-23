"""The contract every data-source adapter implements."""

from collections.abc import Callable
from typing import Protocol

import httpx
from sqlalchemy.orm import Session
from tenacity import Retrying, retry_if_result, stop_after_attempt, wait_incrementing

from app.config import Settings


class SourceAdapter(Protocol):
    name: str  # matches DataSource.name shown in the UI
    licence: str  # e.g. "CC BY 4.0"; must allow commercial use
    attribution: str  # text shown on the attributions page
    interval_minutes: int  # how often the worker runs it

    def enabled(self, settings: Settings) -> bool:
        """True when the credentials it needs are configured."""
        ...

    def run(self, session: Session, settings: Settings) -> int:
        """Fetch, upsert, commit. Returns rows added or updated."""
        ...


def http_client(timeout: float = 60.0) -> httpx.Client:
    """HTTP client for source APIs.

    Forces IPv4: some providers (FIRMS) publish IPv6 addresses that time out on some networks,
    and httpx does not fall back to IPv4 the way browsers and curl do.
    """
    return httpx.Client(
        timeout=httpx.Timeout(timeout, connect=10.0),
        transport=httpx.HTTPTransport(local_address="0.0.0.0", retries=2),
        headers={"User-Agent": "earth-observatory/0.1"},
    )


def retryable(resp: httpx.Response) -> bool:
    """429 (rate limited) and 5xx (provider outage) are worth another try; other statuses are not."""
    return resp.status_code == 429 or resp.status_code >= 500


def retrying(sleep: Callable[[float], None]) -> Retrying:
    """Retry policy for provider APIs: up to 3 tries on 429 / 5xx, waiting 2 s then 4 s.

    Call it with the request function: `retrying(sleep)(client.get, url)`. After the last try the last
    response is returned, so the caller handles it like any other. Exceptions (network errors) are not
    retried here and pass through unchanged: the transport already retries failed connects.
    `sleep` is injected so tests don't wait.
    """
    return Retrying(
        retry=retry_if_result(retryable),
        stop=stop_after_attempt(3),
        wait=wait_incrementing(start=2, increment=2),
        sleep=sleep,
        retry_error_callback=lambda state: state.outcome.result(),
    )
