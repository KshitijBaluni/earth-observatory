# Earth Observatory: notes for Claude Code

## Architecture
`docs/ARCHITECTURE.md` is the source of truth (diagrams of the system and workflow). `docs/STATUS.md` is the dated snapshot of progress, risks and known issues: update it when a phase, risk or blocker changes.
- `frontend/`: the UI, no build step. `index.html` is the shell (markup, three.js r128 and Inter from `vendor/`, see `vendor/README.md`; never add CDN links); `css/app.css` holds the styles; `js/*.js` are classic `<script>` files loaded in order and sharing one global scope (`data/demo.js`, `data/world.js`, `map.js`, `story.js`, `nav.js`, `roadmap.js`, `globe.js`, `core.js`, `views.js`, `live.js`). Order matters: a file may only use, at load time, names defined in files above it. The demo arrays in `js/data/demo.js` (`AL`, `RE`, `HI`, `BI`, `EV`, `SRC`) are the fallback when no API answers. `boot()` at the end loads `/api/v1/bootstrap` and replaces them in place. `setMode()` loads `?mode=live` on first switch to Connected mode and swaps the arrays; demo and live are never mixed. The globe and terrain rebuild markers from the current arrays on each render.
- `backend/`: Python 3.12, FastAPI, SQLAlchemy 2 + Alembic on SQLite (WAL), APScheduler worker. `uv` manages deps.
  - `app/models.py` tables, `app/ui_shape.py` maps rows to the UI's short keys, `app/api/routes.py` endpoints.
  - `app/imagery.py` + `app/api/imagery.py`: Sentinel-2 thumbnails per live alert from Copernicus Data Space, rendered on first request and cached in `IMAGERY_DIR`; the main scene (id, capture time, cloud %) comes from the CDSE Catalog API (needs `CDSE_CLIENT_ID`/`CDSE_CLIENT_SECRET`). Render-and-cache is `app/imagery_cache.py`, shared with the optional worker job `app/jobs/prerender.py` (off unless `IMAGERY_PRERENDER_PER_RUN` > 0).
  - `app/sources/` one adapter per provider (implements `SourceAdapter`, registered in `ADAPTERS`). `app/jobs/scheduler.py` runs them and logs each run in `source_run`.
  - `app/seed/demo_data.json` is generated from `frontend/js/data/demo.js` by `node scripts/export-demo-data.mjs`. Re-run it after changing demo data; CI checks they match.
- Schema changes: edit `models.py`, then `cd backend && uv run alembic revision --autogenerate -m "..."`, review the file, commit it.
- Docker: `docker/Dockerfile` (one image), `compose.yaml` (`api`, `worker`, `caddy` with `--profile prod`, `restore` + `litestream` with `--profile backup`, config in `docker/litestream.yml`).
- Follow the plan's phase order. Update `docs/ARCHITECTURE.md` in the same PR when a design decision changes.

## Run and test
- `cd backend && uv run uvicorn app.main:app --reload` → http://localhost:8000 (API docs at `/docs`)
- `docker compose up --build` for the full stack (`--profile prod` adds Caddy, `--profile backup` adds Litestream backups: `docs/BACKUPS.md`)
- `scripts/check-backup-restore.sh` checks backup + restore end to end with Docker (file replica, no bucket); CI runs it
- `cd backend && uv run python -m app.jobs.run_once "NASA FIRMS"` (or `"GBIF"`) runs one source now (FIRMS needs its key in `.env`)
- Or through the running API: `curl -X POST -H "Authorization: Bearer $ADMIN_TOKEN" localhost:8000/api/v1/admin/ingest/GBIF` (set `ADMIN_TOKEN` in `.env`). The token never goes to the browser, so the UI has no trigger button.
- `cd backend && uv run pytest && uv run ruff check . && uv run ruff format --check .` before every PR
- Frontend formatting: `npm ci` once, then `npm run format` (Prettier 3, width 110) after editing `frontend/`. CI runs `npm run format:check`. Prettier is dev-only; there is still no build step. `js/data/world.js` is excluded.

## Agents, skills, prompts
Shared with GitHub Copilot under `.github/`; `.claude/agents` and `.claude/skills` are symlinks to them.
- Before a task, read the `.github/instructions/*.instructions.md` whose `applyTo` matches the files you touch.
- Follow the matching skill: `add-source-adapter`, `schema-migration`, `frontend-change-checklist`, `sync-demo-data`.
- Agents: `backend-agent`, `frontend-agent`, `ingestion-agent`, `release-agent` (pre-PR checks), `pr-review-agent` (read-only review).
- `.github/prompts/*.prompt.md` are Copilot Chat `/name` prompts; their steps match the skills.
- When a rule changes, update `CLAUDE.md` and these files in the same PR.

## Rules
- Keep demo-data labelling visible (banner, mode toggle, "Demo"/"Illustrative" source fields).
- Indicators are not proof of legal violations or certified restoration. Never word UI or docs as if they were.
- After any UI change, check light and dark theme, and mobile width ≤ 800px.
- Never add API keys or tokens client-side. Keys live in server-side `.env` only; `.env.example` lists names, never values.
- Commercial use is intended. Only ingest data whose licence allows it (CC0, CC BY, public domain, Copernicus/NASA open terms). Never CC BY-NC, IUCN Red List or Google Earth Engine. Store `licence` and attribution on every row.
- Official APIs only. No scraping.
- Tests must not call real source APIs: mock them with `httpx.MockTransport` (see `tests/test_firms.py`).
- Retry 429 / 5xx from source APIs with `tenacity` through `retrying()` in `app/sources/base.py`, never a hand-written loop.
- Never log or store request URLs that contain a key. Redact secrets from errors (`app.jobs.scheduler.redact`).
- No personal data (emails, phone numbers, observer names) in the repo or test fixtures. Don't store observer names from sources.
- Don't refactor the frontend ad hoc. The split plan lives on issue #3; larger restructuring (ES modules, a framework) needs its own proposal first.
- One change per PR. Branches: `feat/`, `fix/`, `docs/`.
- When running as the GitHub agent: open a PR, never push to `main`, never merge. Keep the PR scoped to the issue.
- Nightly agent with no eligible issue (all `needs-owner`, or already in an open PR): pick the next planned, unbuilt item in `docs/ARCHITECTURE.md` (Phases table, API list, Data sources table, Deploy flow), in phase order, that needs no owner decision, key, licence check or blocked host. Open an issue for it (same milestone and labels as its phase, body says it came from the plan), then build it as usual. Never invent features outside the plan; if nothing planned is unblocked, say so in the report.
