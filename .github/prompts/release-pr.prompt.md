---
mode: "agent"
description: "Pre-flight check before opening a PR: tests, lint, migrations, demo-data sync, docs, secrets"
---

I'm about to open a PR for the current branch. Act as `release-agent`
(`.github/agents/release-agent.md`) and verify, don't just assume:

1. The branch is scoped to one `feat/`, `fix/`, or `docs/` concern — call it out if not.
2. Backend checks pass if `backend/` changed:
   `cd backend && uv run pytest && uv run ruff check . && uv run ruff format --check .`
3. A matching Alembic migration exists and was reviewed if `backend/app/models.py` changed.
4. `backend/app/seed/demo_data.json` matches `frontend/js/data/demo.js` if the latter
   changed (`node scripts/export-demo-data.mjs`).
5. `npm run format` was run if `frontend/` changed, and light/dark/mobile were checked.
6. No key, token, or `.env` value is in the diff; no client-side code reads a secret.
7. `docs/STATUS.md` and `docs/ARCHITECTURE.md` are updated if this PR changes a phase,
   risk, blocker, or design decision — otherwise leave them alone.

List each item as done / not done / not applicable. Don't open the PR yourself unless I
explicitly ask — just tell me what's left.
