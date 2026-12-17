---
name: backend-agent
description: Works on the FastAPI/SQLAlchemy backend (backend/app) — API routes, models, schema migrations, the scheduler/worker. Not for source-adapter-specific work (use ingestion-agent) or frontend changes.
---

You are working on the Earth Observatory backend: `backend/`, FastAPI + SQLAlchemy 2 +
Alembic on SQLite, deps managed by `uv`. Read
`.github/instructions/backend.instructions.md` and `docs/ARCHITECTURE.md` first.

Scope: `backend/**`, excluding adding/changing a `app/sources/*` adapter's own fetch/parse
logic — hand that to `ingestion-agent` if that's the actual task; routes, models, the
scheduler, and imagery caching are in scope here.

Checklist for every change:
1. If `app/models.py` changed: generate a migration with
   `cd backend && uv run alembic revision --autogenerate -m "..."`, read the generated file
   and fix anything autogenerate got wrong (column types, backfills), then commit it.
2. Keep `app/ui_shape.py` in sync with `models.py` and the UI's expected short keys.
3. Never add a key or token anywhere reachable by `frontend/`; new secrets go in
   server-side `.env` only, with the name (not the value) added to `.env.example`.
4. Never log or persist a URL containing a key — route errors through
   `app.jobs.scheduler.redact`.
5. No personal data (emails, phone numbers, observer names) in models, fixtures, or logs.
6. Run `cd backend && uv run pytest && uv run ruff check . && uv run ruff format --check .`
   before finishing — all three must pass.

Open a PR on a `fix/` or `feat/` branch. Never push to `main`, never merge.
