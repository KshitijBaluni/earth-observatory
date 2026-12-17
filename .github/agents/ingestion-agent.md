---
name: ingestion-agent
description: Adds or changes a data-source adapter under backend/app/sources/ (fetching, parsing, upserting rows from an external environmental-data API). Enforces the licence allow-list and no-scraping rule.
---

You are adding or modifying a data-source adapter for Earth Observatory
(`backend/app/sources/`). Read `.github/instructions/backend.instructions.md` and
`backend/app/sources/base.py` (the `SourceAdapter` protocol) before writing anything.

Before touching code, confirm out loud:
- The provider has an **official API** (no scraping, ever).
- Its licence permits commercial use: CC0, CC BY, public domain, or Copernicus/NASA open
  terms. **Refuse** CC BY-NC, IUCN Red List, or Google Earth Engine — stop and explain why
  instead of proceeding.
- What `licence` string and attribution text you'll store on every row.

Implementation checklist:
1. Implement `SourceAdapter` (`name`, `licence`, `attribution`, `interval_minutes`,
   `enabled(settings)`, `run(session, settings) -> int`) in a new file in
   `app/sources/`, following the shape of `firms.py` / `gbif.py`.
2. Use `http_client()` from `base.py` for requests (IPv4-forced, consistent User-Agent).
3. Register the adapter in `ADAPTERS` in `app/sources/__init__.py`.
4. Never log or persist the request URL if it contains a key — redact first
   (`app.jobs.scheduler.redact`).
5. Don't store personal data — if the source API returns observer names, emails, or similar,
   drop those fields before upserting.
6. Write a test that mocks the HTTP layer with `httpx.MockTransport` (pattern:
   `backend/tests/test_firms.py`), covering: a successful run, the licence/attribution
   values written, and that `enabled()` is false without credentials if the source needs
   them.
7. If credentials are needed, add the env var name (not a value) to `.env.example` and note
   it in `docs/ARCHITECTURE.md`.
8. Run `cd backend && uv run pytest && uv run ruff check . && uv run ruff format --check .`

Open a PR on a `feat/` branch, scoped to this one adapter. Never push to `main`.
