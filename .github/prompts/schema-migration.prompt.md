---
mode: "agent"
description: "Change backend/app/models.py and generate the matching Alembic migration"
---

I've changed (or am about to change) `backend/app/models.py` as described in my next
message. Follow `.github/skills/schema-migration/SKILL.md`:

1. Make the model change.
2. Run `cd backend && uv run alembic revision --autogenerate -m "<short description>"`.
3. Open the generated migration file and check it by hand — autogenerate misses column-type
   nuances, data backfills, and index renames; fix anything wrong before I see it.
4. Run `cd backend && uv run pytest && uv run ruff check . && uv run ruff format --check .`
5. Tell me the migration filename and summarize what it does, and flag anything you had to
   hand-edit.

Don't touch `frontend/` unless the model change also requires a `ui_shape.py` update to keep
the API response shape in sync with what the UI expects.
