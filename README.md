# Earth Observatory

Environmental intelligence web app: nature and ecosystem alerts, restoration tracking, human-activity overlays, biodiversity records, an evidence log and a 3D globe demo.

**Status: proof of concept.** Demo mode shows simulated records. With the backend running, Connected mode shows live NASA FIRMS fire detections and GBIF species records: indicators, not verified findings.

Live demo (static, demo data only): https://kshitijbaluni.github.io/earth-observatory/

Phases 0 and 1 are built (except the GitHub agent): FastAPI + SQLite backend, two live sources, source status, split frontend. Phase 2 imagery is built: live alerts show Copernicus Sentinel-2 before/after thumbnails when the server has a CDSE client (not yet tried with real credentials).

- Architecture and diagrams: [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md)
- Progress, open PRs, risks and known issues: [docs/STATUS.md](docs/STATUS.md)

![Global overview in demo mode](docs/screenshot.png)

![3D globe, zooming into the Amazon terrain (demo data)](docs/demo.gif)

<details><summary>Connected mode: live NASA FIRMS fire detections (local backend)</summary>

![Earth Monitor in Connected mode with live NASA FIRMS detections](docs/screenshot-live.png)

Data: NASA FIRMS (LANCE / EOSDIS) VIIRS 375 m active fire product; GBIF.org occurrence data. Detections are thermal anomalies, not proof of wildfire or illegal burning.
</details>

## Run locally

With Docker (API + worker):

```bash
docker compose up --build
```

On a server, add `--profile prod` for HTTPS (Caddy) and `--profile backup` for continuous SQLite backups to an S3-compatible bucket ([docs/BACKUPS.md](docs/BACKUPS.md)).

Without Docker (needs [uv](https://docs.astral.sh/uv/)):

```bash
cd backend && uv run uvicorn app.main:app --reload
```

Open http://localhost:8000. API docs at http://localhost:8000/docs. The database is created and seeded with demo data on first start.

Prebuilt image: every merge to `main` publishes the same image to `ghcr.io/kshitijbaluni/earth-observatory`, tagged `main` and `sha-<short commit>` (one image for `api` and `worker`).

Frontend only (no backend, uses the page's built-in demo data):

```bash
cd frontend && python3 -m http.server 8000
```

three.js and the Inter font are served from `frontend/vendor/`, so the page makes no third-party requests and works offline.

## Tests

```bash
cd backend && uv run pytest && uv run ruff check .
npm ci && npm run format:check   # frontend formatting (Prettier, dev-only)
```

## Live demo

https://kshitijbaluni.github.io/earth-observatory/ (redeploys on every push to `main`).

## Stack

FastAPI + SQLite (SQLAlchemy, Alembic), a scheduled ingest worker (APScheduler), Docker Compose (`api`, `worker`, optional `caddy` for HTTPS and `litestream` for backups). The UI in `frontend/` (plain HTML, CSS and ordered scripts, no build step) reads from the API and falls back to its built-in demo data when no backend is present (GitHub Pages). Details, data model and API: [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).

## Contribute

Read [CONTRIBUTING.md](CONTRIBUTING.md), including the contributor agreement. Using Claude Code? It reads [CLAUDE.md](CLAUDE.md) first.

## Roadmap

0. ✅ Scaffold: FastAPI, SQLite, Docker Compose. The UI reads from `/api`. Demo looks identical.
1. First live data: NASA FIRMS fires and GBIF species records (✅ ingesting), live records in Connected mode (✅).
2. Global Forest Watch alerts and Copernicus Sentinel imagery per alert (imagery ✅ in the record panel; Global Forest Watch waits on a licence check, #2).
3. Context layers: PDOK, Global Mangrove Watch, restoration vegetation trends.
4. Hardening: collaborator login, backups (✅), deploy pipeline, attributions panel (✅).
5. AI features in the product (evidence summaries, alert triage).

Also: frontend split and formatting ([#3](https://github.com/KshitijBaluni/earth-observatory/issues/3), ✅), accessibility ([#4](https://github.com/KshitijBaluni/earth-observatory/issues/4), four passes ✅), vendor CDN dependencies ([#20](https://github.com/KshitijBaluni/earth-observatory/issues/20), ✅).

## Data and licensing

The product is intended for commercial use, so only commercially usable data is ingested (CC0, CC BY, public domain, Copernicus and NASA open terms). Non-commercial records are filtered out and IUCN Red List and Google Earth Engine are not used. Each record keeps its licence for attribution. See [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md#commercial-use-rules).

## Disclaimer

Earth Observatory is an environmental intelligence and research platform. Its automated observations are indicators requiring appropriate interpretation and, where necessary, field verification. The platform does not independently establish legal violations or certify ecological restoration outcomes.

## License

All rights reserved. See [LICENSE](LICENSE). Collaboration is by invitation only.
