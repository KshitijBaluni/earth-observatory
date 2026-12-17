---
mode: "agent"
description: "Scaffold a new data-source adapter under backend/app/sources/"
---

Add a new `SourceAdapter` to Earth Observatory for the provider named in my next message
(or ${input:provider:Provider name}).

Follow `.github/skills/add-source-adapter/SKILL.md` step by step. Before writing code,
state the provider's licence and confirm it's on the allow-list (CC0 / CC BY / public
domain / Copernicus / NASA open terms) — if it's CC BY-NC, IUCN Red List, or Google Earth
Engine, stop and tell me instead of implementing anything.

Reference implementations: `backend/app/sources/firms.py`, `backend/app/sources/gbif.py`,
and the protocol in `backend/app/sources/base.py`.

When done, run `cd backend && uv run pytest && uv run ruff check . && uv run ruff format --check .`
and show me the result.
