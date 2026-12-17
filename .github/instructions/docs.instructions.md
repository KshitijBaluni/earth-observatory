---
applyTo: "docs/**"
---

# Docs rules

- `docs/ARCHITECTURE.md` is the source of truth for system/workflow diagrams. Update it in
  the same PR as any change to a design decision (new adapter, new table, changed data
  flow) — don't let it drift.
- `docs/STATUS.md` is a dated snapshot of progress, risks and known issues. Update it when a
  phase, risk or blocker changes, not on every commit. Keep the date current when you edit
  it.
- Never word documentation as if an indicator were proof of a legal violation or certified
  restoration — these are illustrative signals, not evidence.
- Don't restate values that already live in `.env.example` or `compose.yaml` — link to them
  instead of duplicating, so they can't drift out of sync.
