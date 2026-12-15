"""The contract every data-source adapter implements."""

from typing import Protocol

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
