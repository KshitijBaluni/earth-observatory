"""Data-source adapters. One module per provider, each exposing a `SourceAdapter`.

Phase 1: `firms.py` (done), `gbif.py` (next). See docs/ARCHITECTURE.md for the order.
Rules for every adapter:
- Official API only, credentials from Settings (server-side), never logged.
- Only commercially usable licences; store licence + attribution on each row.
- Idempotent: upsert on (source, external_id).
- Tests mock HTTP; they never call the real API.
"""

from app.sources.base import SourceAdapter
from app.sources.firms import FirmsAdapter

ADAPTERS: list[SourceAdapter] = [FirmsAdapter()]

__all__ = ["ADAPTERS", "SourceAdapter"]
