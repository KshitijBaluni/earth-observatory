# Status, risks and issues

Snapshot: **2026-12-23**, `main` at `cb8434d`. Design and diagrams of the system: [ARCHITECTURE.md](ARCHITECTURE.md).
Update this file when a phase, risk or blocker changes. Nightly progress is in the `Nightly report` issues.

## Progress

```mermaid
gantt
  title Phases (milestone due dates)
  dateFormat YYYY-MM-DD
  axisFormat %d %b
  tickInterval 2week
  section Built
  0 Scaffold               :done,   p0, 2026-12-15, 2026-12-22
  1 First live data        :active, p1, 2026-12-15, 2027-01-12
  section Next
  2 Forest + imagery       :active, p2, 2026-12-16, 2027-02-02
  3 Context layers         :crit,   p3, 2027-01-12, 2027-02-23
  4 Hardening              :active, p4, 2026-12-16, 2027-03-16
  5 In-product AI          :        p5, 2027-03-16, 2027-04-06
```

`crit` (red) = every issue in the phase is blocked on an owner decision.

| Phase | Closed | Open | Left to do |
|---|---|---|---|
| 0 Scaffold | 2 | 0 | — |
| 1 First live data | 16 | 1 | #11 GitHub agent (owner: secret) |
| 2 Forest + imagery | 5 | 2 | #12 imagery: built, needs one test with real CDSE credentials (owner); #2 GFW (blocked) |
| 3 Context layers | 0 | 3 | #13, #14, #15 (all blocked) |
| 4 Hardening | 18 | 5 | #74 compose check (in review, #75); #4 rest (Story contrast decision: owner; screen-reader pass: needs a person), #19 rest (world outline source: owner); #16 SSH deploy (needs VPS; image → GHCR done), #17 blocked |
| 5 In-product AI | 1 | 1 | #21: design proposal in [IN_PRODUCT_AI.md](IN_PRODUCT_AI.md); build waits on owner decisions (budget, key, model, data handling) |

## What shipped (on `main`)

| PR | Change |
|---|---|
| #22 | Phase 0: FastAPI + SQLite + Alembic, Docker Compose, demo seed, UI reads `/api` |
| #23, #25 | Live sources: NASA FIRMS fires (every 3 h), GBIF species (daily, CC0/CC BY only) |
| #24 | Connected mode shows live records; demo and live never mixed |
| #26 | Source run status in the UI; token-protected manual ingest endpoint |
| #27 | README screenshots and globe GIF |
| #28, #30 | `index.html` split into `css/` + 10 ordered `js/` files; Prettier + CI check (closes #3) |
| #35 | Accessibility first pass: AA contrast tokens, skip link, focus handling (#4 continues) |
| #36 | Architecture diagrams and this status page |
| #32, #33 | Sentinel-2 before/after thumbnails + NDVI per live alert (CDSE Process API), scene id / date / cloud % from the Catalog |
| #34 | Litestream backups (compose profile `backup`), restore on empty volume; fixed compose `env_file` (closes #18) |
| #37 | Thumbnails in the record panel for live alerts; NDVI on click |
| #39 | Accessibility second pass: heading order, row buttons, search combobox (#4 continues) |
| #40 | Attributions panel on Data sources, built from stored licences (#19 continues) |
| #41 | three.js and Inter served from `frontend/vendor/`, no CDN (closes #20) |
| #42 | Optional worker pre-render of true-colour thumbnails (off by default) |
| #43 | Shared Copilot / Claude Code agents, instructions, skills and prompts under `.github/` |
| #44 | Docs: imagery panel decisions, status refresh |
| #46 | Attributions panel credits cached Copernicus imagery (#19 continues) |
| #47 | Scrolling tables reachable with the keyboard at ≤ 800 px (#4 continues) |
| #48 | Phase 5 design proposal: [IN_PRODUCT_AI.md](IN_PRODUCT_AI.md) (#21) |
| #49, #52, #53 | Keyboard access to every 3D terrain marker, phone-width chip layout, arrow/zoom keys for the 3D camera (#4 continues) |
| #51, #62 | Attributions panel lists the GBIF datasets behind live species records (migration 0004), named by title (migration 0005) (#19 continues) |
| #57 | Nightly agent picks the next planned item when no issue is eligible |
| #58 | `/api/v1/alerts` filters: `category`, `since`, `bbox` (closes #54) |
| #60 | Planning view "What is real" table brought up to date (closes #55) |
| #61 | CI publishes the image to GHCR on every merge to `main` (closes #56; first run passed 2026-12-20) |
| #64, #67 | Docs: status refresh; `ARCHITECTURE.md` Data model section matches `models.py` |

Live demo (static, demo data): https://kshitijbaluni.github.io/earth-observatory/

## Open PRs

Each night's PRs are also listed in that night's `Nightly report` issue.

| PR | Issue | Change | Depends on |
|---|---|---|---|
| #69 | #70 | GBIF 429/5xx retry uses `tenacity` (same behaviour); Stack table corrected | — |
| #73 | #72 | FIRMS and CDSE imagery get the same retry through one shared `retrying()` policy | #69 (stacked) |
| #75 | #74 | CI validates `compose.yaml` with all profiles (`docker compose config`, R2) | — |
| this PR | #76 | This status refresh and the work queue below | #75 (stacked) |

Merge order: #69 → #73 (retarget it to `main` first), and #75 → #76 the same way. The two chains are independent.

## Blocked on the owner

```mermaid
flowchart LR
  subgraph D[Owner decisions]
    L[Confirm data licences]
    N[Allow hosts in the agent's<br/>cloud environment network]
    V[Choose VPS + set up access]
    K[Add secrets / keys]
    C[Product choices]
  end
  L --> I2["#2 GFW alerts"] & I13["#13 PDOK"] & I14["#14 Mangrove Watch"]
  N --> I2 & I13 & I14
  V --> I16["#16 deploy pipeline"]
  K --> I11["#11 GitHub agent"] & P32x["#12 CDSE OAuth client<br/>(real test)"] & P34x["Backup bucket + keys (#34)"]
  C --> I15["#15 real restoration sites"] & I17["#17 sign-in method"] & A4["#4 Story dimmed chapters"] & A19["#19 world outline source"] & I21["#21 AI: go/no-go, budget,<br/>key, model"]
  I16 --> LIVE[Public Connected mode<br/>+ scheduled ingest]
  classDef b fill:#f8d7da,stroke:#c62828,color:#111
  class I2,I13,I14,I15,I16,I17,I11,P32x,P34x,A4,A19,I21 b
```

## Nightly work queue

What the nightly agent (02:00–06:00 IST, one PR per run) can build, in order. When this list is empty, it does
nothing until a `needs-owner` label is removed or a new issue is filed.

**Ready now:** nothing beyond the open PRs above (#72, #74, #76 are in review).

**Unblocked by one owner answer** (reply on the issue and remove `needs-owner`; the next night builds it):

| Issue | What the owner decides or provides | What the agent then builds |
|---|---|---|
| #4 | Story view: keep the dimmed chapters (and accept the AA miss), or raise their contrast | The contrast fix and an `ACCESSIBILITY.md` update |
| #19 | Which source the world outline (`js/data/world.js`) is credited to, or a replacement with a known licence | The credit on the Attributions panel, or the swapped outline |
| #2 | GFW key in the server `.env`, GLAD-L/GLAD-S2 terms confirmed, and `data-api.globalforestwatch.org` allowed in the agent's network | The GFW integrated-alerts adapter, mocked tests, off without a key |
| #13 / #14 | Dataset licences confirmed, and the PDOK / Mangrove Watch hosts allowed in the agent's network | Context-layer adapters (first geometry migration) |
| #15 | Where real restoration sites come from | Site import and the NDVI time series |
| #16 | VPS provider, region and SSH access | The SSH deploy step after the GHCR publish |
| #17 | Sign-in method | Collaborator login and roles |
| #11 | `CLAUDE_CODE_OAUTH_TOKEN` or `ANTHROPIC_API_KEY` as a repo secret | The `@claude` GitHub Action workflow |
| #21 | Go/no-go, budget, key holder, model (see [IN_PRODUCT_AI.md](IN_PRODUCT_AI.md)) | Evidence summaries, then alert triage |

**Needs the owner's hands, not code:** one real CDSE credential test (#12), one real GBIF run to check dataset
titles (R5), a backup bucket (#34), and a screen-reader pass (#4).

## Risks

```mermaid
quadrantChart
  title Open risks: likelihood vs impact (IDs match the table)
  x-axis Low likelihood --> High likelihood
  y-axis Low impact --> High impact
  quadrant-1 Act now
  quadrant-2 Plan for
  quadrant-3 Watch
  quadrant-4 Reduce
  R1: [0.88, 0.78]
  R4: [0.38, 0.8]
  R5: [0.68, 0.62]
  R6: [0.22, 0.93]
  R7: [0.2, 0.72]
  R8: [0.35, 0.42]
  R10: [0.85, 0.22]
```

| # | Risk | Likelihood | Impact | Mitigation | Track |
|---|---|---|---|---|---|
| R1 | **No server.** Ingest runs only by hand on the owner's machine; Connected mode isn't public; data goes stale. | High | High | Choose a VPS; deploy with `compose.yaml` (worker included). CI already publishes the image to GHCR on every merge (#61), so the server only pulls. The GHCR package starts private: make it public or give the VPS a read token. | #16 |
| R2 | ✅ **Resolved 2026-12-17** (#34). `env_file` on `main` was a mapping that the Compose spec rejects, so `docker compose up` failed. CI only built the image, so it wasn't caught. | — | — | Fixed. CI's `docker` job now runs `docker compose --profile prod --profile backup config --quiet` (#74). | #34, #74 |
| R3 | ✅ **Resolved 2026-12-16.** `main` had no branch protection. Now protected for everyone, admins included: PR required (0 approvals), the 4 CI checks must pass, no force-push or deletion. New required CI jobs must be added to the protection by hand. | — | — | Done. | — |
| R4 | **Public repo, unattended agent.** Anyone can comment on issues the nightly agent reads (prompt injection). No connectors are attached, which limits the damage. | Medium | High | Tell the agent to act only on the owner's comments. Branch protection (R3) stops it reaching `main` without a PR. | — |
| R5 | **Integrations never run for real.** CDSE imagery (#32, #33, #42), S3 backups (#34) and GBIF dataset titles (#62) were tested against mocks only; the agent's sandbox can't reach those hosts. | High | Medium | One manual test with real credentials: check one live alert's thumbnails against its location. One real GBIF run, then check dataset titles on the Attributions panel. | #12, #34, #19 |
| R6 | **Licences not confirmed** for GFW components, PDOK datasets, Mangrove Watch; CDSE terms page wasn't readable from the sandbox. Commercial use depends on it. | Medium | Very high | Owner checks the official terms and records them on each issue. | #2, #13, #14 |
| R7 | **Backups not switched on.** Litestream is on `main` (#34) but no bucket is chosen, so SQLite lives on one volume. | Low (no server yet) | High | Pick a bucket and add its keys before the first deploy. | #34 |
| R8 | **Imagery spends free CDSE quota** on a public endpoint. | Medium | Medium | Daily cap `IMAGERY_DAILY_LIMIT`; demo alerts never render; NDVI only on click; pre-render off by default and capped at half the daily limit. | #12 |
| R9 | ✅ **Resolved 2026-12-17** (#41). three.js and Inter are served from `frontend/vendor/`; no CDN or Google Fonts requests. | — | — | Done. A test fails if a CDN link returns. | #20 |
| R10 | **Agent work queue nearly empty.** Apart from the three in review (#72, #74, #76), all 11 open issues wait on the owner. | High | Low | Answer one row of the [Nightly work queue](#nightly-work-queue) table. | `needs-owner` |

## Known issues

- Story view: dimmed chapters fail AA contrast (the bulk of the remaining axe findings). Decision needed on #4.
  Heading order, table-row buttons and the search combobox are fixed (#39); scrolling tables are keyboard-reachable
  at ≤ 800 px (#47); 3D markers are reachable from the terrain records list and the 3D camera has keys (#49, #53). Details: [ACCESSIBILITY.md](ACCESSIBILITY.md).
- No real screen-reader test yet (#4).
- Attributions: the panel on the Data sources view (#40) is built from stored licences and, in Connected mode,
  credits cached Copernicus imagery with its data years (#46) and lists every GBIF dataset behind the live species
  records, linked to its GBIF.org page (#51), named by title once the worker has looked it up (#62). Still open on #19: the source of the world map outline.
- `iucn_status` stays empty by design (IUCN terms bar commercial use).
