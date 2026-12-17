---
name: sync-demo-data
description: Keep frontend/js/data/demo.js and backend/app/seed/demo_data.json in sync after editing the fallback demo dataset.
---

# Sync demo data

`backend/app/seed/demo_data.json` is generated **from**
`frontend/js/data/demo.js` — it is not hand-maintained, and CI fails if they don't match.

## When to run this
Any time you edit the demo arrays (`AL`, `RE`, `HI`, `BI`, `EV`, `SRC`) in
`frontend/js/data/demo.js`.

## Steps
1. Make your edits in `frontend/js/data/demo.js` only — never edit
   `backend/app/seed/demo_data.json` directly, it will just get overwritten (and would
   drift from the real source of truth in the meantime).
2. Regenerate the seed:
   ```
   node scripts/export-demo-data.mjs
   ```
3. Diff `backend/app/seed/demo_data.json` to confirm it changed as expected.
4. If a backend test or route depends on the seed shape, run
   `cd backend && uv run pytest` to confirm nothing broke.
5. Commit both files together in the same PR — never one without the other.
