---
name: schema-migration
description: Step-by-step procedure for changing backend/app/models.py and generating a reviewed Alembic migration, per the project's SQLAlchemy 2 + Alembic on SQLite setup.
---

# Schema migration

Use this whenever `backend/app/models.py` changes (new table, new column, index, renamed
field).

## 1. Edit the model
Change `backend/app/models.py`. If the change affects what the API returns, also update
`backend/app/ui_shape.py` so the UI's short keys stay correct — check what
`frontend/js/data/demo.js` expects for the equivalent fallback field.

## 2. Generate the migration
```
cd backend && uv run alembic revision --autogenerate -m "<short description>"
```

## 3. Review the generated file by hand
Autogenerate is not trustworthy for:
- Column type changes that need a data cast, not just an `ALTER COLUMN`.
- Data backfills for new `NOT NULL` columns — add an explicit `op.execute(...)` or batch
  update if needed.
- Index/constraint renames — Alembic sometimes drops and recreates instead of renaming.
- SQLite-specific limitations: SQLite's `ALTER TABLE` is limited, so Alembic may use
  "batch mode" (recreate-table-and-copy) — check the batch op block does what you expect.

Edit the migration file directly if autogenerate got something wrong; don't just accept it.

## 4. Verify
```
cd backend && uv run pytest && uv run ruff check . && uv run ruff format --check .
```
Run the upgrade locally against a throwaway DB if the migration does anything beyond a
simple add-column, to confirm it actually applies cleanly.

## 5. Commit the migration file
It's generated but not disposable — commit it like hand-written code, and mention in the PR
description what it does and why.
