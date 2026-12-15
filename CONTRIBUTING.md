# Contributing

1. Branch from `main`: `feat/<thing>`, `fix/<thing>`, `docs/<thing>`.
2. One change per PR. PRs go into `main`.
3. Test: run the app (`cd backend && uv run uvicorn app.main:app --reload`), check desktop and mobile width (≤ 800px), light and dark theme. Run `uv run pytest`, `uv run ruff check .` and `uv run ruff format --check .` in `backend/`. After editing `frontend/`, run `npm ci` once and `npm run format` (Prettier). CI runs the same checks plus `npm run format:check` and a Docker build.
4. Keep demo-data labels intact. No API keys or personal data in commits.
5. Design changes: follow [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md). If you change a decision, update that file in the same PR.
6. New data sources: confirm the licence allows commercial use and note it in the PR. No scraping.
7. Commit messages: conventional commits (`feat:`, `fix:`, `docs:`, `chore:`, `ci:`).

## Contributor agreement

This project is not open source (see [LICENSE](LICENSE)). Contributions are by invitation only.

Before your first contribution, confirm in writing (an issue comment or a message to the owner) that you agree to the following:

1. You assign to the repository owner all copyright and other rights in your contributions (code, docs, designs, data) to this repository.
2. Where an assignment isn't possible, you grant the owner an exclusive, perpetual, irrevocable, worldwide, royalty-free licence to use, modify, distribute and relicense your contributions.
3. Your contributions are your own original work, or you have the right to submit them, and they contain no third-party code or data under terms incompatible with this.
4. You won't copy, publish or reuse this repository's contents outside the project without the owner's written permission.

Pull requests from anyone who hasn't agreed will not be merged.

## AI agent PRs

Claude Code may open PRs from issues (via `@claude`). Treat them like any other PR: a person reviews, tests and merges. Agent PRs follow the same rules above.
