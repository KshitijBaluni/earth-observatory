# Architecture plan (v1)

Status: proposal. Nothing here is built yet.

## Goal

Turn the single-file prototype into a small deployable app:
the same UI, backed by a Python API that stores records in SQLite and pulls real data from open Earth-observation sources.
Demo mode stays available and clearly labelled.

## Today

- `index.html` only. All records are generated inline in JS (`AL` alerts, `RE` restoration, `HI` human activity, `BI` biodiversity, `EV` evidence, `SRC` source list).
- No backend, no agents or AI, no API calls. "Connected data" mode is a UI toggle only.

## Stack

| Layer | Choice | Why |
|---|---|---|
| Language | Python 3.12 | Best EO ecosystem (STAC, Sentinel Hub, rasterio). |
| API | FastAPI + Pydantic v2 + Uvicorn | Async, typed, auto OpenAPI docs at `/docs`. |
| DB | SQLite (WAL mode) via SQLAlchemy 2 + Alembic | Zero ops. Alembic keeps a clean path to Postgres/PostGIS later. |
| Geo | Store `lat`, `lon`, `bbox` and GeoJSON text; Shapely for geometry ops | Avoids SpatiaLite setup in v1. |
| HTTP clients | `httpx` (async) + `tenacity` retries | One client per source, rate-limit aware. |
| Scheduled ingest | APScheduler in a separate `worker` process | No Redis/Celery needed for v1. |
| Imagery | `sentinelhub` (Copernicus Data Space), `pystac-client` | Rendered thumbnails/NDVI via Process API; scene search via STAC. |
| Image cache | PNG/COG files on a Docker volume, path stored in DB | Never put image blobs in SQLite. |
| Frontend | Existing `index.html`, served by FastAPI; inline arrays replaced by `fetch('/api/...')` | No rewrite. Split into ES modules later (issue #3). |
| Config | `pydantic-settings`, `.env` (git-ignored), `.env.example` committed | All keys server-side only. |
| Quality | `pytest`, `ruff`, `mypy` (optional), `respx` to mock source APIs | Tests never hit real APIs. |
| Packaging | `uv` + `pyproject.toml` | Fast, reproducible installs in Docker. |
| Deploy | Docker Compose: `api`, `worker`, `caddy` (HTTPS) on one small VM | Running in minutes on any VM. |
| Backups | Litestream → S3-compatible bucket | Continuous SQLite backups. |
| CI/CD | GitHub Actions: lint + test, build image → GHCR, deploy | Pages keeps hosting the static demo. |

SQLite limit: one writer and one host. Fine for this scale. Move to Postgres + PostGIS when there are multiple instances, heavy spatial queries, or many concurrent writers.

## Layout

```
backend/
  app/
    main.py            # FastAPI app, mounts /api and static frontend
    config.py          # settings from env
    db.py              # engine, session, WAL pragma
    models/            # SQLAlchemy tables
    schemas/           # Pydantic response models
    api/routes/        # alerts, restoration, human, biodiversity, evidence, sources, imagery, health
    sources/           # one adapter per provider: firms.py, gfw.py, cdse.py, gbif.py, pdok.py
    services/          # ingest, dedupe, scoring, imagery rendering
    jobs/scheduler.py  # APScheduler entrypoint (worker)
    seed/demo.py       # loads today's demo records, flagged is_demo=true
  alembic/
  tests/
  pyproject.toml
frontend/
  index.html           # moved from repo root
docker/
  Dockerfile
  Caddyfile
compose.yaml
.env.example
```

## Data model

Every row keeps `source`, `external_id`, `fetched_at`, `licence`, `is_demo`. `(source, external_id)` is unique, so re-ingesting is idempotent.

- `region`: key, name, country, ecosystem, bbox
- `alert`: category, type, area_ha, confidence, lat, lon, observed_at, status, region_id
- `restoration_site`: name, area_ha, start, progress, field_status, ndvi, geometry
- `human_activity`: name, reference, obligation, open_questions, geometry
- `occurrence`: species, iucn_status, basis, observed_at, lat, lon
- `evidence`: category, link_type, link_id, org, url, method, confidence, status, reviewer, notes, version
- `imagery_asset`: alert_id or site_id, provider, scene_id, captured_at, cloud_pct, file_path
- `source_run`: source, started_at, finished_at, rows_added, error (ingest log, shown on the Data sources view)

## API (read-only for the UI)

```
GET  /api/health
GET  /api/alerts?region=&category=&since=&bbox=&mode=demo|live
GET  /api/alerts/{id}
GET  /api/restoration   /api/human-activity   /api/biodiversity   /api/evidence
GET  /api/sources                 # status, last run, licence
GET  /api/imagery/{alert_id}      # cached thumbnail, renders on first request
POST /api/admin/ingest/{source}   # token-protected manual trigger
```

`mode=demo` returns seeded rows only. `mode=live` returns ingested rows only. The UI's existing toggle drives it.

## Data sources: order of integration

| # | Source | What | Access | Notes |
|---|---|---|---|---|
| 1 | NASA FIRMS | Active fire detections | Free `MAP_KEY`. `GET /api/area/csv/{KEY}/{SOURCE}/{bbox}/{days}` | 5,000 transactions per 10 min. Each day of range costs more. Poll every 3 h per region bbox. |
| 2 | GBIF | Species occurrences | No key for reads. `api.gbif.org/v1/occurrence/search` | Licence per record (CC0 / CC BY / CC BY-NC). Store it, filter NC if commercial. |
| 3 | Global Forest Watch Data API | Integrated deforestation alerts, tree-cover loss | API key, `x-api-key` header. `POST /dataset/gfw_integrated_alerts/latest/query/json` with SQL + geometry | Confidence low/nominal/high maps to ours. Check per-dataset terms. |
| 4 | Copernicus Data Space (Sentinel-1/2) | Imagery, NDVI, water indices | Free account → OAuth client (client credentials). `sentinelhub-py` with CDSE base URL `sh.dataspace.copernicus.eu` and CDSE token URL | Default sentinelhub-py URLs do not work for CDSE: set both. Monthly processing quota on the free tier. |
| 5 | PDOK (NL) | Boundaries, land use | No key. OGC API / WFS | Mostly CC0 / CC BY. |
| 6 | Global Mangrove Watch | Mangrove extent | Public API | Check dataset licence. |
| later | IUCN Red List | Threat status | Token | Terms restrict commercial use: needs a decision first. |
| later | Landsat via Microsoft Planetary Computer STAC | Historical imagery | No key for public STAC | Alternative to USGS login. |
| later | Google Earth Engine | Large-scale analysis | Registered cloud project | Non-commercial is free. Optional. |

Rules carried over from `CLAUDE.md`: keys never reach the browser, detections are indicators not proof, demo labelling stays.

## Deploy

```
docker compose up -d --build
```

- `api`: Uvicorn, serves `/api` and `frontend/`.
- `worker`: same image, runs `python -m app.jobs.scheduler`.
- `caddy`: HTTPS and reverse proxy to `api`.
- Volumes: `data/` (SQLite + image cache). Secrets come from `.env` on the server.
- Target: one small VM (2 vCPU / 4 GB) on any provider. Fly.io or Railway also work with a mounted volume.

## Phases

0. **Scaffold**: FastAPI, SQLite, Alembic, Docker Compose, demo seed from today's arrays, UI reads from `/api`. Demo looks identical.
1. **First live data**: FIRMS + GBIF adapters, worker schedule, Data sources view shows real run status.
2. **Forest + imagery**: GFW alerts. Copernicus thumbnails for each alert (before/after true colour + NDVI).
3. **Context layers**: PDOK, Mangrove Watch, restoration NDVI time series.
4. **Hardening**: auth for collaborators, Litestream backups, deploy pipeline, Postgres if needed.

## Open decisions

- Hosting provider for the API (VM vs Fly.io/Railway).
- AI agents: none exist today. Whether to add them (e.g. summarising evidence, triaging alerts) is a separate design.
- Commercial use: decides whether CC BY-NC records and IUCN data can be shown.
