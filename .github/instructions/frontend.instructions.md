---
applyTo: "frontend/**"
---

# Frontend rules

No build step, no bundler, no framework. `index.html` loads `js/*.js` as classic `<script>`
tags sharing one global scope, in this order:

```
data/demo.js → data/world.js → map.js → story.js → nav.js → roadmap.js → globe.js
→ core.js → views.js → live.js
```

- A file may only reference names defined in a file loaded **before** it. If you need a
  helper from a later file, move the helper up instead of reordering `<script>` tags.
- Don't add CDN links. Vendored libraries (three.js r128, Inter) live in `vendor/` — see
  `vendor/README.md` for how they got there and how to update them.
- `js/data/demo.js` holds the fallback arrays (`AL`, `RE`, `HI`, `BI`, `EV`, `SRC`). `boot()`
  at the end of the load order fetches `/api/v1/bootstrap` and replaces them in place.
  `setMode()` lazy-loads `?mode=live` on first switch to Connected mode. **Never mix demo
  and live data** — swap the whole array set, not individual entries.
- The globe and terrain rebuild markers from the current arrays on every render — don't
  cache marker state outside of those arrays.
- If you change `js/data/demo.js`, regenerate the backend seed:
  `node scripts/export-demo-data.mjs` (keeps `backend/app/seed/demo_data.json` in sync; CI
  checks they match).
- Keep demo-mode labelling visible: banner, mode toggle, and "Demo"/"Illustrative" source
  fields must stay legible in both themes.
- After any change here: check light theme, dark theme, and mobile width ≤ 800px.
- Run `npm run format` (Prettier 3, width 110) before committing. `js/data/world.js` is
  excluded from formatting. `npm ci` once if `node_modules` isn't installed.
- No larger restructuring (ES modules, a framework, splitting the global-scope pattern)
  without a proposal first — see issue #3.
