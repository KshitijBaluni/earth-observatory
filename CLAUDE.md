# Earth Observatory: notes for Claude Code

## Architecture
`docs/ARCHITECTURE.md` is the source of truth. Phase 0 (scaffold) is done.
- `frontend/index.html`: the whole UI (HTML + CSS + JS, three.js r128 from cdnjs, Inter from Google Fonts). Its inline demo arrays (`AL`, `RE`, `HI`, `BI`, `EV`, `SRC`) are the fallback when no API answers. `boot()` at the end loads `/api/v1/bootstrap` and replaces them in place. `setMode()` loads `?mode=live` on first switch to Connected mode and swaps the arrays; demo and live are never mixed. The globe and terrain rebuild markers from the current arrays on each render.
- `backend/`: Python 3.12, FastAPI, SQLAlchemy 2 + Alembic on SQLite (WAL), APScheduler worker. `uv` manages deps.
  - `app/models.py` tables, `app/ui_shape.py` maps rows to the UI's short keys, `app/api/routes.py` endpoints.
  - `app/sources/` one adapter per provider (implements `SourceAdapter`, registered in `ADAPTERS`). `app/jobs/scheduler.py` runs them and logs each run in `source_run`.
  - `app/seed/demo_data.json` is generated from the page by `node scripts/export-demo-data.mjs`. Re-run it after changing demo data in the page; CI checks they match.
- Schema changes: edit `models.py`, then `cd backend && uv run alembic revision --autogenerate -m "..."`, review the file, commit it.
- Docker: `docker/Dockerfile` (one image), `compose.yaml` (`api`, `worker`, `caddy` with `--profile prod`).
- Follow the plan's phase order. Update `docs/ARCHITECTURE.md` in the same PR when a design decision changes.

## Run and test
- `cd backend && uv run uvicorn app.main:app --reload` → http://localhost:8000 (API docs at `/docs`)
- `docker compose up --build` for the full stack
- `cd backend && uv run python -m app.jobs.run_once "NASA FIRMS"` (or `"GBIF"`) runs one source now (FIRMS needs its key in `.env`)
- Or through the running API: `curl -X POST -H "Authorization: Bearer $ADMIN_TOKEN" localhost:8000/api/v1/admin/ingest/GBIF` (set `ADMIN_TOKEN` in `.env`). The token never goes to the browser, so the UI has no trigger button.
- `cd backend && uv run pytest && uv run ruff check . && uv run ruff format --check .` before every PR

## Rules
- Keep demo-data labelling visible (banner, mode toggle, "Demo"/"Illustrative" source fields).
- Indicators are not proof of legal violations or certified restoration. Never word UI or docs as if they were.
- After any UI change, check light and dark theme, and mobile width ≤ 800px.
- Never add API keys or tokens client-side. Keys live in server-side `.env` only; `.env.example` lists names, never values.
- Commercial use is intended. Only ingest data whose licence allows it (CC0, CC BY, public domain, Copernicus/NASA open terms). Never CC BY-NC, IUCN Red List or Google Earth Engine. Store `licence` and attribution on every row.
- Official APIs only. No scraping.
- Tests must not call real source APIs: mock them with `httpx.MockTransport` (see `tests/test_firms.py`).
- Never log or store request URLs that contain a key. Redact secrets from errors (`app.jobs.scheduler.redact`).
- No personal data (emails, phone numbers, observer names) in the repo or test fixtures. Don't store observer names from sources.
- Don't refactor `frontend/index.html` ad hoc. Propose a split into `src/` first (tracked as an issue).
- One change per PR. Branches: `feat/`, `fix/`, `docs/`.
- When running as the GitHub agent: open a PR, never push to `main`, never merge. Keep the PR scoped to the issue.
