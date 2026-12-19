# Earth Observatory — Copilot instructions

This file loads automatically in every Copilot Chat / coding-agent session in this repo.
Claude Code reads the same agents and skills through `.claude/agents` and `.claude/skills`
(symlinks to `.github/agents` and `.github/skills`).
The full rules live in `/CLAUDE.md` — read it before non-trivial work. This file is a
condensed version so Copilot has the hard constraints without being asked.

## What this is
A map of environmental signals (fires, biodiversity, deforestation-adjacent events) with a
"Demo" mode (static fallback data) and a "Connected" mode (live data from official APIs).
`docs/ARCHITECTURE.md` is the source of truth for how the pieces fit together;
`docs/STATUS.md` is the dated snapshot of progress/risks — update it when a phase, risk or
blocker changes.

## Layout
- `frontend/`: no build step. `index.html` is the shell; `js/*.js` are classic `<script>`
  tags loaded in order, sharing one global scope. **Order matters** — a file may only use
  names defined in files loaded before it: `data/demo.js`, `data/world.js`, `map.js`,
  `story.js`, `nav.js`, `roadmap.js`, `globe.js`, `core.js`, `views.js`, `live.js`.
  `js/data/demo.js` (`AL`, `RE`, `HI`, `BI`, `EV`, `SRC`) is the fallback dataset; `boot()`
  replaces it from `/api/v1/bootstrap`. Demo and live data are never mixed.
- `backend/`: Python 3.12, FastAPI, SQLAlchemy 2 + Alembic on SQLite (WAL), APScheduler
  worker, deps via `uv`. Key files: `app/models.py`, `app/ui_shape.py` (DB rows → UI's short
  keys), `app/api/routes.py`, `app/sources/*.py` (one adapter per provider, registered in
  `ADAPTERS`), `app/jobs/scheduler.py` (runs adapters, logs to `source_run`).
- `docker/`, `compose.yaml`: one image, `api`/`worker`/`caddy` (`--profile prod`), backups
  via Litestream (`--profile backup`, see `docs/BACKUPS.md`).

## Hard rules — do not violate
- **Never add API keys or tokens client-side.** Keys live only in server-side `.env`;
  `.env.example` lists names, never values.
- **Licence allow-list**: only ingest data whose licence permits commercial use (CC0, CC BY,
  public domain, Copernicus/NASA open terms). Never CC BY-NC, IUCN Red List, or Google Earth
  Engine. Every row stores `licence` and attribution.
- **Official APIs only — no scraping.**
- **No personal data** (emails, phone numbers, observer names) in the repo, fixtures, or DB.
- **Tests never call real source APIs** — mock with `httpx.MockTransport`
  (see `backend/tests/test_firms.py`).
- **Never log or store a URL containing a key.** Redact secrets from errors
  (`app.jobs.scheduler.redact`).
- Keep demo-data labelling visible in the UI (banner, mode toggle, "Demo"/"Illustrative"
  source fields).
- Indicators are **not** proof of legal violations or certified restoration — never word UI
  or docs as if they were.
- Don't refactor the frontend ad hoc (no ES modules, no framework) — that needs its own
  proposal; see issue #3.
- One change per PR. Branches: `feat/`, `fix/`, `docs/` (the nightly agent uses
  `agent/<issue>-<slug>`). Never push to `main`, never merge — open a PR and stop.
- Nightly agent with no eligible issue: open an issue for the next planned, unblocked item in
  `docs/ARCHITECTURE.md` (phase order) and build it. Only items already in the plan.
- Write `Closes #N` only when the PR fully resolves the issue; otherwise `Part of #N`.
  GitHub closes an issue when close/fix/resolve (any form) comes right before `#N`, even in
  "doesn't close #N".

## Before opening a PR
- `cd backend && uv run pytest && uv run ruff check . && uv run ruff format --check .`
- If `frontend/` changed: `npm run format` (Prettier 3, width 110; `js/data/world.js` is
  excluded), then check light/dark theme and mobile width ≤ 800px.
- If `models.py` changed: `cd backend && uv run alembic revision --autogenerate -m "..."`,
  review the generated migration, commit it.
- If `frontend/js/data/demo.js` changed: `node scripts/export-demo-data.mjs` to regenerate
  `backend/app/seed/demo_data.json` (CI checks they match).

## More specific guidance
- `.github/instructions/*.instructions.md` — path-scoped rules (applied automatically based
  on the files you're editing).
- `.github/prompts/*.prompt.md` — run with `/name` in Copilot Chat for repeatable tasks
  (add a source adapter, run a schema migration, ...).
- `.github/agents/*.md` — role-specific agent personas for the coding agent, including
  `pr-review-agent` for reviewing a PR diff against these rules.
- `.github/skills/*/SKILL.md` — step-by-step procedures for specific recurring jobs.
