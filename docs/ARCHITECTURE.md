# Architecture plan (v1)

Status: decisions agreed (see Decisions). Phase 0 (scaffold) built; phases 1–5 scheduled as GitHub milestones. Phase: proof of concept.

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
| Imagery | CDSE Sentinel Hub Process and Catalog (STAC) APIs via `httpx` (`app/imagery.py`) | Rendered thumbnails/NDVI via Process API; scene search via the Catalog API. Plain `httpx` rather than `sentinelhub-py` (which uses `requests`), so tests mock it with `httpx.MockTransport` like the source adapters. |
| Image cache | PNG/COG files on a Docker volume, path stored in DB | Never put image blobs in SQLite. |
| Frontend | Existing UI, served by FastAPI; inline arrays replaced by `fetch('/api/...')` | No rewrite. Split into ordered classic scripts, no build step (issue #3). |
| Config | `pydantic-settings`, `.env` (git-ignored), `.env.example` committed | All keys server-side only. |
| Quality | `pytest`, `ruff`, `mypy` (optional), `respx` to mock source APIs | Tests never hit real APIs. |
| Packaging | `uv` + `pyproject.toml` | Fast, reproducible installs in Docker. |
| Deploy | Docker Compose: `api`, `worker`, `caddy` (HTTPS) on one small VM | Running in minutes on any VM. |
| Backups | Litestream 0.5 → S3-compatible bucket (compose profile `backup`) ✅ | Continuous SQLite backups, 7 days of point-in-time restore. Runbook: [BACKUPS.md](BACKUPS.md). |
| CI/CD | GitHub Actions: lint + test, build image → GHCR, deploy | Pages keeps hosting the static demo. |

SQLite limit: one writer and one host. Fine for this scale. Move to Postgres + PostGIS when there are multiple instances, heavy spatial queries, or many concurrent writers.

## Layout

As built in phase 0. Files grow into packages (`models/`, `services/`) when they get big.

```
backend/
  app/
    main.py            # FastAPI app factory; runs migrations, seeds demo data, mounts frontend at /
    config.py          # settings from env / .env
    db.py              # engine (SQLite WAL), sessions, alembic upgrade
    models.py          # SQLAlchemy tables
    ui_shape.py        # row <-> the UI's short-key record shape
    api/routes.py      # health, bootstrap, collections, sources
    sources/           # SourceAdapter contract + one module per provider (phase 1+)
    jobs/scheduler.py  # APScheduler worker; logs each run in source_run
    seed/demo.py       # loads demo_data.json, flagged is_demo=true
    seed/demo_data.json  # generated from frontend/js/data/demo.js
  alembic/             # migrations (0001 initial schema)
  tests/
  pyproject.toml, uv.lock
frontend/
  index.html           # shell: markup, <link> and ordered <script src> tags
  css/app.css          # all styles
  js/data/demo.js      # inline demo data (R, ST, ECO, AL, RE, HI, BI, EV, ALL, SRC)
  js/data/world.js     # WORLD map outline path (large, never edited)
  js/map.js            # projection, region maps, legend, donut
  js/story.js          # story chapters and scrolling map
  js/nav.js            # icons, nav groups, page titles, labels, setup()
  js/roadmap.js        # roadmap view
  js/globe.js          # 3D globe and terrain
  js/core.js           # tab/mode/filter state and helpers
  js/views.js          # filters, tables, views[], render(), record panel
  js/live.js           # mode toggle, API bootstrap, demo/live switching, boot()
scripts/
  export-demo-data.mjs # regenerates demo_data.json from frontend/js/data/demo.js
package.json           # dev-only: Prettier for frontend/ (nothing ships to users)
.prettierrc.json       # printWidth 110; .prettierignore skips js/data/world.js
docker/
  Dockerfile           # one image for api and worker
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
- `imagery_asset`: record_id (alert or site), provider, kind (truecolor/ndvi), period (before/after), window_from, window_to, licence, attribution, scene_id, captured_at, cloud_pct, file_path. Unique on (record_id, kind, period).
- `source_run`: source, started_at, finished_at, rows_added, error (ingest log, shown on the Data sources view)

## API (read-only for the UI)

```
GET  /api/health
GET  /api/v1/bootstrap?mode=demo|live          # everything the current UI needs, one request   (phase 0)
GET  /api/v1/{alerts|restoration|human-activity|biodiversity|evidence}?mode=&region=&limit=&offset=   (phase 0)
GET  /api/v1/{collection}/{id}                                                                         (phase 0)
GET  /api/v1/sources                            # state, configured, interval, last run (UTC)    (phase 1 ✅)
GET  /api/v1/alerts?category=&since=&bbox=      # extra filters                                   (phase 1)
GET  /api/v1/imagery/{alert_id}                 # the 4 thumbnails, windows, scenes, attribution  (phase 2 ✅)
GET  /api/v1/imagery/{alert_id}/{truecolor|ndvi}/{before|after}.png
                                                 # PNG; renders on first request, then cached;    (phase 2 ✅)
                                                 # live alerts only; 503 if CDSE unset, 429 over daily cap;
                                                 # 404 if the Catalog finds no scene in the window
POST /api/v1/admin/ingest/{source}              # Bearer ADMIN_TOKEN; runs in background, 202;   (phase 1 ✅)
                                                 # 409 if running or not configured; off if unset
```

`mode=demo` returns seeded rows only. `mode=live` returns ingested rows only. The UI's existing toggle drives it.

## Data sources: order of integration

| # | Source | What | Access | Notes |
|---|---|---|---|---|
| 1 ✅ | NASA FIRMS | Active fire detections | Free `MAP_KEY`. `GET /api/area/csv/{KEY}/{SOURCE}/{bbox}/{days}` | Built: `app/sources/firms.py`. VIIRS NOAA-20 + NOAA-21 (Suomi NPP NRT stopped 2026-11-02), 2-day window every 3 h = 20 transactions per run (limit 5,000 / 10 min). Key is in the URL path: httpx request logging is silenced and errors are redacted. Forces IPv4 (FIRMS IPv6 times out on some networks). |
| 2 ✅ | GBIF | Species occurrences | No key for reads. `api.gbif.org/v1/occurrence/search` | Built: `app/sources/gbif.py`. Daily, last 30 days in 7-day windows newest first (results come oldest first), max 600 records / 6 requests per region, retries 429/5xx. Only CC0 1.0 and CC BY 4.0, checked again per record; licence and rights holder stored and shown with each live record. Not stored: GBIF's IUCN category (IUCN terms) and observer names (personal data). Invasive is unknown unless the record says so. |
| 3 | Global Forest Watch Data API | Integrated deforestation alerts, tree-cover loss | API key, `x-api-key` header. `POST /dataset/gfw_integrated_alerts/latest/query/json` with SQL + geometry | Confidence low/nominal/high maps to ours. Integrated alerts listed as CC BY 4.0 (RADD confirmed CC BY 4.0); confirm GLAD-L/GLAD-S2 terms before launch. |
| 4 (backend ✅) | Copernicus Data Space (Sentinel-1/2) | Imagery, NDVI, water indices | Free account → OAuth client (client credentials). Process API at `sh.dataspace.copernicus.eu` with the CDSE token URL | Built: `app/imagery.py`, `app/api/imagery.py`. Sentinel-2 L2A, least-cloudy scene (≤ 60 % cloud) in 60 days before / up to 30 days after the alert date, 256 px ≈ 2.8 km square. Before each render the CDSE Catalog API picks the main scene (least cloudy, ties most recent) and stores its id, capture time and cloud %; no scene means no render, and a Catalog failure still renders without metadata. Rendered on first request, cached on the data volume (`IMAGERY_DIR`), capped by `IMAGERY_DAILY_LIMIT` (default 200/day). Optional worker pre-render (`app/jobs/prerender.py`, off by default): with `IMAGERY_PRERENDER_PER_RUN` > 0, each hourly run renders that many true-colour thumbnails of live alerts from the last 7 days (highest confidence, then newest; "after" only once the alert is 5 days old, since cached images are never re-rendered), and never uses more than half the daily limit, so on-demand views keep the rest. NDVI is never pre-rendered. Live alerts only. Not yet shown in the UI. Default sentinelhub-py URLs do not work for CDSE: both are settings (`CDSE_BASE_URL`, `CDSE_TOKEN_URL`). Sentinel data is free for commercial use with credit. The free processing quota is capped; production volume moves to paid Sentinel Hub (CREODIAS). |
| 5 | PDOK (NL) | Boundaries, land use | No key. OGC API / WFS | Mostly CC0 / CC BY. |
| 6 | Global Mangrove Watch | Mangrove extent | Public API | Check dataset licence. |
| excluded | IUCN Red List | Threat status | Token | Terms bar commercial use without a licence. Not used unless one is bought. Keep the `iucn_status` field empty until then. |
| later | Landsat via Microsoft Planetary Computer STAC | Historical imagery | No key for public STAC | Alternative to USGS login. |
| excluded | Google Earth Engine | Large-scale analysis | Registered cloud project | Free tier is non-commercial only. Use CDSE / Planetary Computer instead. |

### Commercial-use rules

The product will be commercial, so every source must allow commercial use.

- Ingest only data whose licence allows commercial use (CC0, CC BY, public domain, Copernicus/NASA open terms). No NC licences.
- Store `licence` and attribution on every row. Show an attributions page in the app (e.g. "Contains modified Copernicus Sentinel data [year]", "NASA FIRMS", GBIF dataset citations, "Global Forest Watch / WRI").
- Re-check each provider's terms before launch and on each new source. Record the check in the source's adapter docstring.
- Scraping is not allowed (e.g. PARIVESH). Official APIs only.

Rules carried over from `CLAUDE.md`: keys never reach the browser, detections are indicators not proof, demo labelling stays.

## Deploy

```
docker compose up -d --build
```

- `api`: Uvicorn, serves `/api` and `frontend/`.
- `worker`: same image, runs `python -m app.jobs.scheduler`.
- `caddy`: HTTPS and reverse proxy to `api`.
- `litestream` + `restore` (profile `backup`): `restore` runs once before `api` and restores `/data/earth.db` from the bucket only when the file is missing; `litestream` then replicates it continuously. Both run as the app's uid (10001) so restored files stay writable. Opt-in, because it needs a bucket and credentials in `.env`. Steps and restore drill: [BACKUPS.md](BACKUPS.md).
- Volumes: `data/` (SQLite + image cache). Secrets come from `.env` on the server.
- POC target: one small VPS in the EU (e.g. Hetzner), 2 vCPU / 4 GB. Same `compose.yaml` runs locally and on the server.
- GitHub cannot host the API: Pages is static only and Actions runners are not servers. Pages keeps serving the static demo.
- Alternative if we'd rather not manage a server: Fly.io with a mounted volume (one machine, because SQLite).
- Avoid free tiers without persistent disk (SQLite would be wiped on restart).
- Deploy flow: merge to `main` → Actions builds the image → pushes to GHCR → SSH to the VPS, `docker compose pull && up -d`.

## Phases

0. ✅ **Scaffold**: FastAPI, SQLite, Alembic, Docker Compose, demo seed from today's arrays, UI reads from `/api`. Demo looks identical. The page falls back to its inline data without a backend, so GitHub Pages keeps working.
1. **First live data**: FIRMS ✅ + GBIF ✅ adapters, worker schedule, Connected mode shows live records ✅ (bootstrap carries alerts from the last 7 days and species records from the last 30; 3D terrain shows one marker per grid cell when a region has more than 80), Data sources view shows real run status ✅.
2. **Forest + imagery**: GFW alerts (blocked: licence check and network access, see #2). Copernicus thumbnails for each alert (before/after true colour + NDVI): API ✅, record panel in the UI next.
3. **Context layers**: PDOK, Mangrove Watch, restoration NDVI time series.
4. **Hardening**: auth for collaborators, Litestream backups ✅ (profile `backup`; bucket still to choose), deploy pipeline, attributions page, Postgres if needed.
5. **In-product AI**: evidence summaries and alert triage (separate design).

## AI agents

Two separate uses. Only the first is in scope now.

### 1. Agents that work on the code and site (now)

Claude Code running in GitHub Actions (`anthropics/claude-code-action@v1`).

- Mention `@claude` in an issue or PR to have it implement, fix or explain. It opens a branch and a PR.
- Automatic review on every PR.
- Optional scheduled jobs: dependency bumps, broken-link checks, source-terms re-check.
- Reads `CLAUDE.md` for project rules, so keep that file current.
- Auth: a repo secret, either `CLAUDE_CODE_OAUTH_TOKEN` (from `claude setup-token`, tied to one person's subscription) or `ANTHROPIC_API_KEY` (billed per use, better once more people rely on it).
- Guardrails: agents open PRs only. A human reviews and merges. Branch protection on `main` (require PR, no force-push). Agents never get data-source keys.
- Setup: run `/install-github-app` in Claude Code, or add the workflow by hand.

### 2. Agents inside the product (later, phase 5)

For example summarising an alert's evidence or triaging new alerts. Built on the Claude API from the Python backend, server-side only. Designed separately once real data flows.

## Decisions

| Topic | Decision | Date |
|---|---|---|
| Hosting (POC) | Docker Compose on one small EU VPS. Fly.io as fallback. Pages stays for the static demo. | 2026-12-15 |
| Backups | Litestream as a sidecar container sharing the data volume (not inside the app image), opt-in compose profile. Auto-restore only into an empty volume; point-in-time restores are manual. Imagery cache not backed up (re-renderable). | 2026-12-16 |
| AI agents | Yes. Start with Claude Code in GitHub Actions for code and site work. In-product agents later. | 2026-12-15 |
| Frontend split (#3) | No build step. Classic `<script>` files in a fixed order sharing one global scope (PR A); Prettier as a dev-only formatter with a CI check (PR B). ES modules or a framework only via a separate proposal. | 2026-12-15 |
| Imagery for demo alerts | None. Real satellite images next to simulated alerts would suggest they were observed. | 2026-12-16 |
| Commercial use | Yes, eventually. Only commercially licensed data. IUCN and Earth Engine excluded, GBIF NC records filtered. | 2026-12-15 |

## Still open

- Which VPS provider and region, and who holds the server access.
- API key vs subscription token for the GitHub agent.
- Budget for paid Sentinel Hub once the free quota is outgrown.
- Which S3-compatible bucket provider holds the backups (ideally the same region as the VPS, a different provider or account from the server).
