"""The contract every data-source adapter implements."""

from typing import Protocol

import httpx
from sqlalchemy.orm import Session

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
