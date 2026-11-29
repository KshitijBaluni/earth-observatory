# Earth Observatory: notes for Claude Code

## Architecture
- One self-contained file: `index.html` (HTML + CSS + JS). No build, no backend, no package manager.
- External: three.js r128 (cdnjs), Inter (Google Fonts). Nothing else.
- All data is simulated demo data generated inline (`AL`, `RE`, `HI`, `BI`, `EV`, `SRC` arrays).

## Run
`python3 -m http.server 8000` → http://localhost:8000

## Rules
- Keep demo-data labelling visible (banner, mode toggle, "Demo"/"Illustrative" source fields).
- Indicators are not proof of legal violations or certified restoration. Never word UI or docs as if they were.
- After any UI change, check light and dark theme, and mobile width ≤ 800px.
- Never add API keys or tokens client-side. Real data sources need a proxy/backend, so propose one first.
- No personal data (emails, phone numbers) in the repo.
- Don't refactor `index.html` ad hoc. Propose a split into `src/` first (tracked as an issue).
- One change per PR. Branches: `feat/`, `fix/`, `docs/`.
