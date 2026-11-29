# Earth Observatory

Environmental intelligence web app: nature and ecosystem alerts, restoration tracking, human-activity overlays, biodiversity records, an evidence log and a 3D globe demo.

**Status: prototype. Demo data only, not live observations.** Every record is simulated.

![Screenshot](docs/screenshot.png) <!-- TODO: add real screenshot -->

## Run locally

Single static file, no build step.

```bash
python3 -m http.server 8000
```

Open http://localhost:8000. Needs internet for three.js (cdnjs) and Inter (Google Fonts).

## Contribute

Read [CONTRIBUTING.md](CONTRIBUTING.md). Using Claude Code? It reads [CLAUDE.md](CLAUDE.md) first.

## Roadmap

- Connect real sources: Copernicus Data Space, Global Forest Watch, NASA FIRMS, GBIF, PDOK. Full source list with licence notes is in the Data sources view of `index.html`.
- Split `index.html` into `src/` modules.
- Accessibility pass (WCAG 2.1 AA).
- Vendor CDN dependencies before any serious deployment.

## Disclaimer

Earth Observatory is an environmental intelligence and research platform. Its automated observations are indicators requiring appropriate interpretation and, where necessary, field verification. The platform does not independently establish legal violations or certify ecological restoration outcomes.

## License

All rights reserved. See [LICENSE](LICENSE). Collaboration is by invitation only.
