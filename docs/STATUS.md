# Status, risks and issues

Snapshot: **2026-12-16**, `main` at `ec17403`. Design and diagrams of the system: [ARCHITECTURE.md](ARCHITECTURE.md).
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
| 1 First live data | 13 | 1 | #11 GitHub agent (owner: secret) |
| 2 Forest + imagery | 0 | 4 | #12 imagery (PRs #32, #33, #37), #2 GFW (blocked) |
| 3 Context layers | 0 | 3 | #13, #14, #15 (all blocked) |
| 4 Hardening | 1 | 7 | #18 backups (PR #34), #4 second pass (open PR), #19 attributions (open PR), #20 vendoring (open PR); #16, #17 blocked |
| 5 In-product AI | 0 | 1 | #21 |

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

Live demo (static, demo data): https://kshitijbaluni.github.io/earth-observatory/

## Open PRs

```mermaid
flowchart RL
  P34["#34 Litestream backups<br/>closes #18 · fixes compose env_file"] --> P33["#33 Sentinel-2 scene metadata<br/>#12 part 2"] --> P32["#32 Sentinel-2 thumbnails + NDVI<br/>#12 part 1 · migration 0003"] --> M[main]
  P37["#37 thumbnails in the record panel<br/>#12 part 3 · frontend only"] --> M
  P39["#39 accessibility second pass<br/>#4"] --> P37
  P40["#40 attributions panel<br/>#19"] --> P39
  P41["#41 vendor three.js + Inter<br/>closes #20"] --> P40
  classDef pr fill:#fff3cd,stroke:#b7791f,color:#111
  class P32,P33,P34,P37,P39,P40,P41 pr
```

All CI green and mergeable. Merge bottom-up (#32 → #33 → #34). #34 only shares docs, `.env.example` and `ci.yml`
with the imagery PRs; if #32 is rejected, #34 needs a rebase onto `main`. #37 is based on `main` and shares no
files with #32–#34; it shows images once #32 and #33 are merged, so merge it after them.
#39 → #40 → #41 are stacked on #37 (shared `index.html`, `views.js`, docs): merge in that order, retargeting
each child to `main` before deleting the merged branch.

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
  K --> I11["#11 GitHub agent"] & P32x["#32/#33 CDSE OAuth client"] & P34x["#34 bucket keys"]
  C --> I15["#15 real restoration sites"] & I17["#17 sign-in method"] & A4["#4 Story dimmed chapters"]
  I16 --> LIVE[Public Connected mode<br/>+ scheduled ingest]
  classDef b fill:#f8d7da,stroke:#c62828,color:#111
  class I2,I13,I14,I15,I16,I17,I11,P32x,P34x,A4 b
```

Only the rest of #4, the rest of #19 and #12 part 4 (optional worker pre-rendering) are unblocked, so
the nightly agent will run out of work within a night or two unless some of these are decided.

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
  R2: [0.9, 0.55]
  R4: [0.38, 0.8]
  R5: [0.68, 0.62]
  R6: [0.22, 0.93]
  R7: [0.2, 0.72]
  R8: [0.35, 0.42]
  R9: [0.18, 0.32]
  R10: [0.85, 0.22]
```

| # | Risk | Likelihood | Impact | Mitigation | Track |
|---|---|---|---|---|---|
| R1 | **No server.** Ingest runs only by hand on the owner's machine; Connected mode isn't public; data goes stale. | High | High | Choose a VPS; deploy with `compose.yaml` (worker included). | #16 |
| R2 | **`docker compose up` fails on `main`.** `env_file` is a mapping; the Compose spec schema rejects it for `api` and `worker` (checked 2026-12-16). CI only builds the image, so it wasn't caught. | Certain | Medium | Fix is in #34. Add a `docker compose config` step to CI. | #34 |
| R3 | ✅ **Resolved 2026-12-16.** `main` had no branch protection. Now protected for everyone, admins included: PR required (0 approvals), the 4 CI checks must pass, no force-push or deletion. New required CI jobs must be added to the protection by hand. | — | — | Done. | — |
| R4 | **Public repo, unattended agent.** Anyone can comment on issues the nightly agent reads (prompt injection). No connectors are attached, which limits the damage. | Medium | High | Tell the agent to act only on the owner's comments. Branch protection (R3) stops it reaching `main` without a PR. | — |
| R5 | **Integrations never run for real.** CDSE imagery (#32, #33) and S3 backups (#34) were tested against mocks only; the agent's sandbox can't reach those hosts. | High | Medium | One manual test with real credentials before merge or right after. | #32–#34 |
| R6 | **Licences not confirmed** for GFW components, PDOK datasets, Mangrove Watch; CDSE terms page wasn't readable from the sandbox. Commercial use depends on it. | Medium | Very high | Owner checks the official terms and records them on each issue. | #2, #13, #14 |
| R7 | **No backups on `main`.** SQLite on one volume; losing it loses ingest history. | Low (no server yet) | High | Merge #34 and pick a bucket before the first deploy. | #18 |
| R8 | **Imagery spends free CDSE quota** on a public endpoint. | Medium | Medium | Daily cap `IMAGERY_DAILY_LIMIT=200`; demo alerts never render. | #32 |
| R9 | **CDN dependencies.** three.js (cdnjs) and Inter (Google Fonts) load from third parties: outages, and Google Fonts raises GDPR questions for EU users. | Low | Medium | Vendored in `frontend/vendor/`; resolved once the #20 PR merges. | #20 |
| R10 | **Agent work queue empty.** 7 issues wait on the owner. | High | Low | Decide the blockers above. | `needs-owner` |

## Known issues

- `docker compose up` fails on `main` (R2); fixed in #34.
- Story view: dimmed chapters fail AA contrast (the bulk of the remaining axe findings). Decision needed on #4.
  Heading order, table-row buttons and the search combobox are fixed in the #4 second-pass PR.
  Details: [ACCESSIBILITY.md](ACCESSIBILITY.md).
- No real screen-reader test yet (#4).
- Attributions: the #19 PR adds a panel on the Data sources view, built from stored licences. Copernicus imagery
  credits join it once #32/#33 merge (imagery is not a record table yet).
- `iucn_status` stays empty by design (IUCN terms bar commercial use).
