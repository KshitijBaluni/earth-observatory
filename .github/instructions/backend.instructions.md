---
applyTo: "backend/**"
---

# Backend rules

Python 3.12, FastAPI, SQLAlchemy 2 + Alembic on SQLite (WAL), APScheduler worker. Deps via
`uv` — don't use pip/poetry directly.

- `app/models.py`: SQLAlchemy models. After editing, generate a migration:
  `cd backend && uv run alembic revision --autogenerate -m "..."`, review the generated
  file by hand (autogenerate misses column-type nuances and data backfills), then commit it.
- `app/ui_shape.py`: maps DB rows to the UI's short keys — keep it in sync with both
  `models.py` and what `frontend/js/data/demo.js` expects.
- `app/api/routes.py`: HTTP endpoints.
- `app/sources/`: one adapter per data provider, implementing the `SourceAdapter` protocol
  in `app/sources/base.py` (`name`, `licence`, `attribution`, `interval_minutes`,
  `enabled(settings)`, `run(session, settings) -> int`). Register new adapters in
  `ADAPTERS` in `app/sources/__init__.py`. Use `http_client()` from `base.py` for outbound
  requests — it forces IPv4 (some providers, e.g. FIRMS, publish IPv6 addresses that hang
  on some networks) and sets a consistent User-Agent.
  Retry 429 / 5xx responses with `tenacity`
  through `retrying(sleep)` in `app/sources/base.py` (used by GBIF, FIRMS and CDSE imagery),
  not a hand-written loop,
  and inject its `sleep` so tests don't wait.
- `app/jobs/scheduler.py` runs adapters on their `interval_minutes` and logs each run to the
  `source_run` table. `app/jobs/run_once.py` runs one source on demand:
  `uv run python -m app.jobs.run_once "NASA FIRMS"`.
- `app/imagery.py` / `app/api/imagery.py`: Sentinel-2 thumbnails per live alert, rendered on
  first request and cached in `IMAGERY_DIR`; scene metadata comes from the CDSE Catalog API
  (needs `CDSE_CLIENT_ID` / `CDSE_CLIENT_SECRET`). Shared render-and-cache logic lives in
  `app/imagery_cache.py`, also used by the optional worker job `app/jobs/prerender.py`
  (disabled unless `IMAGERY_PRERENDER_PER_RUN` > 0).

## Non-negotiables for anything in `app/sources/`
- Check the licence before wiring up any new provider: CC0 / CC BY / public domain /
  Copernicus / NASA open terms only. Never CC BY-NC, IUCN Red List, or Google Earth Engine.
  Store `licence` and attribution on every row the adapter writes.
- Official APIs only — no scraping, no unofficial endpoints.
- No personal data (emails, phone numbers, observer names) — don't store observer names
  even if a source API returns them.
- Never log or store a request URL containing a key — pass errors through
  `app.jobs.scheduler.redact` first.
- Keys belong only in server-side `.env`; add the name (never the value) to `.env.example`.
  Never expose a key to `frontend/`.

## Before opening a PR touching `backend/`
```
cd backend && uv run pytest && uv run ruff check . && uv run ruff format --check .
```
Tests must not call real source APIs — mock with `httpx.MockTransport`
(pattern: `backend/tests/test_firms.py`).
