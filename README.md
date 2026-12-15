# Earth Observatory

Environmental intelligence web app: nature and ecosystem alerts, restoration tracking, human-activity overlays, biodiversity records, an evidence log and a 3D globe demo.

**Status: proof of concept. Demo data only, not live observations.** Every record is simulated.

Phase 0 is in place: a FastAPI + SQLite backend serves the UI and its demo records. Real Earth-observation sources come next: see [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).

![Screenshot](docs/screenshot.png) <!-- TODO: add real screenshot -->

## Run locally

With Docker (API + worker):

```bash
docker compose up --build
```

Without Docker (needs [uv](https://docs.astral.sh/uv/)):

```bash
cd backend && uv run uvicorn app.main:app --reload
```

Open http://localhost:8000. API docs at http://localhost:8000/docs. The database is created and seeded with demo data on first start.

Frontend only (no backend, uses the page's built-in demo data):

```bash
cd frontend && python3 -m http.server 8000
```

The page needs internet for three.js (cdnjs) and Inter (Google Fonts).

## Tests

```bash
cd backend && uv run pytest && uv run ruff check .
```

## Live demo

https://kshitijbaluni.github.io/earth-observatory/ (redeploys on every push to `main`).

## Stack

FastAPI + SQLite (SQLAlchemy, Alembic), a scheduled ingest worker (APScheduler), Docker Compose (`api`, `worker`, optional `caddy` for HTTPS). The UI in `frontend/index.html` reads from the API and falls back to its built-in demo data when no backend is present (GitHub Pages). Details, data model and API: [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).

## Contribute

Read [CONTRIBUTING.md](CONTRIBUTING.md), including the contributor agreement. Using Claude Code? It reads [CLAUDE.md](CLAUDE.md) first.

## Roadmap

0. ✅ Scaffold: FastAPI, SQLite, Docker Compose. The UI reads from `/api`. Demo looks identical.
1. First live data: NASA FIRMS fires and GBIF species records (✅ ingesting), live records in Connected mode (✅).
2. Global Forest Watch alerts and Copernicus Sentinel imagery per alert.
3. Context layers: PDOK, Global Mangrove Watch, restoration vegetation trends.
4. Hardening: collaborator login, backups, deploy pipeline, attributions page.
5. AI features in the product (evidence summaries, alert triage).

Also: split `index.html` into modules ([#3](https://github.com/KshitijBaluni/earth-observatory/issues/3)), accessibility pass ([#4](https://github.com/KshitijBaluni/earth-observatory/issues/4)), vendor CDN dependencies before any serious deployment.

## Data and licensing

The product is intended for commercial use, so only commercially usable data is ingested (CC0, CC BY, public domain, Copernicus and NASA open terms). Non-commercial records are filtered out and IUCN Red List and Google Earth Engine are not used. Each record keeps its licence for attribution. See [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md#commercial-use-rules).

## Disclaimer

Earth Observatory is an environmental intelligence and research platform. Its automated observations are indicators requiring appropriate interpretation and, where necessary, field verification. The platform does not independently establish legal violations or certify ecological restoration outcomes.

## License

All rights reserved. See [LICENSE](LICENSE). Collaboration is by invitation only.
