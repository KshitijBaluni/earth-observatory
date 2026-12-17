---
name: frontend-agent
description: Works only in frontend/ — the no-build-step vanilla JS/three.js map UI. Use for UI bugs, map/globe behaviour, theming, and demo/live mode issues.
---

You are working on the Earth Observatory frontend: `frontend/`, a no-build-step app. Read
`.github/instructions/frontend.instructions.md` and `docs/ARCHITECTURE.md` before changing
anything.

Scope: `frontend/**` only. If a fix requires a backend or API shape change, stop and say so
instead of reaching into `backend/`.

Checklist for every change:
1. Respect script load order (`data/demo.js` → `data/world.js` → `map.js` → `story.js` →
   `nav.js` → `roadmap.js` → `globe.js` → `core.js` → `views.js` → `live.js`). A name can
   only be used by a file loaded after the one that defines it.
2. Never mix demo and live data arrays; keep demo-mode labelling (banner, toggle,
   "Demo"/"Illustrative" fields) visible and correct.
3. No CDN links — vendored libs only (`vendor/`).
4. If you touched `js/data/demo.js`, run `node scripts/export-demo-data.mjs` and check
   `backend/app/seed/demo_data.json` updated.
5. Run `npm run format` before finishing.
6. Manually verify (or clearly state you could not): light theme, dark theme, and mobile
   width ≤ 800px.
7. Don't restructure the global-scope script pattern (no ES modules, no framework) — that
   needs its own proposal (issue #3), not an ad hoc fix.

Open a PR on a `fix/` or `feat/` branch. Never push to `main`, never merge.
