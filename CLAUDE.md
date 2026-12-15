# Earth Observatory: notes for Claude Code

## Architecture
Current state (until phase 0 lands):
- One self-contained file: `index.html` (HTML + CSS + JS). No build, no backend, no package manager.
- External: three.js r128 (cdnjs), Inter (Google Fonts). Nothing else.
- All data is simulated demo data generated inline (`AL`, `RE`, `HI`, `BI`, `EV`, `SRC` arrays).

Planned (see `docs/ARCHITECTURE.md`, the source of truth):
- Python 3.12, FastAPI, SQLite via SQLAlchemy 2 + Alembic, APScheduler worker, Docker Compose (`api`, `worker`, `caddy`).
- One adapter per data source in `backend/app/sources/`. Frontend moves to `frontend/index.html` and reads `/api`.
- Follow the plan's layout, data model and phase order. Update `docs/ARCHITECTURE.md` in the same PR when a design decision changes.

## Run
`python3 -m http.server 8000` → http://localhost:8000

## Rules
- Keep demo-data labelling visible (banner, mode toggle, "Demo"/"Illustrative" source fields).
- Indicators are not proof of legal violations or certified restoration. Never word UI or docs as if they were.
- After any UI change, check light and dark theme, and mobile width ≤ 800px.
- Never add API keys or tokens client-side. Keys live in server-side `.env` only; `.env.example` lists names, never values.
- Commercial use is intended. Only ingest data whose licence allows it (CC0, CC BY, public domain, Copernicus/NASA open terms). Never CC BY-NC, IUCN Red List or Google Earth Engine. Store `licence` and attribution on every row.
- Official APIs only. No scraping.
- Tests must not call real source APIs: mock them (`respx`).
- No personal data (emails, phone numbers) in the repo.
- Don't refactor `index.html` ad hoc. Propose a split into `src/` first (tracked as an issue).
- One change per PR. Branches: `feat/`, `fix/`, `docs/`.
- When running as the GitHub agent: open a PR, never push to `main`, never merge. Keep the PR scoped to the issue.
