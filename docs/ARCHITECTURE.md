# Architecture plan (v1)

Status: decisions agreed (see Decisions). Phases 0 and 1 built except the GitHub agent (#11); phase 2 imagery built (#12, awaiting a test with real CDSE credentials), GFW alerts (#2) blocked. Phase: proof of concept.
Progress, open risks and issues: [STATUS.md](STATUS.md) (dated snapshot).

## Goal

Turn the single-file prototype into a small deployable app:
the same UI, backed by a Python API that stores records in SQLite and pulls real data from open Earth-observation sources.
Demo mode stays available and clearly labelled.

## System today

Colours: green = on `main`, amber = in an open PR, red = blocked on the owner, grey = planned.

```mermaid
flowchart LR
  subgraph SRC[Data sources]
    FIRMS[NASA FIRMS<br/>fires, every 3 h]:::built
    GBIF[GBIF<br/>species, daily]:::built
    CDSE[Copernicus Data Space<br/>Sentinel-2 imagery]:::built
    GFW[Global Forest Watch #2]:::blocked
    CTX[PDOK #13 · Mangrove Watch #14]:::blocked
  end
  subgraph SRV["Server: Docker Compose (no VPS yet, #16)"]
    W[worker<br/>APScheduler]:::built
    DB[(SQLite WAL<br/>+ image cache volume)]:::built
    API[api<br/>FastAPI]:::built
    CAD[caddy HTTPS]:::planned
    LS[litestream<br/>profile backup]:::built
  end
  S3[(S3 bucket<br/>provider not chosen)]:::blocked
  UI[Browser UI<br/>frontend/]:::built
  PAGES[GitHub Pages<br/>static demo]:::built
  FIRMS & GBIF --> W
  CDSE -. on first request .-> API
  CDSE -. optional pre-render .-> W
  W -->|rows + source_run| DB
  API <--> DB
  LS --> S3
  DB --- LS
  CAD --> API
  API -->|/api/v1/bootstrap| UI
  PAGES -->|no API: inline demo data| UI
  classDef built fill:#d4edda,stroke:#2e7d32,color:#111
  classDef pr fill:#fff3cd,stroke:#b7791f,color:#111
  classDef blocked fill:#f8d7da,stroke:#c62828,color:#111
  classDef planned fill:#eceff1,stroke:#78909c,color:#111
```

- Data only refreshes when the worker runs. With no server yet, that means by hand on the owner's machine
  (`app.jobs.run_once`), so Connected mode is not publicly visible.
- GitHub Pages serves `frontend/` only. With no API it uses the inline demo arrays, so the public site is demo only.

### How the page loads data

```mermaid
sequenceDiagram
  participant B as Browser (js/live.js)
  participant A as API
  participant D as SQLite
  B->>A: GET /api/v1/bootstrap?mode=demo (1.5 s timeout)
  alt API answers
    A->>D: is_demo = true rows
    A-->>B: records → replace arrays in place
  else no API (GitHub Pages)
    B->>B: keep inline demo arrays (js/data/demo.js)
  end
  B->>A: first switch to Connected: ?mode=live
  A->>D: is_demo = false, alerts 7 days, species 30 days
  A-->>B: live records (demo and live never mixed)
```

### Frontend files (since #3)

Classic `<script>` files, one global scope, loaded in this order. A file may only use names from files above it
at load time.

```mermaid
flowchart LR
  H[index.html] --> C[css/app.css]
  H --> D1[data/demo.js] --> D2[data/world.js] --> M[map.js] --> ST[story.js] --> N[nav.js]
  N --> R[roadmap.js] --> G[globe.js] --> CO[core.js] --> V[views.js] --> L["live.js<br/>boot()"]
```

### How work gets built

```mermaid
flowchart LR
  I[Open issues<br/>milestone order] --> NA[Nightly cloud agent<br/>02–06 IST, 1 PR per run]
  I -. needs-owner .-> O[Owner decision]
  O -. label removed .-> I
  NA --> PR[PR on agent/N branch<br/>stacked if files overlap]
  PR --> CI[CI: backend, demo-data-in-sync,<br/>frontend-format, docker]
  NA --> REP[Nightly report issue]
  CI --> RV[Owner reviews in the morning]
  REP --> RV
  RV -->|merge| MAIN[main] --> PG[Pages redeploys frontend/]
  MAIN --> IMG[CI publishes image<br/>to GHCR]
```

The agent never merges or pushes to `main`; branch protection enforces this (PR and the 4 CI checks required, admins included). Stacked PRs: merge from the bottom; retarget each child PR to `main`
before deleting the merged branch, or GitHub closes the child.

## Stack

| Layer | Choice | Why |
|---|---|---|
| Language | Python 3.12 | Best EO ecosystem (STAC, Sentinel Hub, rasterio). |
| API | FastAPI + Pydantic v2 + Uvicorn | Async, typed, auto OpenAPI docs at `/docs`. |
| DB | SQLite (WAL mode) via SQLAlchemy 2 + Alembic | Zero ops. Alembic keeps a clean path to Postgres/PostGIS later. |
| Geo | Points as `lat`, `lon` today; `bbox` and GeoJSON text columns (Shapely for geometry ops) when a feature needs shapes | Avoids SpatiaLite setup in v1. |
| HTTP clients | `httpx` + `tenacity` retries ✅ | One client per source, rate-limit aware. GBIF, FIRMS and CDSE imagery retry 429/5xx twice (2 s, then 4 s) through one `tenacity` policy, `retrying()` in `app/sources/base.py`; new adapters use it too. |
| Scheduled ingest | APScheduler in a separate `worker` process | No Redis/Celery needed for v1. |
| Imagery | CDSE Sentinel Hub Process and Catalog (STAC) APIs via `httpx` (`app/imagery.py`) | Rendered thumbnails/NDVI via Process API; scene search via the Catalog API. Plain `httpx` rather than `sentinelhub-py` (which uses `requests`), so tests mock it with `httpx.MockTransport` like the source adapters. |
| Image cache | PNG/COG files on a Docker volume, path stored in DB | Never put image blobs in SQLite. |
| Frontend | Existing UI, served by FastAPI; inline arrays replaced by `fetch('/api/...')` | No rewrite. Split into ordered classic scripts, no build step (issue #3). three.js and Inter are vendored in `frontend/vendor/` (#20): no third-party requests. |
| Config | `pydantic-settings`, `.env` (git-ignored), `.env.example` committed | All keys server-side only. |
| Quality | `pytest`, `ruff`, `mypy` (optional), `httpx.MockTransport` to mock source APIs | Tests never hit real APIs. |
| Packaging | `uv` + `pyproject.toml` | Fast, reproducible installs in Docker. |
| Deploy | Docker Compose: `api`, `worker`, `caddy` (HTTPS) on one small VM | Running in minutes on any VM. |
| Backups | Litestream 0.5 → S3-compatible bucket (compose profile `backup`) ✅ | Continuous SQLite backups, 7 days of point-in-time restore. Runbook: [BACKUPS.md](BACKUPS.md). |
| CI/CD | GitHub Actions: lint + test, `compose.yaml` validated with all profiles ✅ (#74), build image → GHCR ✅ (#56), deploy | Pages keeps hosting the static demo. |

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
    api/imagery.py     # Sentinel-2 thumbnail metadata + PNG routes (#12)
    imagery.py         # CDSE client: OAuth token, Catalog scene search, Process API render
    imagery_cache.py   # render-and-cache + daily cap, shared by the API and the worker
    sources/           # SourceAdapter contract + one module per provider (phase 1+)
    jobs/scheduler.py  # APScheduler worker; logs each run in source_run
    jobs/prerender.py  # optional imagery pre-render (off unless IMAGERY_PRERENDER_PER_RUN > 0)
    jobs/run_once.py   # run one source now from the command line
    seed/demo.py       # loads demo_data.json, flagged is_demo=true
    seed/demo_data.json  # generated from frontend/js/data/demo.js
  alembic/             # migrations 0001–0005 (0004: occurrence.dataset_key, 0005: gbif_dataset)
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
  vendor/three/        # three.js r128 + MIT licence (served locally, #20)
  vendor/inter/        # Inter woff2 subsets, inter.css, OFL licence (served locally, #20)
scripts/
  export-demo-data.mjs # regenerates demo_data.json from frontend/js/data/demo.js
package.json           # dev-only: Prettier for frontend/ (nothing ships to users)
.prettierrc.json       # printWidth 110; .prettierignore skips js/data/world.js
docker/
  Dockerfile           # one image for api and worker
  Caddyfile
compose.yaml
.env.example
docs/
  ARCHITECTURE.md      # this file: design, diagrams, decisions
  STATUS.md            # dated snapshot: progress, open PRs, risks, issues
  ACCESSIBILITY.md     # WCAG checks, fixes, open items
  IN_PRODUCT_AI.md     # phase 5 proposal: AI evidence summaries and alert triage (#21)
```

## Data model

As built in `backend/app/models.py` (migrations 0001–0005).

Every record table (`alert`, `restoration_site`, `human_activity`, `occurrence`, `evidence`) shares these columns:
`pk` (integer, keeps insertion order), `id` (the public record id the UI uses, unique), `region_key`, `country`,
`region_name`, `ecosystem`, `lat`, `lon`, and provenance: `source`, `external_id`, `licence`, `attribution`,
`fetched_at`, `is_demo`. `(source, external_id)` is unique, so re-ingesting is idempotent.

- `region`: key, name, country, lat, lon, ecosystem, ecosystems (JSON list)
- `alert`: category, type, area_ha, confidence, detection_source, observed_on, status
- `restoration_site`: name, area_ha, started_on, progress_pct, field_status, ndvi, objective
- `human_activity`: name, reference, alert_ids (JSON list), obligation, open_questions
- `occurrence`: species, iucn_status, basis, observed_on, invasive (empty = not reported by the source), dataset_key (GBIF dataset UUID, for dataset credits)
- `evidence`: category, linked_id (the record it supports), org, url, observed_on, processed_on, method, confidence, status, reviewer, notes, version
- `gbif_dataset`: key (UUID), title, fetched_at. Source metadata, not a record (no demo flag): names datasets on the Attributions panel
- `data_source`: name, url, provides, terms, state, position (the providers listed on the Data sources view)
- `imagery_asset`: record_id (alert or site), provider, kind (truecolor/ndvi), period (before/after), window_from, window_to, licence, attribution, scene_id, captured_at, cloud_pct, file_path, created_at. Unique on (record_id, kind, period).
- `source_run`: source, started_at, finished_at, rows_added, error (ingest log, shown on the Data sources view)

No table stores a bounding box or polygon yet: every record is a point (`lat`, `lon`). Geometry columns (GeoJSON
text, see Stack) arrive with a migration when a feature needs shapes, e.g. the context layers (#13, #14) or real
restoration sites (#15).

## API (read-only for the UI)

```
GET  /api/health
GET  /api/v1/bootstrap?mode=demo|live          # everything the current UI needs, one request   (phase 0)
GET  /api/v1/{alerts|restoration|human-activity|biodiversity|evidence}?mode=&region=&limit=&offset=   (phase 0)
GET  /api/v1/{collection}/{id}                                                                         (phase 0)
GET  /api/v1/sources                            # state, configured, interval, last run (UTC)    (phase 1 ✅)
GET  /api/v1/alerts?category=&since=&bbox=      # extra filters, combine with mode/region/paging  (phase 1 ✅, #54)
                                                 # category: comma-separated; since: ISO date, inclusive;
                                                 # bbox: west,south,east,north (west > east crosses 180°);
                                                 # 422 on bad input or on other collections
GET  /api/v1/attributions?mode=demo|live      # credits + licence counts per source, GBIF datasets,
                                                 # + imagery (phase 4 ✅, #19)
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
| 1 ✅ | NASA FIRMS | Active fire detections | Free `MAP_KEY`. `GET /api/area/csv/{KEY}/{SOURCE}/{bbox}/{days}` | Built: `app/sources/firms.py`. VIIRS NOAA-20 + NOAA-21 (Suomi NPP NRT stopped 2026-11-02), 2-day window every 3 h = 20 transactions per run (limit 5,000 / 10 min). Key is in the URL path: httpx request logging is silenced and errors are redacted. Forces IPv4 (FIRMS IPv6 times out on some networks). Retries 429/5xx twice (2 s, 4 s), #72. |
| 2 ✅ | GBIF | Species occurrences | No key for reads. `api.gbif.org/v1/occurrence/search` | Built: `app/sources/gbif.py`. Daily, last 30 days in 7-day windows newest first (results come oldest first), max 600 records / 6 requests per region, retries 429/5xx. Only CC0 1.0 and CC BY 4.0, checked again per record; licence and rights holder stored and shown with each live record; dataset key stored for the dataset list on the Attributions panel, and each dataset's title looked up once from `api.gbif.org/v1/dataset/{key}` (most-cited first, max 50 per run; a failed lookup is retried next run and never fails the ingest). Only the title is kept: dataset citations name their authors. Not stored: GBIF's IUCN category (IUCN terms) and observer names (personal data). Invasive is unknown unless the record says so. |
| 3 | Global Forest Watch Data API | Integrated deforestation alerts, tree-cover loss | API key, `x-api-key` header. `POST /dataset/gfw_integrated_alerts/latest/query/json` with SQL + geometry | Confidence low/nominal/high maps to ours. Integrated alerts listed as CC BY 4.0 (RADD confirmed CC BY 4.0); confirm GLAD-L/GLAD-S2 terms before launch. |
| 4 ✅ | Copernicus Data Space (Sentinel-1/2) | Imagery, NDVI, water indices | Free account → OAuth client (client credentials). Process API at `sh.dataspace.copernicus.eu` with the CDSE token URL | Built: `app/imagery.py`, `app/api/imagery.py`. Sentinel-2 L2A, least-cloudy scene (≤ 60 % cloud) in 60 days before / up to 30 days after the alert date, 256 px ≈ 2.8 km square. Before each render the CDSE Catalog API picks the main scene (least cloudy, ties most recent) and stores its id, capture time and cloud %; no scene means no render, and a Catalog failure still renders without metadata. Process and Catalog calls retry 429/5xx twice (2 s, 4 s), #72. Rendered on first request, cached on the data volume (`IMAGERY_DIR`), capped by `IMAGERY_DAILY_LIMIT` (default 200/day). Optional worker pre-render (`app/jobs/prerender.py`, off by default): with `IMAGERY_PRERENDER_PER_RUN` > 0, each hourly run renders that many true-colour thumbnails of live alerts from the last 7 days (highest confidence, then newest; "after" only once the alert is 5 days old, since cached images are never re-rendered), and never uses more than half the daily limit, so on-demand views keep the rest. NDVI is never pre-rendered. Live alerts only. Shown in the record panel of live alerts in Connected mode (#37): before/after true colour loads with the panel, with scene date, cloud % and the Copernicus credit; NDVI loads only when the user clicks "Show vegetation index". Demo alerts and the static site never request imagery. Default sentinelhub-py URLs do not work for CDSE: both are settings (`CDSE_BASE_URL`, `CDSE_TOKEN_URL`). Sentinel data is free for commercial use with credit. The free processing quota is capped; production volume moves to paid Sentinel Hub (CREODIAS). |
| 5 | PDOK (NL) | Boundaries, land use | No key. OGC API / WFS | Mostly CC0 / CC BY. |
| 6 | Global Mangrove Watch | Mangrove extent | Public API | Check dataset licence. |
| excluded | IUCN Red List | Threat status | Token | Terms bar commercial use without a licence. Not used unless one is bought. Keep the `iucn_status` field empty until then. |
| later | Landsat via Microsoft Planetary Computer STAC | Historical imagery | No key for public STAC | Alternative to USGS login. |
| excluded | Google Earth Engine | Large-scale analysis | Registered cloud project | Free tier is non-commercial only. Use CDSE / Planetary Computer instead. |

### Commercial-use rules

The product will be commercial, so every source must allow commercial use.

- Ingest only data whose licence allows commercial use (CC0, CC BY, public domain, Copernicus/NASA open terms). No NC licences.
- Store `licence` and attribution on every row. Show an attributions page in the app (e.g. "Contains modified Copernicus Sentinel data [year]", "NASA FIRMS", GBIF dataset citations, "Global Forest Watch / WRI").
  Built (#19) as the Attributions panel on the Data sources view: `/api/v1/attributions` groups the licence stored on
  each row by source, for the current mode only, with the adapter's credit text. Per-record credit (GBIF rights holder)
  stays in the record panel. For GBIF it also lists each dataset behind the records (`occurrence.dataset_key`,
  most records first, up to 100 plus the total), linked to its GBIF.org page, which gives the dataset's own citation. Each is named by its title (`gbif_dataset`) once looked up, else by its key.
  Without a backend it credits the inline demo data only. In Connected mode it also credits
  cached satellite images (one `imagery_asset` row each) with the years of their data, e.g. "Contains modified
  Copernicus Sentinel data 2025, 2026". Images have no demo flag: they exist for live alerts only.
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
  The first half is built (#56): the `publish-image` job in `.github/workflows/ci.yml` runs on every push to `main`
  once all other CI jobs pass, and pushes `ghcr.io/kshitijbaluni/earth-observatory` tagged `sha-<short commit>` and
  `main`, logging in with `GITHUB_TOKEN` (`packages: write` on that job only, no other secrets). PRs only build
  (`docker` job), never push. The SSH step waits on the VPS (#16); `compose.yaml` still builds locally until then.

## Phases

| Phase | Scope | Status (2026-12-20) |
|---|---|---|
| 0 Scaffold | FastAPI, SQLite, Alembic, Compose, demo seed, UI reads `/api`, Pages fallback | ✅ done |
| 1 First live data | FIRMS ✅, GBIF ✅, Connected mode ✅, source status ✅, frontend split #3 ✅, alert filters #54 ✅ | GitHub agent #11 waits on owner |
| 2 Forest + imagery | GFW alerts #2; Copernicus thumbnails per alert #12 | #12: imagery API ✅, scene metadata ✅, record panel ✅, worker pre-render ✅; real-credential check waits on owner; #2 blocked |
| 3 Context layers | PDOK #13, Mangrove Watch #14, restoration NDVI #15 | all blocked on owner (licence, network, data) |
| 4 Hardening | login #17, backups #18, image → GHCR #56, deploy #16, attributions #19, vendor CDN #20, accessibility #4 | #18 backups ✅ (profile `backup`; bucket still to choose); #20 vendored ✅; #19 attributions panel ✅; #4 two passes ✅; image → GHCR ✅ (#56); #16 SSH deploy, #17 blocked |
| 5 In-product AI | evidence summaries, alert triage #21 | design proposal in [IN_PRODUCT_AI.md](IN_PRODUCT_AI.md); waits on owner decisions |

Notes on what is built: the live bootstrap carries alerts from the last 7 days and species records from the last
30; the 3D terrain shows one marker per grid cell when a region has more than 80.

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

Summarising an alert's evidence and suggesting a review order for new alerts. Built on the Claude API from the Python backend, server-side only, live data only, labelled as AI-generated and not evidence. Proposal (not yet decided or built): [IN_PRODUCT_AI.md](IN_PRODUCT_AI.md).

## Decisions

| Topic | Decision | Date |
|---|---|---|
| Hosting (POC) | Docker Compose on one small EU VPS. Fly.io as fallback. Pages stays for the static demo. | 2026-12-15 |
| Backups | Litestream as a sidecar container sharing the data volume (not inside the app image), opt-in compose profile. Auto-restore only into an empty volume; point-in-time restores are manual. Imagery cache not backed up (re-renderable). | 2026-12-16 |
| AI agents | Yes. Start with Claude Code in GitHub Actions for code and site work. In-product agents later. | 2026-12-15 |
| Frontend split (#3) | No build step. Classic `<script>` files in a fixed order sharing one global scope (PR A); Prettier as a dev-only formatter with a CI check (PR B). ES modules or a framework only via a separate proposal. | 2026-12-15 |
| Imagery for demo alerts | None. Real satellite images next to simulated alerts would suggest they were observed. | 2026-12-16 |
| Imagery in the record panel (#12) | Only true colour (before + after, 2 renders) loads with a live alert's panel; NDVI (2 more) loads on click. Every PNG counts against `IMAGERY_DAILY_LIMIT` on first render, so opening a panel costs half as much quota. Worker pre-render, when on, also does true colour only. | 2026-12-16 |
| Nightly agent | A Claude Code cloud scheduled task runs at 02:00–06:00 IST, one PR per run, in milestone order. It skips `needs-owner` issues, writes a `Nightly report` issue, never merges. No connectors attached. | 2026-12-15 |
| Nightly agent: no eligible issue | It opens an issue for the next planned, unblocked item in this file (phase order) and builds it, instead of stopping. Only items already in the plan; anything needing an owner decision still gets `needs-owner`. | 2026-12-19 |
| Branch protection | `main`: PR required (0 approvals), checks backend, demo-data-in-sync, frontend-format, docker; applies to admins; no force-push or deletion. Strict up-to-date off, so stacked PRs merge without rebasing. | 2026-12-16 |
| Accessibility | WCAG 2.1 AA. Passes merged in #35, #39, #47; details in `docs/ACCESSIBILITY.md`. Clickable rows get a real button in the ID cell; search is an ARIA combobox (`aria-activedescendant`); scrolling tables get a Tab stop only when they overflow; 3D markers are reached from the terrain records list (one Tab stop, arrow keys); the canvas is a separate Tab stop for the camera only (arrow keys orbit, + / − zoom). | 2026-12-19 |
| Third-party assets (#20) | three.js r128 and Inter are committed in `frontend/vendor/` with their licences (MIT, OFL 1.1), served by the app and by Pages. Inter keeps Google Fonts' exact files and 28 `@font-face` rules so rendering doesn't change. No CDN, so no third-party requests from the page (GDPR, outages). | 2026-12-17 |
| Retries | `tenacity` for source-API retries (owner, #68), replacing GBIF's hand-written loop. Behaviour unchanged: 3 tries on 429/5xx, 2 s and 4 s waits; network errors are left to the transport's connect retries. | 2026-12-22 |
| Retries for FIRMS and imagery | The same policy (3 tries on 429/5xx, 2 s and 4 s) now covers FIRMS and the CDSE Process and Catalog calls (#72). On the imagery API path a failing CDSE call can hold one request for up to 6 s before the 502. The CDSE token request and the one-time refresh on 401 are unchanged. | 2026-12-23 |
| Commercial use | Yes, eventually. Only commercially licensed data. IUCN and Earth Engine excluded, GBIF NC records filtered. | 2026-12-15 |

## Still open

Tracked with `needs-owner` issues; summary and risks in [STATUS.md](STATUS.md).

- VPS provider and region, and who holds server access (#16).
- API key vs subscription token for the GitHub agent (#11).
- Licences: GFW integrated-alert components (#2), PDOK datasets (#13), Mangrove Watch (#14).
- Source of real restoration sites (#15); sign-in method (#17); backup bucket provider (#34).
- Budget for paid Sentinel Hub once the free quota is outgrown.
- In-product AI (#21): go/no-go and budget, which Anthropic account holds the key, model, data handling, who sees it. See [IN_PRODUCT_AI.md](IN_PRODUCT_AI.md#owner-decisions).
- Which S3-compatible bucket provider holds the backups (ideally the same region as the VPS, a different provider or account from the server).
