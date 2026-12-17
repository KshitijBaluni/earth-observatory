---
name: frontend-change-checklist
description: Checklist to run after any change under frontend/ — script load order, demo/live data separation, demo-data sync with the backend seed, formatting, and theme/mobile checks.
---

# Frontend change checklist

`frontend/` has no build step: `js/*.js` are classic `<script>` tags sharing one global
scope. Run through this after any change there.

## 1. Script load order
Order is: `data/demo.js` → `data/world.js` → `map.js` → `story.js` → `nav.js` →
`roadmap.js` → `globe.js` → `core.js` → `views.js` → `live.js`.

A file may only use a name defined in a file **above** it in this list. If your change
needs a name from a later file, move the definition earlier — don't reorder the
`<script>` tags in `index.html` to work around it, since later files may depend on the
current order too.

## 2. Demo vs. live data
- `js/data/demo.js` holds `AL`, `RE`, `HI`, `BI`, `EV`, `SRC` — the fallback dataset.
- `boot()` replaces these arrays wholesale from `/api/v1/bootstrap`.
- `setMode()` lazy-loads `?mode=live` on first switch to Connected mode.
- Never mix entries from demo and live data in the same array — swap the whole set.
- The globe/terrain rebuild markers from the current arrays on every render — don't add
  marker state that lives outside those arrays, or it'll silently drop on next render.

## 3. Demo-data / backend seed sync
If `js/data/demo.js` changed:
```
node scripts/export-demo-data.mjs
```
This regenerates `backend/app/seed/demo_data.json`. Confirm it actually changed (CI fails
the build if they drift apart).

## 4. Formatting
```
npm ci   # once, if node_modules isn't installed
npm run format
```
Prettier 3, width 110. `js/data/world.js` is excluded — don't hand-reformat it either.

## 5. Visual checks
After the change, check:
- Light theme
- Dark theme
- Mobile width ≤ 800px

State plainly whether you actually rendered the page to check these, or only read the CSS —
don't report "checked" if you didn't look.

## 6. Demo-mode labelling
Confirm the demo banner, mode toggle, and "Demo"/"Illustrative" source-field labels are
still present and legible in both themes — these must never be hidden or removed.

## 7. No CDN links
Any new library goes in `vendor/` with an entry in `vendor/README.md` — never a `<script
src="https://...">` CDN tag.
