---
name: add-source-adapter
description: Step-by-step procedure for adding a new environmental data-source adapter to backend/app/sources/, including the licence/scraping gate every new provider must pass.
---

# Add a source adapter

Use this when wiring up a new environmental-data provider (fires, biodiversity, land-cover
change, etc.) as a new `SourceAdapter`.

## 1. Gate the provider before writing any code
Answer these before touching a file:
- Is there an **official API**? (No scraping, ever — not even "just this once".)
- Is the licence on the allow-list: CC0, CC BY, public domain, or Copernicus/NASA open
  terms? **Reject** CC BY-NC, IUCN Red List, and Google Earth Engine outright — these are
  explicitly banned regardless of how useful the data is.
- What exact `licence` string and attribution text will every row carry?
- Does the API need credentials? If so, what env var name(s)?

If any answer is "no" or "unclear", stop and raise it instead of proceeding.

## 2. Implement the adapter
Create `backend/app/sources/<provider>.py` implementing the `SourceAdapter` protocol from
`backend/app/sources/base.py`:

```python
class SourceAdapter(Protocol):
    name: str
    licence: str
    attribution: str
    interval_minutes: int
    def enabled(self, settings: Settings) -> bool: ...
    def run(self, session: Session, settings: Settings) -> int: ...
```

- Use `http_client()` from `base.py` for all HTTP calls (forces IPv4, sets User-Agent).
- Retry 429 / 5xx with `tenacity` through `retrying(sleep)` in `app/sources/base.py` (pattern: `GbifAdapter.get` in `gbif.py`); take a `sleep`
  argument and pass it to `retrying(sleep)` so tests run without waiting.
- `enabled()` returns `False` when required credentials aren't configured — don't raise.
- `run()` fetches, upserts, commits, and returns the count of rows added/updated.
- Drop any personal-data fields the API returns (observer names, emails, contact info)
  before upserting — never store them, even as "nice to have" metadata.
- Pass any error message through `app.jobs.scheduler.redact` before logging, so a key
  embedded in a URL or error body never reaches the logs.

## 3. Register it
Add the instance to `ADAPTERS` in `backend/app/sources/__init__.py`.

## 4. Credentials
If the provider needs an API key: add the env var *name* (not a value) to
`.env.example`, and document what it's for in `docs/ARCHITECTURE.md`. Never let a
key reach `frontend/`.

## 5. Test it without calling the real API
Mock the HTTP layer with `httpx.MockTransport`, following `backend/tests/test_firms.py`.
Cover:
- A successful run: correct row count returned, licence/attribution stored on each row.
- `enabled()` is `False` when credentials are missing (if the source needs them).
- A malformed/empty response doesn't crash `run()`.

## 6. Verify and run once manually
```
cd backend && uv run pytest && uv run ruff check . && uv run ruff format --check .
uv run python -m app.jobs.run_once "<adapter name>"   # only if the key is in .env
```
No key (e.g. the nightly agent)? Skip the manual run and say so in the PR.

## 7. PR
One adapter per PR, branch `feat/<provider>-adapter` (nightly agent: `agent/<issue>-<slug>`). Don't push to `main`.
