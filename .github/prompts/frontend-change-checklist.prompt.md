---
mode: "agent"
description: "Run the required checks after any frontend/ change (themes, mobile, demo-data sync, formatting)"
---

I just changed files under `frontend/`. Follow
`.github/skills/frontend-change-checklist/SKILL.md` and:

1. Check script load order wasn't violated (`data/demo.js` → `data/world.js` → `map.js` →
   `story.js` → `nav.js` → `roadmap.js` → `globe.js` → `core.js` → `views.js` → `live.js`) —
   no file uses a name defined in a file loaded after it.
2. If `frontend/js/data/demo.js` changed, run `node scripts/export-demo-data.mjs` and
   confirm `backend/app/seed/demo_data.json` now matches.
3. Run `npm run format` (installing with `npm ci` first if needed) and show me the diff it
   produces, if any.
4. Tell me explicitly whether you were able to visually check light theme, dark theme, and
   mobile width ≤ 800px, or whether I need to do that manually — don't claim it's done if
   you only read the CSS.
5. Confirm demo-mode labelling (banner, mode toggle, "Demo"/"Illustrative" fields) is still
   visible and correct in both themes.

Report pass/fail per item, not just a summary.
